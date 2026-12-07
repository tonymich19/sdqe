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
* Com PRD configurado, o ciclo segue as etapas de ``docs/fluxo.md``: PRD analisado e
  dúvidas registradas -> spec validada e comparada com o PRD -> testes e roteiros gerados
  só a partir da spec validada -> classificação aprovada por pessoa -> resultados
  automáticos e manuais separados, com origem provável de cada falha.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import traceback
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypeVar

from pydantic import BaseModel

from sdqe import (
    __version__,
    approvals,
    decision_log,
    dimensoes,
    failure_reviews,
    risco,
    test_spec,
)
from sdqe.adapters import TechAdapter, get_adapter
from sdqe.agents import (
    coverage_impact,
    prd_analysis,
    revisor,
    spec_analyzer,
    test_executor,
    test_generator,
    test_quality,
    testability,
)
from sdqe.agents.spec_analyzer import PrdContext
from sdqe.agents.test_generator import generation_restrictions
from sdqe.build_info import build_id
from sdqe.calibracao import reclassificacao
from sdqe.contracts import (
    AnalysisReport,
    CoverageReport,
    ExecutionReport,
    GateReason,
    GenerationReport,
    ImpactReport,
    InputVersions,
    ManualExecutionReport,
    MutationReport,
    PrdAnalysisReport,
    PrdDecision,
    QualityGate,
    ReuseContext,
    RunManifest,
    RunStatus,
    Severity,
    SpecDocument,
    StepError,
    TestKind,
    TestOutcome,
)
from sdqe.contracts.models import GateStatus, RiskGate
from sdqe.contracts.spec_mutation import SpecMutationReport
from sdqe.intake.aplicacao import apply_profile, build_intake, parse_spec_text, read_spec
from sdqe.llm import registro
from sdqe.llm.claude_cli import ISOLATION_CODES, StructuredLLM, from_config
from sdqe.mutation.engine import run_mutations
from sdqe.mutation.spec_engine import run_spec_mutations
from sdqe.prd.parser import PrdDocument, parse_decisions, parse_prd
from sdqe.project import CONFIG_NAME, ConfigError, Project, input_versions
from sdqe.redaction import redact, redact_obj
from sdqe.semantica import gate_message, reuso
from sdqe.semantica.reuso import KeyContext

T = TypeVar("T")
StepState = Literal["ok", "falhou", "parcial", "bloqueado", "pulado", "nao_aplicavel"]
# Estados que tornam a execução incompleta (código de saída 2).
NOT_DONE: frozenset[str] = frozenset({"falhou", "parcial", "bloqueado"})
# Human Override (D-HO-07): motivo do gate que, sozinho, não reprova o perfil padrão.
EXCEPTION_REASON = "excecao_humana"
NON_BLOCKING_ERRORS = {
    "alerta_semantico_descartado",
    "avaliacao_nao_conferida",
    "pergunta_descartada",
    "decisao_sem_pergunta",
    "vinculo_nao_confere",
    "decisao_incompleta",
}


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
    llm_steps: dict[int, str] = field(default_factory=dict)
    require_official: bool = False
    risk_gate: bool = False
    # Experimento (07/12, NS-01): ``ciclo --sem-analise-semantica``. Desliga só a análise, a
    # decomposição e a revisão semânticas por IA; a IA segue disponível para a geração.
    semantic_disabled: bool = False

    def _llm_calls(self) -> int:
        return len(getattr(self.llm, "calls", None) or [])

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
        before = self._llm_calls()
        try:
            value = fn()
        except Exception as exc:
            self._mark_llm(name, before)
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
        self._mark_llm(name, before)
        self.steps[name] = "bloqueado" if self.llm_blocked(name) else "ok"
        if isinstance(value, BaseModel):
            self.save(name, value)
        return value

    def _mark_llm(self, name: str, before: int) -> None:
        for i in range(before, self._llm_calls()):
            self.llm_steps.setdefault(i, name)

    def llm_blocked(self, name: str) -> bool:
        """A etapa pediu IA e todas as solicitações pararam antes de enviar dados do projeto.

        Bloqueio preventivo (versão do CLI, política, configuração) ou isolamento não
        confirmado na sonda; nenhuma chamada da etapa teve sucesso.
        """
        calls = [
            c
            for i, c in enumerate(getattr(self.llm, "calls", None) or [])
            if self.llm_steps.get(i) == name
        ]
        return (
            bool(calls)
            and not any(c.ok or c.prompt_sent for c in calls)
            and all(c.preventive or c.error_code in ISOLATION_CODES for c in calls)
        )

    def skip(self, *names: str) -> None:
        for n in names:
            self.steps.setdefault(n, "pulado")

    def _artifact_hashes(self) -> dict[str, str]:
        """RF-009: sha256 dos bytes de cada artefato gravado, conferido por quem lê depois."""
        out = {}
        for kind, rel in self.artifacts.items():
            path = self.project.root / rel
            if path.is_file():
                out[kind] = hashlib.sha256(path.read_bytes()).hexdigest()
        return out

    def finish(self, inputs: InputVersions) -> RunManifest:
        blocking = [e for e in self.errors if e.code not in NON_BLOCKING_ERRORS]
        status = (
            RunStatus.INCOMPLETE
            if blocking or NOT_DONE & set(self.steps.values())
            else RunStatus.COMPLETE
        )
        manifest = RunManifest(
            quality_gate=evaluate_gate(
                self, status, self.steps, require_official=self.require_official
            ),
            data_origin=self.project.config.data_origin or "nao_declarada",
            run_id=self.run_id,
            sdqe_version=__version__,
            sdqe_build=build_id(),
            command=self.command,
            status=status,
            inputs=inputs,
            steps=self.steps,
            artifacts=dict(self.artifacts),
            artifact_sha256=self._artifact_hashes(),
            risk_gate=risk_assessment(self),
            errors=self.errors,
            llm=registro.usage_summary(self.llm, self.llm_steps),
            ai_isolation=registro.isolation_summary(self.llm),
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
    root: Path,
    command: str,
    *,
    use_llm: bool = True,
    llm: StructuredLLM | None = None,
    require_official: bool = False,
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
        llm = from_config(project.config.llm)
    return RunContext(
        project, adapter, llm if use_llm else None, command, require_official=require_official
    )


def _snapshot_path(project: Project) -> Path:
    return project.state_dir / "estado" / "especificacao-anterior.md"


def _snapshot_meta(project: Project) -> Path:
    return project.state_dir / "estado" / "especificacao-anterior.json"


def _prd_snapshot(project: Project) -> Path:
    return project.state_dir / "estado" / "prd-anterior.md"


def _load_prd(project: Project) -> PrdDocument | None:
    cfg = project.config.prd
    if cfg is None:
        return None
    return parse_prd(project.inside(cfg.path).read_text(encoding="utf-8"), cfg.path)


def _prd_step(
    ctx: RunContext, spec: SpecDocument | None
) -> tuple[PrdDocument | None, PrdAnalysisReport | None]:
    """Etapas 1 e 2: perguntas sobre o PRD e situação de cada regra."""
    cfg = ctx.project.config.prd
    if cfg is None:
        return None, None
    holder: dict[str, PrdDocument] = {}

    def run() -> PrdAnalysisReport:
        prd = _load_prd(ctx.project)
        assert prd is not None  # noqa: S101 - cfg conferido acima
        holder["prd"] = prd
        decisions: list[PrdDecision] = []
        dec_errors: list[StepError] = []
        if cfg.decisions and ctx.project.inside(cfg.decisions).is_file():
            decisions, dec_errors = parse_decisions(
                ctx.project.inside(cfg.decisions).read_text(encoding="utf-8")
            )
        return prd_analysis.analyze_prd(
            prd,
            decisions,
            dec_errors,
            ctx.project.inside(cfg.questions),
            spec,
            ctx.llm,
            decisions_path=cfg.decisions,
        )

    report = ctx.step("prd_analysis", run)
    return holder.get("prd"), report


def run_prd(ctx: RunContext) -> RunManifest:
    """Só as etapas 1 e 2: o que perguntar antes de escrever a spec."""
    project = ctx.project
    spec = read_spec(project).document if project.spec_path.is_file() else None
    if project.config.prd is None:
        raise ConfigError("configure o bloco 'prd' no sdqe.json")
    _prd_step(ctx, spec)
    return ctx.finish(input_versions(project, spec.sha256 if spec else ""))


def _approved_kinds(project: Project, doc: SpecDocument) -> dict[str, TestKind]:
    valid = approvals.valid_approvals(project, doc) or {}
    return {cid: rec.decided for cid, rec in valid.items()}


def _proposed_kinds(project: Project, doc: SpecDocument) -> dict[str, TestKind]:
    current = {c.id: approvals.criterion_sha(r.id, c) for r, c in doc.all_criteria()}
    return {
        p.criterion_id: p.proposed
        for p in approvals.load_proposals(project)
        if current.get(p.criterion_id) == p.criterion_sha256
    }


def run_cycle(  # noqa: PLR0915
    ctx: RunContext, *, generate: bool = True, execute: bool = True, mutate: bool = False
) -> RunManifest:
    """Ciclo curto: (PRD) -> especificação -> alertas -> (impacto) -> testes -> resultados."""
    project, adapter = ctx.project, ctx.adapter
    spec_text = project.spec_path.read_text(encoding="utf-8")
    parsed = parse_spec_text(project, spec_text)
    doc = parsed.document

    prd_doc, prd_report = _prd_step(ctx, doc)
    prd_ctx = PrdContext(prd_doc, prd_report) if prd_doc and prd_report else None
    intake_info, prof, registry = build_intake(project, spec_text)
    llm_a = ctx.llm if prof.functional_checks and not ctx.semantic_disabled else None
    prd_a = prd_ctx if prof.functional_checks else None

    def _analysis() -> AnalysisReport:
        report = spec_analyzer.analyze(parsed, llm_a, prd_a, registry)
        key_ctx = KeyContext(
            config_sha256=decision_log.config_fingerprint(
                (project.root / CONFIG_NAME).read_text(encoding="utf-8")
            ),
            prompt_version=spec_analyzer.PROMPT_VERSION,
            model=_effective_model(ctx),
            # Human Override (CA-043): a spec entra pelo texto com espaços normalizados; qualquer
            # outra mudança, em qualquer parte dela, faz a exceção expirar.
            sources_sha256={
                s.id: reuso.normalized_sha(spec_text) if s.id == "spec" else s.sha256
                for s in intake_info.sources
            },
        )
        report = reuso.apply_reuse(
            doc, report, reuso.load_entries(project.state_dir / reuso.LOG_NAME), key_ctx
        )
        # P2 (RF-P2-01): reclassificação humana de severidade; só marca, não muda decisão.
        report = reclassificacao.apply(
            doc,
            report,
            reclassificacao.load_entries(project.state_dir / reclassificacao.LOG_NAME),
            key_ctx,
        )
        report = report.model_copy(update={"reuse_context": ReuseContext(**key_ctx.__dict__)})
        rev = project.config.llm.revisao
        if llm_a is not None and rev.ativa and report.semantic_review == "executada":
            report = revisor.review_sensitive(
                doc,
                report,
                llm_a,
                max_calls=rev.max_chamadas,
                unstable=_unstable_criteria(project),
                registry=registry,
            )
        return apply_profile(report, intake_info, prof, doc)

    analysis = ctx.step("analysis", _analysis)
    _mark_semantic(ctx, analysis)
    if analysis is not None and analysis.semantic_review == "executada":
        _log_decisions(ctx, analysis, doc)

    impact_report: ImpactReport | None = None
    snap = _snapshot_path(project)
    changed: set[str] = set()
    if snap.is_file():
        before = read_spec(project, snap).document
        prev = InputVersions.model_validate_json(_snapshot_meta(project).read_text("utf-8"))
        prd_before = (
            parse_prd(_prd_snapshot(project).read_text(encoding="utf-8"), "anterior")
            if _prd_snapshot(project).is_file()
            else None
        )
        impact_report = ctx.step(
            "impact",
            lambda: coverage_impact.impact(
                before,
                doc,
                coverage_impact.tests_by_criterion(project, adapter),
                prev,
                input_versions(project, doc.sha256),
                coverage_impact.prd_rules_changed(prd_before, prd_doc),
            ),
        )
        if impact_report:
            changed = {
                c.requirement_id for c in impact_report.requirements if c.change != "removido"
            }
            changed |= {c.requirement_id for c in impact_report.criteria if c.change != "removido"}
    else:
        ctx.steps["impact"] = "nao_aplicavel"  # primeiro ciclo: nada para comparar

    approved = _approved_kinds(project, doc)
    ts_scenarios, ts_held = test_spec.generation_inputs(project, doc)
    generation: GenerationReport | None = None
    if generate and analysis is not None and ctx.llm is not None:
        llm = ctx.llm
        generation = ctx.step(
            "generation",
            lambda: test_generator.generate(
                doc,
                analysis,
                project,
                adapter,
                llm,
                force=changed,
                approved=approved,
                scenarios=ts_scenarios,
                held=ts_held,
            ),
        )
        if generation is not None:
            approvals.save_proposals(project, generation.proposals)
            _mark_generation(ctx, generation)
    else:
        ctx.skip("generation")

    execution: ExecutionReport | None = None
    no_tests_dir = not any(project.inside(t).exists() for t in project.test_paths)
    gen_state = ctx.steps.get("generation")
    if not execute:
        ctx.skip("execution")
    elif generation is not None and no_tests_dir and gen_state in NOT_DONE:
        # Nada foi gerado porque a geração não concluiu: a execução não pôde acontecer.
        ctx.steps["execution"] = "bloqueado"
    elif generation is not None and no_tests_dir and not generation.files:
        ctx.steps["execution"] = "nao_aplicavel"  # todos os requisitos bloqueados por Critical
    else:
        execution = ctx.step("execution", lambda: test_executor.execute(project, adapter))
        _mark_execution(ctx, execution)

    manual: ManualExecutionReport | None = None
    if project.manual_dir.is_dir():
        manual = ctx.step("manual_execution", lambda: test_executor.read_manual(project, doc))

    # Critério que mudou sem o teste ser refeito: uma falha dele aponta para o teste.
    regenerated = {
        f.requirement_id for f in (generation.files if generation else []) if f.status == "gerado"
    }
    stale = {
        c.criterion_id
        for c in (impact_report.criteria if impact_report else [])
        if c.change.value != "removido" and c.requirement_id not in regenerated
    }
    if analysis is not None:

        def cover() -> CoverageReport:
            ids = [r.test_id for r in execution.results] if execution else []
            origins, suite = test_quality.test_origins(project, ids)
            return coverage_impact.coverage(
                doc,
                analysis,
                generation,
                execution,
                manual=manual,
                approvals=approvals.valid_approvals(project, doc),
                proposed=_proposed_kinds(project, doc),
                stale=stale,
                test_origins=origins,
                suite=suite,
            )

        coverage = ctx.step("coverage", cover)
        ctx.step("registros_humanos", lambda: failure_reviews.human_records(project, doc, coverage))
    else:
        ctx.skip("coverage")

    if mutate:
        ctx.step("mutation", lambda: _mutations(project, adapter))

    if ctx.semantic_disabled:
        # NS-04: o que foi e o que não foi avaliado, lido das etapas (nada simulado).
        ctx.save("dimensoes", dimensoes.build(ctx.steps, has_prd=prd_ctx is not None))
    inputs = input_versions(project, doc.sha256)
    manifest = ctx.finish(inputs)
    if analysis is not None:
        snap.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project.spec_path, snap)
        _snapshot_meta(project).write_text(inputs.model_dump_json(indent=2), encoding="utf-8")
        if project.config.prd is not None and prd_report is not None:
            shutil.copyfile(project.inside(project.config.prd.path), _prd_snapshot(project))
    return manifest


def run_impact(ctx: RunContext, previous_spec: Path) -> RunManifest:
    project = ctx.project
    before = read_spec(project, previous_spec).document
    after = read_spec(project).document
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
    doc = read_spec(ctx.project).document
    ctx.step("mutation", lambda: _mutations(ctx.project, ctx.adapter))
    return ctx.finish(input_versions(ctx.project, doc.sha256))


def _mutations(project: Project, adapter: TechAdapter) -> MutationReport:
    """Mutação de código com a suíte e os hashes usados gravados no relatório (N-07)."""
    report = run_mutations(project, adapter)
    _, suite = test_quality.test_origins(project, [])
    inputs = input_versions(project, "")
    return report.model_copy(
        update={
            "suite": suite,
            "tests_sha256": inputs.tests_sha256,
            "source_sha256": inputs.app_sha256,
        }
    )


def run_spec_mutation_only(ctx: RunContext, only: set[str] | None = None) -> RunManifest:
    doc = read_spec(ctx.project).document
    cfg = ctx.project.config.spec_mutation
    ctx.step(
        "spec_mutation", lambda: run_spec_mutations(ctx.project, ctx.adapter, cfg, ctx.llm, only)
    )
    return ctx.finish(input_versions(ctx.project, doc.sha256))


def _file_text(project: Project, rel: str | None) -> str | None:
    if rel is None:
        return None
    path = project.inside(rel)
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _mark_semantic(ctx: RunContext, analysis: AnalysisReport | None) -> None:
    """P-10: a análise estrutural pode estar ok enquanto a revisão semântica falhou."""
    if analysis is None:
        return
    semantic: StepState = {"executada": "ok", "falhou": "falhou"}.get(  # type: ignore[assignment]
        analysis.semantic_review, "pulado"
    )
    if semantic == "falhou" and ctx.llm_blocked("analysis"):
        semantic = "bloqueado"
    ctx.steps["analysis_semantic"] = semantic
    if semantic in NOT_DONE:
        ctx.steps["analysis"] = "parcial"


def _semantic_label(ctx: RunContext, analysis: AnalysisReport) -> str:
    if ctx.steps.get("analysis_semantic") == "bloqueado":
        return "bloqueada (nenhum dado do projeto enviado)"
    return analysis.semantic_review


def _mark_generation(ctx: RunContext, generation: GenerationReport) -> None:
    """Geração toda rejeitada não é sucesso; parte rejeitada é parcial."""
    rejected = [f for f in generation.files if f.status == "rejeitado"]
    if not rejected:
        return
    if len(rejected) < len(generation.files):
        ctx.steps["generation"] = "parcial"
    else:
        ctx.steps["generation"] = "bloqueado" if ctx.llm_blocked("generation") else "falhou"


def _mark_execution(ctx: RunContext, execution: ExecutionReport | None) -> None:
    """Execução sem nenhum teste não valida nada: é falha, não sucesso."""
    if execution is None or execution.results:
        return
    ctx.steps["execution"] = "falhou"
    if not any(e.code not in NON_BLOCKING_ERRORS for e in execution.errors):
        ctx.errors.append(
            StepError(
                step="execution",
                code="nenhum_teste_executado",
                message="nenhum teste foi encontrado ou executado; nada foi validado",
            )
        )


def _effective_model(ctx: RunContext) -> str:
    calls = getattr(ctx.llm, "calls", None) or []
    seen = sorted({m for c in calls if getattr(c, "ok", False) for m in getattr(c, "models", {})})
    if not seen:
        seen = sorted({c.model_init for c in calls if getattr(c, "model_init", None)})
    if seen:
        return ",".join(seen)
    return str(getattr(ctx.llm, "model", None) or "padrao_da_conta")


def _unstable_criteria(project: Project) -> set[str]:
    """Critérios com decisões diferentes sob a mesma chave no histórico (REQ-10.1)."""
    path = project.state_dir / decision_log.LOG_NAME
    if not path.is_file():
        return set()
    return {
        d.criterion_id
        for d in decision_log.divergences(decision_log.read(path))
        if d.status == "instavel"
    }


def _log_decisions(ctx: RunContext, analysis: AnalysisReport, doc: SpecDocument) -> None:
    """Grava a decisão de cada critério no histórico (sem cache, sem votação)."""
    project = ctx.project
    prd = project.config.prd
    model = _effective_model(ctx)
    decisions = decision_log.decisions_from(
        analysis,
        doc,
        run_id=ctx.run_id,
        prompt_version=spec_analyzer.PROMPT_VERSION,
        model=str(model),
        config_sha256=decision_log.config_fingerprint(
            (project.root / CONFIG_NAME).read_text(encoding="utf-8")
        ),
        prd_sha256=decision_log.sha(_file_text(project, prd.path if prd else None)),
        decisions_sha256=decision_log.sha(_file_text(project, prd.decisions if prd else None)),
    )
    decision_log.append(project.state_dir / decision_log.LOG_NAME, decisions)


def run_testability_only(ctx: RunContext) -> RunManifest:
    doc = read_spec(ctx.project).document
    llm = ctx.llm
    if llm is None:
        ctx.skip("testability")
    else:
        ctx.step("testability", lambda: testability.classify(doc, ctx.project, ctx.adapter, llm))
    return ctx.finish(input_versions(ctx.project, doc.sha256))


def run_quality_only(ctx: RunContext, repetitions: int) -> RunManifest:
    doc = read_spec(ctx.project).document
    partial: set[str] = set()
    covs = sorted((ctx.project.state_dir / "runs").glob("*/coverage.json"))
    if covs:
        cov = CoverageReport.model_validate_json(covs[-1].read_text(encoding="utf-8"))
        partial = set(cov.partial_criteria)
    spec_report = test_quality.latest_spec_mutation(ctx.project)
    ctx.step(
        "test_quality",
        lambda: test_quality.qualify(
            ctx.project,
            ctx.adapter,
            doc,
            repetitions=repetitions,
            partial=partial,
            spec_report=spec_report,
        ),
    )
    return ctx.finish(input_versions(ctx.project, doc.sha256))


def _quality_lines(q: test_quality.TestQualityReport) -> list[str]:
    counts = ", ".join(f"{k} {v}" for k, v in q.level_counts.items())
    lines = [f"Qualificação dos testes ({q.suite}, {q.repetitions} repetições): {counts}"]
    for c in q.criteria:
        if not c.tests:
            continue
        det = {None: "não medido", True: "sim", False: "não"}[c.detects_violation]
        part = " · cobertura parcial" if c.partial_coverage else ""
        lines.append(
            f"  {c.criterion_id}: {c.tests} teste(s), {c.qualified_tests} qualificado(s), "
            f"melhor nível {c.best_level}, detecta violação: {det}{part}"
        )
    for t in q.tests:
        if t.defects:
            lines.append(
                f"  {t.test_id}: " + "; ".join(f"{d.code} ({d.detail[:80]})" for d in t.defects)
            )
    lines += [f"  nota: {n}" for n in q.notes]
    return lines


def _spec_mutation_lines(m: SpecMutationReport) -> list[str]:
    lines = [
        f"Mutação da spec ({m.suite}): score {m.score_display} · Killed {m.killed}, Survived "
        f"{m.survived}, Invalid {m.invalid}, Equivalent {m.equivalent}, Indeterminado "
        f"{m.indeterminate}, Não medido {m.not_measured}, sem classificação "
        f"{m.unclassified} · originais intactos: {m.originals_intact}",
        f"  {m.suite_note}",
    ]
    for pr in m.survivor_proposals:
        where = f" ({pr.file})" if pr.file else ""
        lines.append(f"  Sobrevivente {pr.mutant_id}: {pr.status}{where}: {pr.evidence}")
    for r in m.mutants:
        st = r.status.value if r.status else "sem classificação"
        why = f" ({r.invalid_reason.value})" if r.invalid_reason else ""
        lines.append(
            f'  {r.mutant.id} [{r.mutant.operator.value}] {st}{why}: "{r.mutant.mutated_text}"'
        )
    return lines


def dimension_lines(ctx: RunContext) -> list[str]:
    """NS-05: no modo experimental, o resumo diz o que foi e o que não foi avaliado."""
    dims = ctx.reports.get("dimensoes")
    if not isinstance(dims, dimensoes.DimensionsReport):
        return []
    return [
        f"Modo experimental: análise semântica desativada ({dimensoes.FLAG}); nada foi simulado.",
        f"  Dimensões não avaliadas: {', '.join(dims.not_evaluated()) or 'nenhuma'}",
        f"  Dimensões avaliadas: {', '.join(dims.evaluated()) or 'nenhuma'}",
    ]


def summarize(ctx: RunContext, manifest: RunManifest) -> str:  # noqa: PLR0915
    lines = [
        f"SDQE {__version__} (build {manifest.sdqe_build or '?'}) · execução {manifest.run_id} · "
        f"{manifest.status.value}"
    ]
    lines += dimension_lines(ctx)
    pr = ctx.reports.get("prd_analysis")
    if isinstance(pr, PrdAnalysisReport):
        lines.append(
            f"PRD: {len(pr.rules)} regras · liberadas para a spec: "
            f"{', '.join(pr.ready_rules) or 'nenhuma'} · aguardando resposta: "
            f"{', '.join(pr.pending_rules) or 'nenhuma'}"
        )
        for q in pr.questions:
            if q.status == "aberta":
                lines.append(
                    f"  [{q.severity.value}] {q.id} ({q.rule_id}, linha {q.line}, "
                    f"versão {q.version}): {q.question}"
                )
                lines.append(f'    trecho: "{q.excerpt}"')
        if pr.premature_spec:
            lines.append("  Spec escrita antes do esclarecimento: " + ", ".join(pr.premature_spec))
    a = ctx.reports.get("analysis")
    if isinstance(a, AnalysisReport):
        n = {s: sum(1 for x in a.alerts if x.severity is s) for s in Severity}
        lines.append(
            f"Especificação: {len(a.requirements_found)} requisitos, {len(a.criteria_found)} "
            f"critérios · alertas Critical {n[Severity.CRITICAL]}, Warning "
            f"{n[Severity.WARNING]}, Info {n[Severity.INFO]} · revisão semântica "
            f"{_semantic_label(ctx, a)}"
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
            if al.prd_reference and al.prd_reference.excerpt:
                ref = al.prd_reference
                where = f", linha {ref.line}" if ref.line else ""
                lines.append(f'    PRD {ref.rule_id}{where}: "{ref.excerpt}"')
        # Contrato canônico de achados: problema do motor com severidade Critical aparece como
        # o alerta, com a origem dita (DEF-ACH-001).
        for ach in a.findings:
            if ach.origin == "problema" and ach.severity == "Critical":
                lines.append(
                    f"  [Critical] {ach.criterion_id} (problema {ach.code}): {ach.message}"
                )
        if a.criterion_decisions:
            # 0.2.0 (SEM-005): a mensagem diz a situação real; "os demais seguem" só quando
            # algum critério segue.
            if msg := gate_message(a.criterion_decisions):
                lines.append(msg)
        elif a.blocked_criteria:
            if set(a.criteria_found) <= set(a.blocked_criteria):
                lines.append(
                    f"Nenhum critério liberado. Bloqueados: {', '.join(a.blocked_criteria)}."
                )
            else:
                lines.append(
                    f"Critérios bloqueados por Critical: {', '.join(a.blocked_criteria)} "
                    "(os demais seguem)"
                )
        lines += exception_lines(a)
        lines += reclassificacao.summary_lines(a)
        for cl in a.clarifications:
            where = cl.criterion_id or cl.requirement_id
            lines.append(f"  Esclarecer {where} (linha {cl.line}): {cl.question}")
        if a.prd_comparison == "nao_aplicavel":
            lines.append("Comparação com PRD: não aplicável (projeto sem PRD)")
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
            if i.prd_rules_changed:
                lines.append(f"  Regras do PRD alteradas: {', '.join(i.prd_rules_changed)}")
            if i.criteria_to_revalidate:
                lines.append(f"  Critérios revalidados: {', '.join(i.criteria_to_revalidate)}")
    g = ctx.reports.get("generation")
    if isinstance(g, GenerationReport):
        for f in g.files:
            manual = [p.criterion_id for p in f.criteria if not p.automatable]
            extra = f" · avaliação humana: {', '.join(manual)}" if manual else ""
            why = f"({f.rejection_reason})" if f.status == "rejeitado" else ""
            head = " ".join(x for x in (f.status, f.path or "", why) if x)
            lines.append(f"Testes {f.requirement_id}: {head}{extra}")
        if g.skipped_blocked:
            lines.append(f"Sem testes por alerta Critical: {', '.join(g.skipped_blocked)}")
        if g.awaiting_test_spec:
            lines.append(
                "Sem testes até a Test Spec ser aprovada por pessoa (não contam como cobertos): "
                + ", ".join(g.awaiting_test_spec)
            )
        for prop in g.proposals:
            deps = f"; depende de: {', '.join(prop.dependencies)}" if prop.dependencies else ""
            lines.append(
                f"  Proposta {prop.criterion_id}: {prop.proposed} ({prop.reason or 'sem motivo'})"
                f"{deps}"
            )
    e = ctx.reports.get("execution")
    if isinstance(e, ExecutionReport):
        tot = len(e.results)
        ok = sum(1 for r in e.results if r.outcome.value == "passou")
        if tot:
            lines.append(
                f"Execução: {ok}/{tot} passaram · sucesso global: "
                f"{'sim' if e.global_success else 'não'}"
            )
        else:
            lines.append("Execução: nenhum teste executado · nada foi validado")
        for r in e.results:
            if r.outcome.value != "passou":
                lines.append(
                    f"  [{r.outcome.value}] {r.name}: {(r.message or '').splitlines()[0][:160]}"
                )
    c = ctx.reports.get("coverage")
    measured = isinstance(c, CoverageReport) and c.measured and isinstance(e, ExecutionReport)
    if isinstance(c, CoverageReport) and not measured:
        # P-11: sem execução não há cobertura; o relatório só guarda a classificação.
        lines.append("Cobertura: não medida (nenhum teste executado nesta execução)")
        if c.pending_approval:
            lines.append("Classificação aguardando aprovação: " + ", ".join(c.pending_approval))
    elif isinstance(c, CoverageReport):
        lines.append(f"Cobertura automática: {c.summary}")
        if c.suite != "oficial" and c.automatable_with_test:
            lines.append(
                "  Suíte experimental: revise os testes e registre a aprovação com "
                "`sdqe aprovar-suite --por NOME` (ato humano; o SDQE não aprova sozinho)"
            )
        if c.uncovered_criteria:
            lines.append(f"  Critérios sem teste: {', '.join(c.uncovered_criteria)}")
        for req_cov in c.requirements:
            for crit_cov in req_cov.criteria:
                if crit_cov.open_parts:
                    parts = ", ".join(f'"{t}"' for t in crit_cov.open_parts)
                    label = (
                        "teste parcial" if crit_cov.status == "coberto_parcial" else crit_cov.status
                    )
                    lines.append(
                        f"  {crit_cov.criterion_id} ({label}): fronteira não escrita em {parts}"
                    )
        if c.manual_summary:
            lines.append(f"Testes manuais: {c.manual_summary}")
        if c.pending_approval:
            lines.append("Classificação aguardando aprovação: " + ", ".join(c.pending_approval))
        for fail in c.failures:
            lines.append(
                f"  Falha {fail.criterion_id} ({fail.kind}, {fail.item}): origem provável "
                f"{fail.origin} — {fail.basis}. Verificar de novo: {'; '.join(fail.recheck)}"
            )
    elif not measured and ctx.command in ("ciclo", "analisar"):
        lines.append("Cobertura: não medida (nenhum teste executado nesta execução)")
    if ctx.project.config.approval is None and isinstance(c, CoverageReport):
        lines.append(
            "Aviso: sem bloco 'approval' no sdqe.json, a classificação automático/manual não "
            "passa por aprovação humana"
        )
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
    tb = ctx.reports.get("testability")
    if isinstance(tb, testability.TestabilityReport):
        lines += testability.summarize(tb)
    tq = ctx.reports.get("test_quality")
    if isinstance(tq, test_quality.TestQualityReport):
        lines += _quality_lines(tq)
    sm = ctx.reports.get("spec_mutation")
    if isinstance(sm, SpecMutationReport):
        lines += _spec_mutation_lines(sm)
    lines += registro.console_lines(manifest.llm, manifest.ai_isolation)
    not_done = [f"{k} ({v})" for k, v in manifest.steps.items() if v in NOT_DONE]
    if not_done:
        lines.append(f"Etapas não concluídas: {', '.join(not_done)}")
    for err in manifest.errors:
        lines.append(f"! {err.step}/{err.code}: {err.message}")
        first = next((ln.strip() for ln in (err.detail or "").splitlines() if ln.strip()), "")
        if first and not first.startswith("Traceback") and first not in err.message:
            lines.append(f"    detalhe: {first[:300]}")
    lines += gate_lines(manifest.quality_gate)
    if manifest.risk_gate is not None:
        lines += risco.lines(manifest.risk_gate)
    lines.append(f"Relatórios: {ctx.run_dir.relative_to(ctx.project.root).as_posix()}/")
    return "\n".join(lines)


GATE_LABELS: dict[str, str] = {
    "aprovado": "aprovado",
    "aprovado_com_excecoes": "aprovado com exceções",
    "reprovado": "reprovado",
    "incompleto": "incompleto",
}


def gate_lines(gate: QualityGate | None) -> list[str]:
    """D-HO-07: com exceção humana, o resumo diz o status do gate, para que a aprovação com
    exceções nunca seja lida como aprovação integral."""
    if gate is None:
        return []
    exc = next((r for r in gate.reasons if r.code == EXCEPTION_REASON), None)
    dim = next((r for r in gate.reasons if r.code == dimensoes.GATE_REASON), None)
    parts = [f"perfil {gate.profile}"]
    if exc is not None:
        parts.append(f"exceções humanas em {', '.join(exc.items)}")
    if dim is not None:
        # NS-03: o gate só vale dentro do escopo avaliado; o resumo diz qual foi excluído.
        parts.append(f"dimensões não avaliadas: {', '.join(dim.items)}")
    if exc is None and dim is None:
        return []
    return [f"Quality Gate: {GATE_LABELS[gate.status]} ({'; '.join(parts)})"]


def _reason(code: str, artifact: str | None, items: list[str]) -> GateReason:
    return GateReason(code=code, artifact=artifact, items=sorted(set(items)))


def _official_reasons(cov: object) -> list[GateReason]:
    if not (isinstance(cov, CoverageReport) and cov.measured):
        # gate de CI: cobertura não medida nunca passa como oficial
        return [_reason("cobertura_nao_medida", "coverage.json", [])]
    not_official = [
        cc.criterion_id
        for rc in cov.requirements
        for cc in rc.criteria
        if cc.tests and cc.origin != "oficial"
    ]
    out = [_reason("sem_teste_oficial", "coverage.json", not_official)] if not_official else []
    # 0.2.0 (REQ-09.4): o gate oficial exige cobertura integral das obrigações aplicáveis.
    partial = [
        cc.criterion_id for rc in cov.requirements for cc in rc.criteria if cc.extent == "parcial"
    ]
    if partial:
        out.append(_reason("cobertura_parcial", "coverage.json", partial))
    return out


def exception_criteria(a: AnalysisReport) -> list[str]:
    """Critérios com pelo menos uma obrigação liberada por exceção humana (Human Override)."""
    return sorted(c.criterion_id for c in a.criterion_decisions if c.override_obligations)


def exception_lines(a: AnalysisReport) -> list[str]:
    """RF-002, RF-003, RF-006: o resumo mostra exceções ativas, expiradas e não confirmadas."""
    out: list[str] = []
    if crits := exception_criteria(a):
        out.append(
            f"exceções humanas ativas: {len(crits)} ({', '.join(crits)}); exceção autorizada não "
            "é cobertura nem comprovação de qualidade"
        )
    if a.unconfirmed_decisions:
        out.append("aguardando confirmação humana: " + ", ".join(a.unconfirmed_decisions))
    if a.expired_decisions:
        out.append("exceção expirada: " + ", ".join(a.expired_decisions))
    return out


def _quality_reasons(ctx: RunContext) -> list[GateReason]:
    out: list[GateReason] = []
    a = ctx.reports.get("analysis")
    if isinstance(a, AnalysisReport) and (crits := exception_criteria(a)):
        # D-HO-07: exceção humana é motivo próprio; sozinho não reprova o perfil padrão.
        out.append(_reason(EXCEPTION_REASON, "analysis.json", crits))
    e = ctx.reports.get("execution")
    c = ctx.reports.get("coverage")
    if isinstance(a, AnalysisReport) and (a.blocked_requirements or a.blocked_criteria):
        out.append(
            _reason(
                "critical_bloqueio", "analysis.json", a.blocked_criteria + a.blocked_requirements
            )
        )
    if isinstance(a, AnalysisReport) and (
        crit_problems := sorted(
            {
                f.criterion_id or f.id
                for f in a.findings
                if f.origin == "problema" and f.severity == "Critical"
            }
        )
    ):
        # Achado Critical que nasceu como problema (ex.: conflito entre fontes) é motivo
        # próprio do gate: a diferença de canal não o esconde (DEF-ACH-001).
        out.append(_reason("achado_critical", "analysis.json", crit_problems))
    if isinstance(a, AnalysisReport) and (held := sorted(generation_restrictions(a))):
        # Obrigação bloqueada ou pendente num critério liberado em parte: o gate não aprova
        # (na 0.1.3 o critério inteiro entrava em critical_bloqueio).
        out.append(_reason("obrigacao_retida", "analysis.json", held))
    pr = ctx.reports.get("prd_analysis")
    if isinstance(pr, PrdAnalysisReport):
        if pr.pending_rules:
            out.append(_reason("prd_regra_pendente", "prd_analysis.json", pr.pending_rules))
        if pr.premature_spec:
            out.append(_reason("spec_prematura", "prd_analysis.json", pr.premature_spec))
    if isinstance(e, ExecutionReport) and not e.global_success:
        failed = [r.test_id for r in e.results if r.outcome is TestOutcome.FAILED]
        not_run = [r.test_id for r in e.results if r.outcome is TestOutcome.ERROR]
        if failed:
            out.append(_reason("testes_falharam", "execution.json", failed))
        if not_run:
            out.append(_reason("testes_nao_executaram", "execution.json", not_run))
        if not failed and not not_run:
            out.append(_reason("execucao_sem_sucesso", "execution.json", []))
    if isinstance(c, CoverageReport):
        # Sem execução a cobertura não foi medida (P-11): só a aprovação pendente conta.
        if isinstance(e, ExecutionReport) and c.measured and c.uncovered_criteria:
            out.append(_reason("criterio_sem_teste", "coverage.json", c.uncovered_criteria))
        if c.pending_approval:
            out.append(_reason("classificacao_pendente", "coverage.json", c.pending_approval))
    me = ctx.reports.get("manual_execution")
    if isinstance(me, ManualExecutionReport):
        for st, code in (("falhou", "manual_falhou"), ("invalido", "manual_invalido")):
            ids = [r.criterion_id for r in me.results if r.status == st]
            if ids:
                out.append(_reason(code, "manual_execution.json", ids))
    m = ctx.reports.get("mutation")
    if isinstance(m, MutationReport) and not m.reference_passed:
        # Sem testes de referência verdes não há Mutation Score: é problema de qualidade.
        out.append(_reason("referencia_mutacao_falhou", "mutation.json", []))
    return out


def risk_assessment(ctx: RunContext) -> RiskGate | None:
    """P2: avaliação por risco, só com ``--gate-risco`` e o bloco ``risk`` no sdqe.json."""
    cfg = ctx.project.config.risk
    if not ctx.risk_gate or cfg is None:
        return None
    return risco.evaluate(cfg, ctx.reports)


def evaluate_gate(
    ctx: RunContext, status: RunStatus, steps: Mapping[str, str], *, require_official: bool
) -> QualityGate:
    """Quality Gate da execução: fonte única do código de saída e do bloco do manifest (N-01).

    Código 2 (incompleto): alguma etapa falhou, ficou parcial ou bloqueada (ou houve erro
    bloqueante); os motivos de qualidade continuam listados. Código 1 (reprovado): execução
    completa com algum motivo de qualidade. Código 0 (aprovado): nenhum motivo.
    ``require_official`` (``--exigir-oficial``): critério coberto só por testes que não são
    oficiais também é motivo de qualidade.
    """
    reasons: list[GateReason] = []
    if status is RunStatus.INCOMPLETE:
        not_done = [k for k, v in steps.items() if v in NOT_DONE]
        if not not_done:
            not_done = [e.step for e in ctx.errors if e.code not in NON_BLOCKING_ERRORS]
        reasons.append(_reason("etapa_incompleta", "manifest.json", not_done))
    if require_official:
        reasons += _official_reasons(ctx.reports.get("coverage"))
    reasons += _quality_reasons(ctx)
    dims = ctx.reports.get("dimensoes")
    if isinstance(dims, dimensoes.DimensionsReport) and (missing := dims.not_evaluated()):
        # NS-03: dimensão desligada é motivo próprio. Como a exceção humana, sozinha não reprova
        # o perfil padrão, mas a aprovação deixa de ser integral; no perfil oficial, reprova.
        reasons.append(_reason(dimensoes.GATE_REASON, "dimensoes.json", missing))
    if (rg := risk_assessment(ctx)) is not None:
        # P2 (D-P2-08): o risco só acrescenta motivos; nunca remove os demais.
        reasons += [_reason(code, "manifest.json", items) for code, items in risco.reasons(rg)]
    reasons.sort(key=lambda r: (r.code, r.items))
    # D-HO-07: no perfil padrão, a exceção humana sozinha não reprova, mas a aprovação deixa de
    # ser integral ("aprovado_com_excecoes"). No perfil oficial, ela reprova.
    informative = {EXCEPTION_REASON, dimensoes.GATE_REASON}
    blocking = [r for r in reasons if require_official or r.code not in informative]
    code: Literal[0, 1, 2] = 2 if status is RunStatus.INCOMPLETE else 1 if blocking else 0
    gate_status: GateStatus = ("aprovado", "reprovado", "incompleto")[code]
    if code == 0 and reasons:
        gate_status = "aprovado_com_excecoes"
    return QualityGate(
        code=code,
        status=gate_status,
        profile="oficial" if require_official else "padrao",
        reasons=reasons,
    )


def exit_code(ctx: RunContext, manifest: RunManifest, *, require_official: bool = False) -> int:
    """0 = sem problemas; 1 = problemas de qualidade encontrados; 2 = execução incompleta.

    O código vem do Quality Gate (``evaluate_gate``), a mesma função que grava o bloco
    ``quality_gate`` no manifest.
    """
    if manifest.quality_gate is not None and manifest.quality_gate.profile == (
        "oficial" if require_official else "padrao"
    ):
        return manifest.quality_gate.code
    return evaluate_gate(
        ctx, manifest.status, manifest.steps, require_official=require_official
    ).code
