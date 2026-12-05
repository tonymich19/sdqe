"""DV-17 (rodada 3): propriedade atômica nunca vira cobertura integral sem validação.

O SDQE registra os cenários necessários, associa testes a eles (pelo nome do teste, o que só
indica implementação), diferencia cenário proposto de implementado e teste implementado de
propriedade validada. Como não há prova semântica determinística nesta versão, a obrigação
atômica fica "propriedade_nao_validada" e o critério fica parcial, mesmo com tudo passando.
Dados fictícios.
"""

from __future__ import annotations

from sdqe.agents.coverage_impact import ATOMIC_SCENARIOS, coverage
from sdqe.contracts import (
    AnalysisReport,
    CriterionDecision,
    ExecutionReport,
    Obligation,
    TestOutcome,
    TestResult,
)
from sdqe.spec.parser import parse_text

SPEC = (
    "# Spec\n\n## RF-001 — Transferência\n\n### Descrição\nFictícia.\n\n"
    "### Critérios de aceite\n"
    "- CA-001: A transferência deve debitar a origem e creditar o destino na mesma operação.\n"
    "- CA-002: O extrato deve listar a transferência.\n"
)


def _analysis() -> tuple[object, AnalysisReport]:
    doc = parse_text(SPEC, "spec.md").document
    obs = [
        Obligation(
            id="OB-CA-001-aaaaaaaa",
            criterion_id="CA-001",
            requirement_id="RF-001",
            excerpt="debitar a origem e creditar o destino na mesma operação",
            decision="liberado",
            testability="total",
            reasons=["propriedade_atomica"],
        ),
        Obligation(
            id="OB-CA-002-bbbbbbbb",
            criterion_id="CA-002",
            requirement_id="RF-001",
            excerpt="O extrato deve listar a transferência",
            decision="liberado",
            testability="total",
        ),
    ]
    crits = [
        CriterionDecision(
            criterion_id=c, requirement_id="RF-001", decision="liberado", testability="total"
        )
        for c in ("CA-001", "CA-002")
    ]
    rep = AnalysisReport(
        spec_path="spec.md",
        spec_sha256=doc.sha256,
        requirements_found=["RF-001"],
        criteria_found=["CA-001", "CA-002"],
        alerts=[],
        blocked_requirements=[],
        blocked_criteria=[],
        semantic_review="executada",
        schema_version="1.2",
        obligations=obs,
        criterion_decisions=crits,
    )
    return doc, rep


def _run(*names: tuple[str, str]) -> ExecutionReport:
    return ExecutionReport(
        adapter="python-pytest",
        command=["pytest"],
        exit_code=0,
        results=[
            TestResult(test_id=n, name=n, outcome=TestOutcome.PASSED, criterion_ids=[c])
            for n, c in names
        ],
        global_success=True,
    )


def _crit(cov, cid):  # type: ignore[no-untyped-def]
    return next(c for r in cov.requirements for c in r.criteria if c.criterion_id == cid)


def _ob(cov, cid):  # type: ignore[no-untyped-def]
    return next(o for o in cov.obligations if o.criterion_id == cid)


def test_teste_que_passa_nao_prova_a_propriedade_atomica() -> None:
    doc, a = _analysis()
    cov = coverage(
        doc, a, None, _run(("test_ca_001_transfere", "CA-001"), ("test_ca_002", "CA-002"))
    )  # type: ignore[arg-type]
    ob = _ob(cov, "CA-001")
    assert ob.status == "propriedade_nao_validada"
    assert ob.property == "atomica"
    assert [s.name for s in ob.scenarios] == list(ATOMIC_SCENARIOS)
    assert {s.state for s in ob.scenarios} == {"proposto"}
    assert _crit(cov, "CA-001").extent == "parcial"
    assert "CA-001" in cov.partial_criteria
    assert cov.automatable_with_test == 1  # só o CA-002
    assert _crit(cov, "CA-002").extent == "integral"


def test_cenarios_implementados_continuam_sem_validacao_da_propriedade() -> None:
    doc, a = _analysis()
    names = [
        ("test_ca_001_dois_efeitos", "CA-001"),
        ("test_ca_001_falha_segundo_efeito", "CA-001"),
        ("test_ca_001_falha_primeiro_efeito", "CA-001"),
        ("test_ca_001_falha_parcial", "CA-001"),
        ("test_ca_001_rollback", "CA-001"),
        ("test_ca_001_nenhuma_alteracao", "CA-001"),
    ]
    cov = coverage(doc, a, None, _run(*names))  # type: ignore[arg-type]
    ob = _ob(cov, "CA-001")
    assert {s.state for s in ob.scenarios} == {"implementado"}
    assert all(s.tests for s in ob.scenarios)
    assert ob.status == "propriedade_nao_validada"
    assert _crit(cov, "CA-001").extent == "parcial"
    assert "propriedade atômica" in (_crit(cov, "CA-001").note or "")


def test_obrigacao_atomica_sem_teste_continua_nao_testada() -> None:
    doc, a = _analysis()
    cov = coverage(doc, a, None, _run(("test_ca_002", "CA-002")))  # type: ignore[arg-type]
    assert _ob(cov, "CA-001").status == "nao_testada"
