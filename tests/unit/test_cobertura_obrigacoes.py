"""REQ-13 / REQ-14: cobertura por obrigação, extensão × maturidade (AC-110..114, AC-120).

IA SIMULADA (FakeLLM) só para montar a análise; a cobertura é determinística.
"""

from __future__ import annotations

import itertools

from sdqe.agents.coverage_impact import coverage
from sdqe.agents.spec_analyzer import analyze
from sdqe.contracts import CriterionCoverage, ExecutionReport, TestOutcome, TestResult
from sdqe.spec.parser import parse_text

SPEC = (
    "# Spec\n\n## RF-001 — Reserva\n\n### Descrição\nReserva de estoque.\n\n"
    "### Critérios de aceite\n"
    "- CA-001: Ao cancelar a reserva, o status deve ser CANCELADA, o estoque deve ser "
    "devolvido e o aviso deve ser adequado.\n"
    "- CA-002: Ao confirmar a reserva, o status deve ser CONFIRMADA.\n"
    "- CA-003: [não aplicável: sem versão móvel] A tela deve caber em telas pequenas.\n"
)
OBS = [
    {"excerpt": "o status deve ser CANCELADA", "testability": "total"},
    {"excerpt": "o estoque deve ser devolvido", "testability": "total"},
    {"excerpt": "o aviso deve ser adequado", "testability": "indeterminada"},
]


def _analysis(fake_llm):  # type: ignore[no-untyped-def]
    review = {
        "criteria": [
            {
                "criterion_id": "CA-001",
                "result_excerpt": "o status deve ser CANCELADA",
                "undefined_terms": [{"term": "adequado", "why": "a spec não diz"}],
                "contradicts": [],
                "obligations": OBS,
            },
            {
                "criterion_id": "CA-002",
                "result_excerpt": "o status deve ser CONFIRMADA",
                "undefined_terms": [],
                "contradicts": [],
            },
            {
                "criterion_id": "CA-003",
                "result_excerpt": "A tela deve caber em telas pequenas",
                "undefined_terms": [],
                "contradicts": [],
            },
        ],
        "findings": [],
    }
    parsed = parse_text(SPEC, "spec.md")
    return parsed.document, analyze(parsed, fake_llm({"analise_semantica": review}))


def _run(*cids: str) -> ExecutionReport:
    return ExecutionReport(
        adapter="python-pytest",
        command=["pytest"],
        exit_code=0,
        results=[
            TestResult(test_id=f"t_{c}", name=c, outcome=TestOutcome.PASSED, criterion_ids=[c])
            for c in cids
        ],
        global_success=True,
    )


def _crit(cov, cid: str) -> CriterionCoverage:  # type: ignore[no-untyped-def]
    return next(c for r in cov.requirements for c in r.criteria if c.criterion_id == cid)


def test_extensao_e_maturidade_separadas(fake_llm) -> None:  # type: ignore[no-untyped-def]
    assert {"extent", "maturity"} <= set(CriterionCoverage.model_fields)
    doc, a = _analysis(fake_llm)
    cov = coverage(doc, a, None, _run("CA-001", "CA-002"))
    ca002 = _crit(cov, "CA-002")
    assert (ca002.extent, ca002.maturity) == ("integral", "experimental")
    nao_medida = coverage(doc, a, None, None)
    assert _crit(nao_medida, "CA-002").extent == "nao_medida"
    assert _crit(nao_medida, "CA-002").maturity is None


def test_exemplo_tres_obrigacoes(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _analysis(fake_llm)
    cov = coverage(doc, a, None, _run("CA-001", "CA-002"))
    ca001 = _crit(cov, "CA-001")
    assert ca001.status == "coberto_parcial"
    assert ca001.extent == "parcial"
    obs = [o for o in cov.obligations if o.criterion_id == "CA-001"]
    assert sorted(o.status for o in obs) == ["bloqueada", "verificada", "verificada"]
    assert "CA-001" in cov.partial_criteria
    assert "CA-001" not in [c for c in cov.uncovered_criteria]
    assert cov.automatable_with_test == 1  # só o CA-002 está integralmente coberto


def test_bloqueadas_no_denominador(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _analysis(fake_llm)
    cov = coverage(doc, a, None, _run("CA-001", "CA-002"))
    assert cov.automatable_total == 2  # CA-001 (com obrigação bloqueada) e CA-002; CA-003 fora
    assert cov.obligation_totals == {
        "aplicaveis": 4,
        "verificadas": 3,
        "bloqueadas": 1,
        "pendentes": 0,
        "nao_testadas": 0,
    }


def test_combinacoes_nunca_dao_integral_com_obrigacao_nao_verificada(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _analysis(fake_llm)
    ca001 = [o for o in a.obligations if o.criterion_id == "CA-001"]
    for combo in itertools.product(["liberado", "bloqueado", "pendente_revisao"], repeat=3):
        obs = [o.model_copy(update={"decision": d}) for o, d in zip(ca001, combo, strict=True)]
        others = [o for o in a.obligations if o.criterion_id != "CA-001"]
        changed = a.model_copy(update={"obligations": obs + others})
        cov = coverage(doc, changed, None, _run("CA-001", "CA-002"))
        integral = _crit(cov, "CA-001").extent == "integral"
        assert integral == all(d == "liberado" for d in combo), combo


def test_obrigacao_intestavel_continua_bloqueada(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _analysis(fake_llm)
    cov = coverage(doc, a, None, _run("CA-001", "CA-002"))
    aviso = next(
        o for o in cov.obligations if o.id.startswith("OB-CA-001") and o.status == "bloqueada"
    )
    assert aviso.decision == "bloqueado"
    assert _crit(cov, "CA-001").extent != "integral"


def test_nao_aplicavel_fora_do_denominador(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _analysis(fake_llm)
    assert a.not_applicable_criteria == ["CA-003"]
    assert "CA-003" not in a.blocked_criteria
    cov = coverage(doc, a, None, _run("CA-001", "CA-002"))
    ca003 = _crit(cov, "CA-003")
    assert ca003.status == "nao_aplicavel"
    assert ca003.note is not None
    assert "sem versão móvel" in ca003.note
    assert cov.not_applicable == ["CA-003"]
    assert "CA-003" not in cov.uncovered_criteria
