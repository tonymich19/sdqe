"""Camada de indicadores do dashboard (M1): produz o documento ``indicators.v1``.

Depende só de ``sdqe.contracts`` (CA-053): lê ``.sdqe/runs`` e recebe de fora a referência
(hashes atuais do projeto) e os IDs da spec atual. Sem referência, usa os inputs do último
ciclo (``execucao_base``). O resultado é determinístico: não tem data de geração, e
``as_of`` é o maior ``finished_at`` das execuções usadas (CA-049).
"""

from __future__ import annotations

from collections.abc import Callable
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from sdqe.contracts.indicators import (
    INDICATOR_IDS,
    Attempt,
    ChangeImpact,
    Completeness,
    Generator,
    Glossary,
    Indicator,
    Indicators,
    IndicatorsDocument,
    ProjectInfo,
    QualitySummary,
    Reference,
    RunRef,
    Snapshot,
    Source,
    Temporal,
    UnresolvedCritical,
)
from sdqe.indicadores import calculos as calc
from sdqe.indicadores.documento import Registry, canonical_json, collect_refs
from sdqe.indicadores.glossario import glossary
from sdqe.indicadores.integridade import Violation, verificar
from sdqe.indicadores.leitura import HASH_KEYS, Run, read_runs
from sdqe.indicadores.selecao import ARTIFACT, history, required_inputs, select

__all__ = ["Violation", "calcular", "canonical_json", "verificar"]

LABELS = {
    "specification_quality": "Specification Quality",
    "requirement_coverage": "Requirement Coverage",
    "specification_compliance": "Specification Compliance",
    "test_pass_rate": "Test Pass Rate",
    "code_mutation_score": "Code Mutation Score",
    "specification_mutation_score": "Specification Mutation Score",
    "quality_gate": "Quality Gate",
}
METRIC = {
    "specification_quality": ("validation_readiness", "Validation Readiness"),
    "requirement_coverage": ("requirement_coverage", "Requirement Coverage"),
    "specification_compliance": ("proven_compliance", "Conformidade comprovada"),
    "test_pass_rate": ("test_pass_rate", "Test Pass Rate"),
    "code_mutation_score": ("code_mutation_score", "Code Mutation Score"),
    "specification_mutation_score": (
        "specification_mutation_score",
        "Specification Mutation Score",
    ),
    "quality_gate": ("quality_gate", "Quality Gate"),
}


def _version() -> str:
    try:
        return version("sdqe")
    except PackageNotFoundError:  # pragma: no cover - pacote sempre instalado nos testes
        return "desconhecida"


def _reference(runs: list[Run], given: dict[str, str | None] | None) -> Reference:
    if given is not None:
        return Reference(source="projeto", inputs={k: given.get(k) for k in HASH_KEYS})
    cycles = [r for r in runs if r.command == "ciclo"] or runs
    if not cycles:
        return Reference(source="execucao_base", inputs=dict.fromkeys(HASH_KEYS))
    base = cycles[-1]
    return Reference(source="execucao_base", run_id=base.run_id, inputs=base.inputs)


def _measurer(name: str, reg: Registry, runs: list[Run]) -> Callable[[Run], calc.Measurement]:
    cache: dict[str, calc.Measurement] = {}
    qual = [r for r in runs if r.command == "qualificar"]

    def run(r: Run) -> calc.Measurement:
        if r.run_id not in cache:
            fn: dict[str, Callable[[], calc.Measurement]] = {
                "specification_quality": lambda: calc.specification_quality(r, reg),
                "requirement_coverage": lambda: calc.requirement_coverage(r, reg),
                "specification_compliance": lambda: calc.specification_compliance(r, reg),
                "test_pass_rate": lambda: calc.test_pass_rate(r, reg, qual),
                "code_mutation_score": lambda: calc.mutation_score(r, reg, "mutation"),
                "specification_mutation_score": lambda: calc.mutation_score(
                    r, reg, "spec_mutation"
                ),
                "quality_gate": lambda: calc.quality_gate(r, reg),
            }
            cache[r.run_id] = fn[name]()
        return cache[r.run_id]

    return run


def _indicator(
    name: str,
    runs: list[Run],
    ref: Reference,
    spec_ids: set[str] | None,
    reg: Registry,
    failed: list[Attempt],
) -> Indicator:
    inputs = ref.inputs
    sel = select(name, runs, inputs)
    measure = _measurer(name, reg, runs)
    failed += [Attempt(indicator=name, run_id=rid) for rid in sel.newer_failed]
    hist = history(name, sel, measure, runs, inputs, spec_ids, reg)
    mname, mlabel = METRIC[name]
    common: dict[str, Any] = {
        "id": name,
        "label": LABELS[name],
        "required_inputs": required_inputs(name, inputs),
        "latest_attempt": sel.latest_attempt,
        "critical_history": hist,
    }
    if sel.selected is None:
        invalid = sel.any_invalid
        tampered = any(r.load(ARTIFACT[name]).code == "artefato_adulterado" for r in sel.producers)
        if tampered:
            why = calc.reason(
                "artefato_adulterado", "artefato com sha256 diferente do gravado no manifest"
            )
        elif invalid:
            why = calc.reason(
                "artefato_invalido", "artefato inválido: não passa no contrato do formato detectado"
            )
        else:
            why = calc.reason("sem_execucao", "nenhuma execução produziu este indicador")
        return Indicator(
            **common,
            classification=None,
            availability="invalido" if invalid else "ausente",
            availability_reason=why,
            freshness=None,
            metric=calc.empty_metric(mname, mlabel),
        )
    run = sel.selected
    m = measure(run)
    availability = m.availability
    if availability == "disponivel" and not run.complete:
        availability = "incompleto"
    classification = m.classification
    if availability in ("ausente", "invalido", "nao_aplicavel"):
        classification = None
    if availability == "incompleto" and classification == "adequado":
        classification = "atencao"
    reasons = sorted(m.reasons, key=lambda r: (r.code, r.items))
    return Indicator(
        **common,
        classification=classification,  # type: ignore[arg-type]
        availability=availability,  # type: ignore[arg-type]
        availability_reason=m.availability_reason,
        freshness=None if availability == "ausente" else sel.freshness,  # type: ignore[arg-type]
        mismatched_inputs=sel.mismatched,
        data_origin=run.manifest.data_origin,
        source=Source(
            run_id=run.run_id,
            command=run.command,
            artifacts=m.artifacts,
            complementary=m.complementary,
        ),
        metric=m.metric or calc.empty_metric(mname, mlabel),
        secondary_metrics=m.secondary,
        counts=m.counts,
        items=m.items,
        reasons=reasons,
        limitations=sorted(set(m.limitations)),
        gate=m.gate,
        breakdown=m.breakdown,
        gate_context=m.gate_context,
    )


def _change_impact(runs: list[Run], ref: Reference, reg: Registry) -> ChangeImpact:
    """1.1 (RF-016 do M4.0): impacto de mudança pelas regras de seleção do RF-007."""
    sel = select("change_impact", runs, ref.inputs)
    if sel.selected is None:
        if any(r.load("impact").code == "artefato_adulterado" for r in sel.producers):
            why = calc.reason(
                "artefato_adulterado", "artefato com sha256 diferente do gravado no manifest"
            )
        elif sel.any_invalid:
            why = calc.reason("artefato_invalido", "impact.json inválido")
        else:
            why = calc.reason("sem_impacto", "nenhuma execução gravou impact.json")
        return ChangeImpact(
            availability="invalido" if sel.any_invalid else "ausente",
            availability_reason=why,
            freshness=None,
            run_id=None,
        )
    run = sel.selected
    aid = reg.artifact(run, "impact")
    return ChangeImpact(
        availability="disponivel",
        freshness=sel.freshness,  # type: ignore[arg-type]
        run_id=run.run_id,
        mismatched_inputs=sel.mismatched,
        detail=calc.detail(reg, "impacto", {"impacto": (aid, "")}),
    )


def _snapshot(inds: dict[str, Indicator], failed: list[Attempt]) -> Snapshot:
    stale = [n for n, i in inds.items() if i.freshness == "desatualizado"]

    def by(av: str) -> list[str]:
        return [n for n, i in inds.items() if i.availability == av]

    counts = {"adequado": 0, "atencao": 0, "critico": 0, "sem_classificacao": 0}
    for i in inds.values():
        counts[i.classification or "sem_classificacao"] += 1
    unresolved = [
        UnresolvedCritical(indicator=n, run_id=rec.run_id, items=rec.items)
        for n, i in inds.items()
        for rec in i.critical_history
        if not rec.resolved
    ]
    return Snapshot(
        temporal=Temporal(consistent=not stale, stale=stale),
        completeness=Completeness(
            complete=all(i.availability in ("disponivel", "nao_aplicavel") for i in inds.values()),
            missing=by("ausente"),
            incomplete=by("incompleto"),
            invalid=by("invalido"),
        ),
        quality=QualitySummary(counts=counts, unresolved_critical=unresolved),
        newer_failed_attempts=failed,
    )


def calcular(
    root: Path,
    *,
    reference: dict[str, str | None] | None,
    spec_ids: set[str] | None = None,
    data_origin: str | None = None,
    generator_version: str | None = None,
) -> IndicatorsDocument:
    """Documento indicators.v1 das execuções em ``root/.sdqe/runs``."""
    runs = read_runs(root)
    ref = _reference(runs, reference)
    reg = Registry()
    failed: list[Attempt] = []
    inds = {n: _indicator(n, runs, ref, spec_ids, reg, failed) for n in INDICATOR_IDS}
    impact = _change_impact(runs, ref, reg)
    dumped = [i.model_dump(mode="json") for i in inds.values()]
    used = collect_refs([*dumped, impact.model_dump(mode="json")])
    evidence = [reg.evidences[e] for e in sorted(used) if e in reg.evidences]
    art_ids = (
        {e.artifact for e in evidence}
        | {a for i in inds.values() if i.source for a in i.source.artifacts}
        | {c.artifact for i in inds.values() if i.source for c in i.source.complementary}
    )
    artifacts = [reg.artifacts[a] for a in sorted(art_ids)]
    run_ids = {a.run_id for a in artifacts}
    used_runs = [r for r in runs if r.run_id in run_ids]
    return IndicatorsDocument(
        generator=Generator(version=generator_version or _version()),
        project=ProjectInfo(data_origin=data_origin or "nao_declarada"),  # type: ignore[arg-type]
        as_of=max((r.finished_at or "" for r in used_runs), default=None) or None,
        reference=ref,
        runs=[
            RunRef(
                run_id=r.run_id,
                command=r.command,
                finished_at=r.finished_at,
                status=r.manifest.status.value,
                format=r.format,
                data_origin=r.manifest.data_origin,
                inputs=r.inputs,
                quality_gate_status=r.manifest.quality_gate.status
                if r.manifest.quality_gate
                else None,
            )
            for r in used_runs
        ],
        artifacts=artifacts,
        evidence=evidence,
        indicators=Indicators(**inds),
        snapshot=_snapshot(inds, failed),
        glossary=Glossary(**glossary(dumped)),
        change_impact=impact,
    )
