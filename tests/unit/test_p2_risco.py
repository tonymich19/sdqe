"""P2 — gate por risco (docs/p2/requisitos.md, RF-P2-03 e RF-P2-04).

Níveis e políticas abaixo são FICTÍCIOS, só para o teste: o SDQE não tem nível nem valor padrão.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from sdqe.adapters import get_adapter
from sdqe.contracts import (
    CoverageReport,
    CriterionCoverage,
    ExecutionReport,
    ManualExecutionReport,
    ManualResult,
    MutationReport,
    RequirementCoverage,
    RunStatus,
    TestOutcome,
    TestResult,
)
from sdqe.contracts.reviews import CheckedTraceEntry, HumanRecordsReport
from sdqe.pipeline import RunContext, evaluate_gate
from sdqe.project import Project, ProjectConfig, RiskConfig
from sdqe.risco import evaluate

POLICY: dict[str, Any] = {
    "levels": ["nivel-a", "nivel-b"],
    "requirements": {"RF-001": "nivel-a", "RF-002": "nivel-b"},
    "policy": {
        "nivel-a": {"testes_passaram": True, "testes_oficiais": True, "autonomia": True},
        "nivel-b": {},
    },
}


def _t(tid: str, crit: str, outcome: TestOutcome = TestOutcome.PASSED) -> TestResult:
    return TestResult.model_construct(
        test_id=tid, name=tid, file="tests/t.py", outcome=outcome, criterion_ids=[crit]
    )


def _crit(cid: str, *, tests: list[TestResult] | None = None, **kw: Any) -> CriterionCoverage:
    base: dict[str, Any] = {
        "criterion_id": cid,
        "text": "x",
        "status": "coberto" if tests else "sem_teste",
        "tests": tests or [],
        "origin": "oficial" if tests else None,
        "exception": False,
        "manual_result": None,
    }
    base.update(kw)
    return CriterionCoverage.model_construct(**base)


def _cov(*reqs: tuple[str, list[CriterionCoverage]]) -> CoverageReport:
    return CoverageReport.model_construct(
        spec_sha256="x",
        requirements=[
            RequirementCoverage.model_construct(requirement_id=r, title="t", criteria=c)
            for r, c in reqs
        ],
        uncovered_criteria=[],
        measured=True,
        pending_approval=[],
    )


def _good() -> CoverageReport:
    return _cov(
        (
            "RF-001",
            [
                _crit("CA-001", tests=[_t("a", "CA-001")]),
                _crit("CA-002", tests=[_t("b", "CA-002")]),
            ],
        ),
        ("RF-002", [_crit("CA-003", tests=[_t("c", "CA-003")])]),
    )


def _exec(*outcomes: TestOutcome) -> ExecutionReport:
    res = [_t(f"t{i}", "CA-001", o) for i, o in enumerate(outcomes)]
    return ExecutionReport.model_construct(
        adapter="python-pytest",
        command=[],
        exit_code=0,
        results=res,
        global_success=all(o is TestOutcome.PASSED for o in outcomes),
    )


def _cfg(**over: Any) -> RiskConfig:
    data = {**POLICY, **over}
    return RiskConfig.model_validate(data)


@pytest.fixture
def ctx(app_python: Path) -> RunContext:
    project = Project.load(app_python)
    project.config = project.config.model_copy(update={"risk": _cfg()})
    c = RunContext(project, get_adapter("python-pytest"), None, "ciclo")
    c.risk_gate = True
    return c


# RF-P2-03 ---------------------------------------------------------------------------------


def test_ca_p2_020_sem_bloco_nada_muda(app_python: Path) -> None:
    project = Project.load(app_python)
    assert project.config.risk is None
    c = RunContext(project, get_adapter("python-pytest"), None, "ciclo")
    c.reports.update({"coverage": _good(), "execution": _exec(TestOutcome.PASSED)})
    gate = evaluate_gate(c, RunStatus.COMPLETE, {}, require_official=False)
    assert (gate.code, gate.status, gate.reasons) == (0, "aprovado", [])


@pytest.mark.parametrize(
    "over",
    [
        {"levels": []},
        {"levels": ["x", "x"]},
        {"requirements": {"RF-001": "inexistente"}},
        {"policy": {"inexistente": {}}},
        {"policy": {"nivel-a": {"chave_desconhecida": True}}},
        {"policy": {"nivel-a": {"mutation_score_min": 101}}},
        {"policy": {"nivel-a": {"mutation_score_min": -1}}},
        {"outra": 1},
    ],
)
def test_ca_p2_021_configuracao_invalida(over: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        _cfg(**over)


def test_ca_p2_021_bloco_no_sdqe_json() -> None:
    cfg = ProjectConfig.model_validate(
        {
            "spec": "s.md",
            "adapter": "python-pytest",
            "source_paths": ["app"],
            "generated_tests_dir": "t",
            "risk": POLICY,
        }
    )
    assert cfg.risk is not None
    assert cfg.risk.levels == ["nivel-a", "nivel-b"]


def test_ca_p2_022_sem_valor_padrao_ligado() -> None:
    p = _cfg(policy={"nivel-a": {}}).policy["nivel-a"]
    assert p.required() == []
    assert p.autonomia is False
    assert p.mutation_score_min is None


# RF-P2-04 ---------------------------------------------------------------------------------


def _gate(ctx: RunContext, **reports: Any):  # type: ignore[no-untyped-def]
    ctx.reports.clear()
    ctx.reports.update({"execution": _exec(TestOutcome.PASSED), "coverage": _good(), **reports})
    return evaluate_gate(ctx, RunStatus.COMPLETE, {}, require_official=False)


def test_ca_p2_031_032_evidencia_presente_aprova(ctx: RunContext) -> None:
    gate = _gate(ctx)
    assert (gate.code, gate.status) == (0, "aprovado")
    rg = evaluate(ctx.project.config.risk, ctx.reports)  # type: ignore[arg-type]
    r1 = next(r for r in rg.requirements if r.requirement_id == "RF-001")
    assert (r1.level, r1.required, r1.missing) == (
        "nivel-a",
        ["testes_oficiais", "testes_passaram"],
        [],
    )
    assert r1.met == ["testes_oficiais", "testes_passaram"]


def test_ca_p2_032_evidencia_faltando_reprova(ctx: RunContext) -> None:
    cov = _cov(
        ("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001")], origin="experimental")]),
        ("RF-002", [_crit("CA-003", tests=[_t("c", "CA-003")])]),
    )
    gate = _gate(ctx, coverage=cov)
    assert (gate.code, gate.status) == (1, "reprovado")
    reason = next(r for r in gate.reasons if r.code == "evidencia_risco_insuficiente")
    assert reason.items == ["RF-001"]


def test_ca_p2_033_requisito_sem_nivel(ctx: RunContext) -> None:
    ctx.project.config = ctx.project.config.model_copy(
        update={"risk": _cfg(requirements={"RF-001": "nivel-a"})}
    )
    gate = _gate(ctx)
    reason = next(r for r in gate.reasons if r.code == "risco_nao_classificado")
    assert reason.items == ["RF-002"]
    assert gate.code == 1


def test_ca_p2_034_risco_nunca_remove_motivo(ctx: RunContext) -> None:
    gate = _gate(ctx, execution=_exec(TestOutcome.PASSED, TestOutcome.FAILED))
    assert "testes_falharam" in {r.code for r in gate.reasons}
    assert gate.code == 1


def test_ca_p2_035_autonomia(ctx: RunContext) -> None:
    _gate(ctx)
    rg = evaluate(ctx.project.config.risk, ctx.reports)  # type: ignore[arg-type]
    by = {r.requirement_id: r.manual_validation for r in rg.requirements}
    assert by == {"RF-001": "dispensavel", "RF-002": "necessaria"}  # nivel-b sem autonomia
    cov = _cov(
        ("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001", TestOutcome.FAILED)])]),
        ("RF-002", [_crit("CA-003", tests=[_t("c", "CA-003")])]),
    )
    rg = evaluate(ctx.project.config.risk, {"coverage": cov})  # type: ignore[arg-type]
    assert rg.requirements[0].manual_validation == "necessaria"


def test_ca_p2_036_sem_opcao_nada_aparece(ctx: RunContext) -> None:
    ctx.risk_gate = False
    cov = _cov(("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001")], origin="experimental")]))
    gate = _gate(ctx, coverage=cov)
    assert gate.code == 0
    assert not {r.code for r in gate.reasons} & {
        "evidencia_risco_insuficiente",
        "risco_nao_classificado",
    }


def test_ca_p2_037_quality_gate_inalterado(ctx: RunContext) -> None:
    from sdqe.contracts.models import GateStatus, QualityGate

    assert set(GateStatus.__args__) == {  # type: ignore[attr-defined]
        "aprovado",
        "aprovado_com_excecoes",
        "reprovado",
        "incompleto",
    }
    assert set(QualityGate.model_fields) == {"code", "status", "profile", "reasons"}


def _only(level_policy: dict[str, Any], cov: CoverageReport, **reports: Any) -> list[str]:
    cfg = _cfg(levels=["n"], requirements={"RF-001": "n"}, policy={"n": level_policy})
    rg = evaluate(cfg, {"coverage": cov, **reports})
    return rg.requirements[0].missing


def test_ca_p2_038_definicoes() -> None:
    ok = _cov(("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001")])]))
    none = _cov(("RF-001", [_crit("CA-001")]))
    na = _crit("CA-009", status="nao_aplicavel")
    # testes_passaram
    assert _only({"testes_passaram": True}, ok) == []
    assert _only({"testes_passaram": True}, none) == ["testes_passaram"]
    fail = _cov(("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001", TestOutcome.FAILED)])]))
    assert _only({"testes_passaram": True}, fail) == ["testes_passaram"]
    with_na = _cov(("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001")]), na]))
    assert _only({"testes_passaram": True}, with_na) == []
    # testes_oficiais
    exp = _cov(("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001")], origin="qualificada")]))
    assert _only({"testes_oficiais": True}, exp) == ["testes_oficiais"]
    assert _only({"testes_oficiais": True}, none) == ["testes_oficiais"]
    # sem_excecao_humana
    exc = _cov(("RF-001", [_crit("CA-001", tests=[_t("a", "CA-001")], exception=True)]))
    assert _only({"sem_excecao_humana": True}, exc) == ["sem_excecao_humana"]
    assert _only({"sem_excecao_humana": True}, ok) == []
    # execucao_manual
    man_ok = ManualResult.model_construct(criterion_id="CA-001", path="m", status="passou")
    man_bad = ManualResult.model_construct(criterion_id="CA-001", path="m", status="pendente")
    assert _only({"execucao_manual": True}, ok) == ["execucao_manual"]
    m1 = _cov(("RF-001", [_crit("CA-001", manual_result=man_ok, status="avaliacao_humana")]))
    m2 = _cov(("RF-001", [_crit("CA-001", manual_result=man_bad, status="avaliacao_humana")]))
    assert _only({"execucao_manual": True}, m1) == []
    assert _only({"execucao_manual": True}, m2) == ["execucao_manual"]
    me = ManualExecutionReport.model_construct(results=[man_ok])
    assert _only({"execucao_manual": True}, ok, manual_execution=me) == []
    # mutation_score_min
    mut = MutationReport.model_construct(reference_passed=True, score=80.0, mutants=[])
    assert _only({"mutation_score_min": 80}, ok, mutation=mut) == []
    assert _only({"mutation_score_min": 81}, ok, mutation=mut) == ["mutation_score_min"]
    assert _only({"mutation_score_min": 1}, ok) == ["mutation_score_min"]
    bad_ref = MutationReport.model_construct(reference_passed=False, score=None, mutants=[])
    assert _only({"mutation_score_min": 1}, ok, mutation=bad_ref) == ["mutation_score_min"]
    # assercoes_revisadas
    entry = CheckedTraceEntry.model_construct(
        test="a",
        criteria=["CA-001"],
        origin="pessoa",
        author="P",
        coverage={"CA-001": "completa"},
        valid=True,
        invalid_reasons=[],
    )
    hr = HumanRecordsReport.model_construct(traceability=[entry], failure_reviews=[])
    assert _only({"assercoes_revisadas": True}, ok) == ["assercoes_revisadas"]
    assert _only({"assercoes_revisadas": True}, ok, registros_humanos=hr) == []
    stale = entry.model_copy(update={"valid": False})
    hr2 = HumanRecordsReport.model_construct(traceability=[stale], failure_reviews=[])
    assert _only({"assercoes_revisadas": True}, ok, registros_humanos=hr2) == [
        "assercoes_revisadas"
    ]


def test_ca_p2_032_sem_cobertura_tudo_falta(ctx: RunContext) -> None:
    rg = evaluate(ctx.project.config.risk, {})  # type: ignore[arg-type]
    r1 = next(r for r in rg.requirements if r.requirement_id == "RF-001")
    assert r1.missing == ["testes_oficiais", "testes_passaram"]
