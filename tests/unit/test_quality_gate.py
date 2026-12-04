"""N-01 (M1): o Quality Gate é produzido pelo núcleo e gravado no manifest.

CA-038..CA-042, CA-054, CA-067, CA-088 e CA-098 da spec do M1. O gate sai da mesma função
que define o código de saída; ``_legacy_exit_code`` é a cópia literal da função da 0.1.2,
usada só para provar que o código não mudou.
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any

import pytest

from sdqe.adapters import get_adapter
from sdqe.contracts import (
    AnalysisReport,
    CoverageReport,
    CriterionCoverage,
    ExecutionReport,
    ManualExecutionReport,
    ManualResult,
    MutationReport,
    PrdAnalysisReport,
    RequirementCoverage,
    RunManifest,
    RunStatus,
    TestOutcome,
    TestResult,
)
from sdqe.contracts.models import QualityGate
from sdqe.pipeline import RunContext, evaluate_gate, exit_code
from sdqe.project import Project


def _legacy_exit_code(ctx: RunContext, status: RunStatus, *, require_official: bool) -> int:
    """Cópia da ``exit_code`` da 0.1.2 (oráculo do teste de equivalência)."""
    if status is RunStatus.INCOMPLETE:
        return 2
    cov = ctx.reports.get("coverage")
    if require_official and not (isinstance(cov, CoverageReport) and cov.measured):
        return 1
    if require_official and isinstance(cov, CoverageReport):
        not_official = [
            cc.criterion_id
            for rc in cov.requirements
            for cc in rc.criteria
            if cc.tests and cc.origin != "oficial"
        ]
        if not_official:
            return 1
    a = ctx.reports.get("analysis")
    e = ctx.reports.get("execution")
    c = ctx.reports.get("coverage")
    if isinstance(a, AnalysisReport) and (a.blocked_requirements or a.blocked_criteria):
        return 1
    pr = ctx.reports.get("prd_analysis")
    if isinstance(pr, PrdAnalysisReport) and (pr.pending_rules or pr.premature_spec):
        return 1
    if isinstance(e, ExecutionReport) and not e.global_success:
        return 1
    if isinstance(c, CoverageReport) and (
        (isinstance(e, ExecutionReport) and c.measured and c.uncovered_criteria)
        or c.pending_approval
    ):
        return 1
    me = ctx.reports.get("manual_execution")
    if isinstance(me, ManualExecutionReport) and any(
        r.status in ("falhou", "invalido") for r in me.results
    ):
        return 1
    m = ctx.reports.get("mutation")
    if isinstance(m, MutationReport) and not m.reference_passed:
        return 1
    return 0


@pytest.fixture
def ctx(app_python: Path) -> RunContext:
    project = Project.load(app_python)
    return RunContext(project, get_adapter("python-pytest"), None, "ciclo")


def _analysis(blocked: list[str] | None = None) -> AnalysisReport:
    return AnalysisReport.model_construct(
        spec_path="spec/requisitos.md",
        spec_sha256="x",
        requirements_found=["RF-001"],
        criteria_found=["CA-001", "CA-002"],
        alerts=[],
        blocked_requirements=[],
        blocked_criteria=blocked or [],
        semantic_review="executada",
    )


def _result(tid: str, outcome: TestOutcome) -> TestResult:
    return TestResult.model_construct(
        test_id=tid, name=tid, file="tests/t.py", outcome=outcome, criterion_ids=["CA-001"]
    )


def _execution(outcomes: list[TestOutcome]) -> ExecutionReport:
    results = [_result(f"t{i}", o) for i, o in enumerate(outcomes)]
    ok = bool(results) and all(o is TestOutcome.PASSED for o in outcomes)
    return ExecutionReport.model_construct(
        adapter="python-pytest", command=[], exit_code=0, results=results, global_success=ok
    )


def _coverage(
    *,
    measured: bool = True,
    uncovered: list[str] | None = None,
    pending: list[str] | None = None,
    origin: str = "experimental",
) -> CoverageReport:
    crit = CriterionCoverage.model_construct(
        criterion_id="CA-001",
        text="x",
        status="coberto",
        tests=[_result("t0", TestOutcome.PASSED)],
        origin=origin,
    )
    return CoverageReport.model_construct(
        spec_sha256="x",
        requirements=[
            RequirementCoverage.model_construct(requirement_id="RF-001", title="t", criteria=[crit])
        ],
        uncovered_criteria=uncovered or [],
        measured=measured,
        pending_approval=pending or [],
    )


def _prd(pending: list[str] | None = None, premature: list[str] | None = None) -> PrdAnalysisReport:
    return PrdAnalysisReport.model_construct(
        pending_rules=pending or [], premature_spec=premature or []
    )


def _manual(status: str) -> ManualExecutionReport:
    return ManualExecutionReport.model_construct(
        results=[ManualResult.model_construct(criterion_id="CA-002", path="m.md", status=status)]
    )


def _mutation(ok: bool) -> MutationReport:
    return MutationReport.model_construct(reference_passed=ok, mutants=[])


SCENARIOS: dict[str, dict[str, Any]] = {
    "limpo": {},
    "critical": {"analysis": _analysis(["CA-002"])},
    "prd_pendente": {"prd_analysis": _prd(pending=["RN-001"])},
    "spec_prematura": {"prd_analysis": _prd(premature=["RF-001"])},
    "falhou": {"execution": _execution([TestOutcome.PASSED, TestOutcome.FAILED])},
    "nao_executou": {"execution": _execution([TestOutcome.ERROR])},
    "sem_teste": {"coverage": _coverage(uncovered=["CA-002"])},
    "pendente_aprovacao": {"coverage": _coverage(pending=["CA-001"])},
    "nao_medido": {"coverage": _coverage(measured=False)},
    "oficial": {"coverage": _coverage(origin="oficial")},
    "manual_falhou": {"manual_execution": _manual("falhou")},
    "manual_invalido": {"manual_execution": _manual("invalido")},
    "manual_passou": {"manual_execution": _manual("passou")},
    "referencia": {"mutation": _mutation(False)},
    "referencia_ok": {"mutation": _mutation(True)},
}

EXPECTED_REASON = {
    "critical": "critical_bloqueio",
    "prd_pendente": "prd_regra_pendente",
    "spec_prematura": "spec_prematura",
    "falhou": "testes_falharam",
    "nao_executou": "testes_nao_executaram",
    "sem_teste": "criterio_sem_teste",
    "pendente_aprovacao": "classificacao_pendente",
    "manual_falhou": "manual_falhou",
    "manual_invalido": "manual_invalido",
    "referencia": "referencia_mutacao_falhou",
}


def _load(ctx: RunContext, *names: str) -> None:
    ctx.reports.clear()
    base = {"execution": _execution([TestOutcome.PASSED]), "coverage": _coverage()}
    ctx.reports.update(base)
    for n in names:
        ctx.reports.update(SCENARIOS[n])


@pytest.mark.parametrize("scenario", sorted(EXPECTED_REASON))
def test_ca_098_cada_condicao_gera_o_motivo(ctx: RunContext, scenario: str) -> None:
    _load(ctx, scenario)
    gate = evaluate_gate(ctx, RunStatus.COMPLETE, {"coverage": "ok"}, require_official=False)
    assert gate.code == 1
    assert gate.status == "reprovado"
    assert EXPECTED_REASON[scenario] in {r.code for r in gate.reasons}


@pytest.mark.parametrize(
    ("names", "status", "official"),
    [
        (combo, status, official)
        for k in (0, 1, 2)
        for combo in itertools.combinations(sorted(SCENARIOS), k)
        for status in (RunStatus.COMPLETE, RunStatus.INCOMPLETE)
        for official in (False, True)
    ],
)
def test_ca_038_codigo_do_gate_igual_ao_da_0_1_2(
    ctx: RunContext, names: tuple[str, ...], status: RunStatus, official: bool
) -> None:
    _load(ctx, *names)
    steps = {"execution": "falhou"} if status is RunStatus.INCOMPLETE else {"execution": "ok"}
    gate = evaluate_gate(ctx, status, steps, require_official=official)
    assert gate.code == _legacy_exit_code(ctx, status, require_official=official)
    assert gate.status == {0: "aprovado", 1: "reprovado", 2: "incompleto"}[gate.code]
    assert gate.profile == ("oficial" if official else "padrao")


def test_ca_039_critical_e_o_unico_motivo(ctx: RunContext) -> None:
    _load(ctx, "critical")
    gate = evaluate_gate(ctx, RunStatus.COMPLETE, {"coverage": "ok"}, require_official=False)
    assert [(r.code, r.items) for r in gate.reasons] == [("critical_bloqueio", ["CA-002"])]
    assert gate.reasons[0].artifact == "analysis.json"


def test_ca_040_incompleta_mantem_motivos_de_qualidade(ctx: RunContext) -> None:
    _load(ctx, "falhou")
    gate = evaluate_gate(
        ctx, RunStatus.INCOMPLETE, {"execution": "parcial"}, require_official=False
    )
    assert gate.code == 2
    assert gate.status == "incompleto"
    assert {"etapa_incompleta", "testes_falharam"} <= {r.code for r in gate.reasons}


def test_ca_067_etapas_puladas_nao_entram(ctx: RunContext) -> None:
    _load(ctx)
    steps = {"execution": "falhou", "generation": "pulado", "impact": "nao_aplicavel"}
    gate = evaluate_gate(ctx, RunStatus.INCOMPLETE, steps, require_official=False)
    inc = [r for r in gate.reasons if r.code == "etapa_incompleta"]
    assert len(inc) == 1
    assert inc[0].items == ["execution"]
    assert not any("generation" in r.items or "impact" in r.items for r in gate.reasons)


def test_ca_054_completa_com_falha_e_reprovada(ctx: RunContext) -> None:
    _load(ctx, "falhou")
    gate = evaluate_gate(ctx, RunStatus.COMPLETE, {"execution": "ok"}, require_official=False)
    assert (gate.code, gate.status) == (1, "reprovado")
    falhou = next(r for r in gate.reasons if r.code == "testes_falharam")
    assert falhou.items == ["t1"]


def test_ca_041_score_de_mutacao_nao_muda_o_gate(ctx: RunContext) -> None:
    codes = []
    for score in (40.0, 90.0):
        _load(ctx)
        ctx.reports["mutation"] = MutationReport.model_construct(
            reference_passed=True, mutants=[], score=score
        )
        codes.append(evaluate_gate(ctx, RunStatus.COMPLETE, {}, require_official=False).code)
    assert codes == [0, 0]


def test_ca_042_motivo_tem_code_artifact_items(ctx: RunContext) -> None:
    _load(ctx, "falhou", "sem_teste", "referencia")
    gate = evaluate_gate(ctx, RunStatus.COMPLETE, {}, require_official=False)
    for r in gate.reasons:
        data = r.model_dump()
        assert set(data) == {"code", "artifact", "items"}


def test_ca_088_perfil_oficial(ctx: RunContext) -> None:
    _load(ctx)
    gate = evaluate_gate(ctx, RunStatus.COMPLETE, {}, require_official=True)
    assert gate.profile == "oficial"
    assert gate.code == 1
    off = next(r for r in gate.reasons if r.code == "sem_teste_oficial")
    assert off.items == ["CA-001"]
    _load(ctx, "nao_medido")
    gate = evaluate_gate(ctx, RunStatus.COMPLETE, {}, require_official=True)
    assert "cobertura_nao_medida" in {r.code for r in gate.reasons}


def test_motivos_em_ordem_deterministica(ctx: RunContext) -> None:
    _load(ctx, "referencia", "falhou", "critical")
    gate = evaluate_gate(ctx, RunStatus.COMPLETE, {}, require_official=False)
    assert [r.code for r in gate.reasons] == sorted(r.code for r in gate.reasons)


def test_ca_038_manifest_grava_o_gate_igual_ao_codigo_de_saida(ctx: RunContext) -> None:
    from sdqe.contracts import InputVersions

    _load(ctx, "falhou")
    ctx.steps["execution"] = "ok"
    manifest = ctx.finish(InputVersions(spec_path="spec/requisitos.md", spec_sha256="x"))
    assert isinstance(manifest.quality_gate, QualityGate)
    assert manifest.quality_gate.code == exit_code(ctx, manifest) == 1
    data = json.loads((ctx.run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert data["quality_gate"]["code"] == 1
    assert data["schema_version"] == "1.1"
    assert RunManifest.model_validate(data).quality_gate == manifest.quality_gate


def test_exigir_oficial_gravado_no_manifest(app_python: Path) -> None:
    from sdqe.contracts import InputVersions
    from sdqe.pipeline import build_context

    ctx = build_context(app_python, "ciclo", use_llm=False, require_official=True)
    ctx.reports["coverage"] = _coverage(measured=False)
    manifest = ctx.finish(InputVersions(spec_path="spec/requisitos.md", spec_sha256="x"))
    assert manifest.quality_gate is not None
    assert manifest.quality_gate.profile == "oficial"
    assert exit_code(ctx, manifest, require_official=True) == manifest.quality_gate.code == 1
