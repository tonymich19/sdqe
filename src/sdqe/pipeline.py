"""Coordenação das etapas, registro de execução e persistência JSON (RNF04, RNF07, RNF08).

Escolhas de implementação:

* Cada execução grava ``.sdqe/runs/<run_id>/`` com ``manifest.json`` e um JSON por etapa.
  Os arquivos são gravados assim que cada etapa termina, então uma falha posterior não
  apaga resultados anteriores.
* Uma etapa que levanta exceção vira ``falhou`` com motivo; as que dependem dela ficam
  ``pulado``; a execução fica ``incompleta``.
* O ciclo guarda a última especificação analisada em ``.sdqe/estado/``; no ciclo seguinte
  a diferença vira um relatório de impacto e os requisitos alterados têm seus testes
  gerados de novo (a especificação alimenta os testes; mudanças provocam revisão).
* Todo JSON gravado passa pelo mascaramento de segredos.
"""

from __future__ import annotations

import json
import secrets
import shutil
import traceback
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypeVar

from pydantic import BaseModel

from sdqe import __version__
from sdqe.adapters import TechAdapter, get_adapter
from sdqe.agents import coverage_impact, spec_analyzer, test_executor, test_generator
from sdqe.contracts import (
    AnalysisReport,
    CoverageReport,
    ExecutionReport,
    GenerationReport,
    ImpactReport,
    InputVersions,
    MutationReport,
    RunManifest,
    RunStatus,
    Severity,
    StepError,
)
from sdqe.llm.claude_cli import ClaudeCLI, StructuredLLM
from sdqe.mutation.engine import run_mutations
from sdqe.project import Project, input_versions
from sdqe.redaction import redact, redact_obj
from sdqe.spec.parser import parse_file, parse_text

T = TypeVar("T")
StepState = Literal["ok", "falhou", "pulado"]
NON_BLOCKING_ERRORS = {"alerta_semantico_descartado"}


@dataclass
class RunContext:
    project: Project
    adapter: TechAdapter
    llm: StructuredLLM | None
    command: str
    run_id: str = field(
        default_factory=lambda: (
            datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3)
        )
    )
    steps: dict[str, StepState] = field(default_factory=dict)
    artifacts: dict[str, str] = field(default_factory=dict)
    errors: list[StepError] = field(default_factory=list)
    reports: dict[str, BaseModel] = field(default_factory=dict)

    @property
    def run_dir(self) -> Path:
        return self.project.state_dir / "runs" / self.run_id

    def save(self, name: str, model: BaseModel) -> None:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        path = self.run_dir / f"{name}.json"
        data = redact_obj(model.model_dump(mode="json"))
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.artifacts[name] = path.relative_to(self.project.root).as_posix()
        self.reports[name] = model
        errs = getattr(model, "errors", None)
        if isinstance(errs, list):
            self.errors += [e for e in errs if isinstance(e, StepError)]

    def step(self, name: str, fn: Callable[[], T]) -> T | None:
        try:
            value = fn()
        except Exception as exc:
            self.steps[name] = "falhou"
            self.errors.append(
                StepError(
                    step=name,
                    code="falha_etapa",
                    message=redact(f"{type(exc).__name__}: {exc}"),
                    detail=redact(traceback.format_exc()[-3000:]),
                )
            )
            return None
        self.steps[name] = "ok"
        if isinstance(value, BaseModel):
            self.save(name, value)
        return value

    def skip(self, *names: str) -> None:
        for n in names:
            self.steps.setdefault(n, "pulado")

    def finish(self, inputs: InputVersions) -> RunManifest:
        blocking = [e for e in self.errors if e.code not in NON_BLOCKING_ERRORS]
        status = (
            RunStatus.INCOMPLETE
            if blocking or "falhou" in self.steps.values()
            else RunStatus.COMPLETE
        )
        manifest = RunManifest(
            run_id=self.run_id,
            sdqe_version=__version__,
            command=self.command,
            status=status,
            inputs=inputs,
            steps=self.steps,
            artifacts=dict(self.artifacts),
            errors=self.errors,
            finished_at=datetime.now(UTC),
        )
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "manifest.json").write_text(
            json.dumps(redact_obj(manifest.model_dump(mode="json")), ensure_ascii=False, indent=2)
            + "\n",
            encoding="utf-8",
        )
        latest = self.project.state_dir / "ultima-execucao.json"
        latest.write_text(
            json.dumps(
                {
                    "run_id": self.run_id,
                    "dir": self.run_dir.relative_to(self.project.root).as_posix(),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        return manifest


def build_context(
    root: Path, command: str, *, use_llm: bool = True, llm: StructuredLLM | None = None
) -> RunContext:
    project = Project.load(root)
    adapter = get_adapter(
        project.config.adapter,
        project.config.executable,
        project.config.timeout_s,
        project.config.command,
    )
    adapter.project_root = project.root
    if use_llm and llm is None:
        llm = ClaudeCLI(model=project.config.llm.model, timeout_s=project.config.llm.timeout_s)
    return RunContext(project, adapter, llm if use_llm else None, command)


def _snapshot_path(project: Project) -> Path:
    return project.state_dir / "estado" / "especificacao-anterior.md"


def _snapshot_meta(project: Project) -> Path:
    return project.state_dir / "estado" / "especificacao-anterior.json"


def run_cycle(
    ctx: RunContext, *, generate: bool = True, execute: bool = True, mutate: bool = False
) -> RunManifest:
    """Ciclo curto: especificação -> alertas -> (impacto) -> testes -> resultados -> cobertura."""
    project, adapter = ctx.project, ctx.adapter
    spec_text = project.spec_path.read_text(encoding="utf-8")
    parsed = parse_text(spec_text, project.config.spec)
    doc = parsed.document

    analysis = ctx.step("analysis", lambda: spec_analyzer.analyze(parsed, ctx.llm))

    impact_report: ImpactReport | None = None
    snap = _snapshot_path(project)
    changed: set[str] = set()
    if snap.is_file():
        before = parse_file(snap).document
        prev = InputVersions.model_validate_json(_snapshot_meta(project).read_text("utf-8"))
        impact_report = ctx.step(
            "impact",
            lambda: coverage_impact.impact(
                before,
                doc,
                coverage_impact.tests_by_criterion(project, adapter),
                prev,
                input_versions(project, doc.sha256),
            ),
        )
        if impact_report:
            changed = {
                c.requirement_id for c in impact_report.requirements if c.change != "removido"
            }
            changed |= {c.requirement_id for c in impact_report.criteria if c.change != "removido"}
    else:
        ctx.skip("impact")

    generation: GenerationReport | None = None
    if generate and analysis is not None and ctx.llm is not None:
        llm = ctx.llm
        generation = ctx.step(
            "generation",
            lambda: test_generator.generate(doc, analysis, project, adapter, llm, force=changed),
        )
    else:
        ctx.skip("generation")

    execution: ExecutionReport | None = None
    if execute:
        execution = ctx.step("execution", lambda: test_executor.execute(project, adapter))
    else:
        ctx.skip("execution")

    if analysis is not None:
        ctx.step("coverage", lambda: coverage_impact.coverage(doc, analysis, generation, execution))
    else:
        ctx.skip("coverage")

    if mutate:
        ctx.step("mutation", lambda: run_mutations(project, adapter))

    inputs = input_versions(project, doc.sha256)
    manifest = ctx.finish(inputs)
    if analysis is not None:
        snap.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project.spec_path, snap)
        _snapshot_meta(project).write_text(inputs.model_dump_json(indent=2), encoding="utf-8")
    return manifest


def run_impact(ctx: RunContext, previous_spec: Path) -> RunManifest:
    project = ctx.project
    before = parse_file(previous_spec).document
    after = parse_file(project.spec_path).document
    current = input_versions(project, after.sha256)
    previous = InputVersions(
        spec_path=str(previous_spec), spec_sha256=before.sha256, label="anterior"
    )
    ctx.step(
        "impact",
        lambda: coverage_impact.impact(
            before,
            after,
            coverage_impact.tests_by_criterion(project, ctx.adapter),
            previous,
            current,
        ),
    )
    return ctx.finish(current)


def run_mutation_only(ctx: RunContext) -> RunManifest:
    doc = parse_file(ctx.project.spec_path).document
    ctx.step("mutation", lambda: run_mutations(ctx.project, ctx.adapter))
    return ctx.finish(input_versions(ctx.project, doc.sha256))


def summarize(ctx: RunContext, manifest: RunManifest) -> str:
    lines = [f"SDQE {__version__} · execução {manifest.run_id} · {manifest.status.value}"]
    a = ctx.reports.get("analysis")
    if isinstance(a, AnalysisReport):
        n = {s: sum(1 for x in a.alerts if x.severity is s) for s in Severity}
        lines.append(
            f"Especificação: {len(a.requirements_found)} requisitos, {len(a.criteria_found)} "
            f"critérios · alertas Critical {n[Severity.CRITICAL]}, Warning "
            f"{n[Severity.WARNING]}, Info {n[Severity.INFO]} · revisão semântica "
            f"{a.semantic_review}"
        )
        for al in a.alerts:
            loc = " ".join(
                filter(
                    None,
                    [
                        f"linha {al.location.line}" if al.location.line else "",
                        al.location.requirement_id,
                        al.location.criterion_id,
                    ],
                )
            )
            lines.append(f"  [{al.severity.value}] {loc}: {al.message}")
    i = ctx.reports.get("impact")
    if isinstance(i, ImpactReport):
        if i.unchanged:
            lines.append("Impacto: especificação sem mudanças desde o último ciclo")
        else:
            lines.append("Impacto da mudança na especificação:")
            for rc in i.requirements:
                lines.append(
                    f"  {rc.requirement_id} {rc.change.value} {','.join(rc.fields_changed)}"
                )
            for cc in i.criteria:
                gap = " (lacuna de cobertura)" if cc.coverage_gap else ""
                lines.append(
                    f"  {cc.criterion_id} {cc.change.value}{gap}; revisar: "
                    f"{', '.join(cc.tests_to_review) or 'nenhum teste'}"
                )
    g = ctx.reports.get("generation")
    if isinstance(g, GenerationReport):
        for f in g.files:
            manual = [p.criterion_id for p in f.criteria if not p.automatable]
            extra = f" · avaliação humana: {', '.join(manual)}" if manual else ""
            why = f" ({f.rejection_reason})" if f.status == "rejeitado" else ""
            lines.append(f"Testes {f.requirement_id}: {f.status} {f.path or ''}{extra}{why}")
        if g.skipped_blocked:
            lines.append(f"Sem testes por alerta Critical: {', '.join(g.skipped_blocked)}")
    e = ctx.reports.get("execution")
    if isinstance(e, ExecutionReport):
        tot = len(e.results)
        ok = sum(1 for r in e.results if r.outcome.value == "passou")
        lines.append(
            f"Execução: {ok}/{tot} passaram · sucesso global: "
            f"{'sim' if e.global_success else 'não'}"
        )
        for r in e.results:
            if r.outcome.value != "passou":
                lines.append(
                    f"  [{r.outcome.value}] {r.name}: {(r.message or '').splitlines()[0][:160]}"
                )
    c = ctx.reports.get("coverage")
    if isinstance(c, CoverageReport):
        lines.append(f"Cobertura: {c.summary}")
        if c.uncovered_criteria:
            lines.append(f"  Critérios sem teste: {', '.join(c.uncovered_criteria)}")
    m = ctx.reports.get("mutation")
    if isinstance(m, MutationReport):
        lines.append(
            f"Mutation Score: {m.score_display} · Killed {m.killed}, Survived "
            f"{m.survived}, Invalid {m.invalid}, Equivalent {m.equivalent}, sem "
            f"classificação {m.unclassified} · originais intactos: "
            f"{m.originals_intact}"
        )
        for mu in m.mutants:
            if mu.status and mu.status.value == "Survived":
                lines.append(f"  Survived: {mu.file}:{mu.line} {mu.original} -> {mu.replacement}")
    for err in manifest.errors:
        lines.append(f"! {err.step}/{err.code}: {err.message[:200]}")
    lines.append(f"Relatórios: {ctx.run_dir.relative_to(ctx.project.root).as_posix()}/")
    return "\n".join(lines)


def exit_code(ctx: RunContext, manifest: RunManifest) -> int:
    """0 = sem problemas; 1 = problemas de qualidade encontrados; 2 = execução incompleta."""
    if manifest.status is RunStatus.INCOMPLETE:
        return 2
    a = ctx.reports.get("analysis")
    e = ctx.reports.get("execution")
    c = ctx.reports.get("coverage")
    if isinstance(a, AnalysisReport) and a.blocked_requirements:
        return 1
    if isinstance(e, ExecutionReport) and not e.global_success:
        return 1
    if isinstance(c, CoverageReport) and c.uncovered_criteria:
        return 1
    m = ctx.reports.get("mutation")
    if isinstance(m, MutationReport) and not m.reference_passed:
        # Sem testes de referência verdes não há Mutation Score: é problema de qualidade.
        return 1
    return 0
