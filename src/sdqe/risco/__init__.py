"""P2 — Risk-Based Quality Gates (docs/p2/requisitos.md, RF-P2-03/04; D-P2-06..09).

* Níveis, requisitos e políticas vêm do ``sdqe.json`` (bloco ``risk``), declarados por pessoa.
  O SDQE não sugere nível nem valor; sem o bloco, nada aqui roda.
* O risco só endurece o gate: acrescenta ``evidencia_risco_insuficiente`` e
  ``risco_nao_classificado``. Nunca remove motivo existente (Art. VII).
* Ausência de evidência não é evidência: sem cobertura medida, toda exigência falta.
* ``manual_validation = dispensavel`` só com ``autonomia: true`` no nível e nada faltando
  (Art. IX: autonomia conquistada por evidência). É informação; o SDQE não pula etapa.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

from pydantic import BaseModel

from sdqe.contracts import (
    AnalysisReport,
    CoverageReport,
    CriterionCoverage,
    ManualExecutionReport,
    MutationReport,
    TestOutcome,
)
from sdqe.contracts.models import RiskGate, RiskRequirement
from sdqe.contracts.reviews import HumanRecordsReport
from sdqe.project import RiskConfig, RiskPolicy

REASON_MISSING = "evidencia_risco_insuficiente"
REASON_UNCLASSIFIED = "risco_nao_classificado"
_BAD_STATUS = {"sem_teste", "nao_medido", "bloqueado_critical"}


def _applicable(crits: list[CriterionCoverage]) -> list[CriterionCoverage]:
    return [c for c in crits if c.status != "nao_aplicavel"]


def _passed(crits: list[CriterionCoverage], _r: Mapping[str, BaseModel], _p: RiskPolicy) -> bool:
    tests = [t for c in crits for t in c.tests]
    return (
        bool(tests)
        and all(t.outcome is TestOutcome.PASSED for t in tests)
        and not any(c.status in _BAD_STATUS for c in crits)
    )


def _official(crits: list[CriterionCoverage], _r: Mapping[str, BaseModel], _p: RiskPolicy) -> bool:
    with_tests = [c for c in crits if c.tests]
    return bool(with_tests) and all(c.origin == "oficial" for c in with_tests)


def _no_exception(
    crits: list[CriterionCoverage], r: Mapping[str, BaseModel], _p: RiskPolicy
) -> bool:
    if any(c.exception for c in crits):
        return False
    a = r.get("analysis")
    ids = {c.criterion_id for c in crits}
    return not (
        isinstance(a, AnalysisReport)
        and any(cd.override_obligations for cd in a.criterion_decisions if cd.criterion_id in ids)
    )


def _manual(crits: list[CriterionCoverage], r: Mapping[str, BaseModel], _p: RiskPolicy) -> bool:
    me = r.get("manual_execution")
    results = (
        {m.criterion_id: m.status for m in me.results}
        if isinstance(me, ManualExecutionReport)
        else {}
    )
    for c in crits:
        if c.manual_result is not None:
            results.setdefault(c.criterion_id, c.manual_result.status)
    return bool(crits) and all(results.get(c.criterion_id) == "passou" for c in crits)


def _assertions(crits: list[CriterionCoverage], r: Mapping[str, BaseModel], _p: RiskPolicy) -> bool:
    hr = r.get("registros_humanos")
    reviewed: set[str] = set()
    if isinstance(hr, HumanRecordsReport):
        for e in hr.traceability:
            if e.valid and e.origin == "pessoa":
                reviewed |= {
                    c for c in e.criteria if e.coverage.get(c, "indeterminada") != "sem_cobertura"
                }
    with_tests = [c for c in crits if c.tests]
    return bool(with_tests) and all(c.criterion_id in reviewed for c in with_tests)


def _mutation(crits: list[CriterionCoverage], r: Mapping[str, BaseModel], p: RiskPolicy) -> bool:
    m = r.get("mutation")
    return (
        isinstance(m, MutationReport)
        and m.reference_passed
        and m.score is not None
        and p.mutation_score_min is not None
        and m.score >= p.mutation_score_min
    )


CHECKS: dict[
    str, Callable[[list[CriterionCoverage], Mapping[str, BaseModel], RiskPolicy], bool]
] = {
    "testes_passaram": _passed,
    "testes_oficiais": _official,
    "sem_excecao_humana": _no_exception,
    "execucao_manual": _manual,
    "assercoes_revisadas": _assertions,
    "mutation_score_min": _mutation,
}


def _requirements(cfg: RiskConfig, reports: Mapping[str, BaseModel]) -> list[str]:
    ids = set(cfg.requirements)
    cov = reports.get("coverage")
    if isinstance(cov, CoverageReport):
        ids |= {r.requirement_id for r in cov.requirements}
    a = reports.get("analysis")
    if isinstance(a, AnalysisReport):
        ids |= set(a.requirements_found)
    return sorted(ids)


def evaluate(cfg: RiskConfig, reports: Mapping[str, BaseModel]) -> RiskGate:
    cov = reports.get("coverage")
    by_req: dict[str, list[CriterionCoverage]] = {}
    if isinstance(cov, CoverageReport) and cov.measured:
        by_req = {r.requirement_id: _applicable(list(r.criteria)) for r in cov.requirements}
    rows: list[RiskRequirement] = []
    for rid in _requirements(cfg, reports):
        level = cfg.requirements.get(rid)
        policy = cfg.policy.get(level, RiskPolicy()) if level else RiskPolicy()
        required = policy.required()
        crits = by_req.get(rid, [])
        met = sorted(k for k in required if CHECKS[k](crits, reports, policy))
        missing = sorted(set(required) - set(met))
        rows.append(
            RiskRequirement(
                requirement_id=rid,
                level=level,
                required=required,
                met=met,
                missing=missing,
                manual_validation=(
                    "dispensavel"
                    if level is not None and policy.autonomia and not missing
                    else "necessaria"
                ),
            )
        )
    return RiskGate(levels=list(cfg.levels), requirements=rows)


def reasons(gate: RiskGate) -> list[tuple[str, list[str]]]:
    out: list[tuple[str, list[str]]] = []
    if miss := [r.requirement_id for r in gate.requirements if r.level and r.missing]:
        out.append((REASON_MISSING, miss))
    if unc := [r.requirement_id for r in gate.requirements if r.level is None]:
        out.append((REASON_UNCLASSIFIED, unc))
    return out


def lines(gate: RiskGate) -> list[str]:
    out = ["Gate por risco (níveis e políticas declarados por pessoa no sdqe.json):"]
    for r in gate.requirements:
        lvl = r.level or "sem nível declarado"
        falta = f"; falta: {', '.join(r.missing)}" if r.missing else ""
        out.append(
            f"  {r.requirement_id} [{lvl}] exige: {', '.join(r.required) or 'nada'}{falta}; "
            f"validação manual {r.manual_validation}"
        )
    return out
