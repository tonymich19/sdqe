"""D-19 (rodada 3): o avaliador aceita decomposição semanticamente equivalente.

A quantidade de obrigações não precisa ser idêntica. Precisa: preservar toda obrigação
material, resultados, condições compartilhadas, dependências, exceções, negações e
quantificadores; não inventar resultado; não partir propriedade atômica; e cada parte ter a
decisão e a testabilidade esperadas. Texto parecido sozinho não basta. Casos sintéticos,
domínios diferentes, sem relação com IDs do Golden.
"""

from __future__ import annotations

from typing import Any

from sdqe import golden_v2
from sdqe.contracts import AnalysisReport, CriterionDecision, Obligation, ObligationDependency


def _case(doc: str, expected: list[dict[str, Any]]) -> golden_v2.Case:
    return golden_v2.Case.model_validate(
        {
            "id": "G2-980",
            "version": 1,
            "category": "comparador",
            "input": {"document_type": "functional_spec", "document": doc},
            "expected": {
                "obligations": expected,
                "findings": [],
                "testability": "total",
                "decision": "liberado",
                "coverage": {"extent": "integral_possivel"},
            },
            "justification": "fixture",
            "origin": "fixture_de_teste",
            "approval": {"state": "nao_aprovado", "source": "teste"},
            "split": "desenvolvimento",
        }
    )


def _report(*obs: tuple[str, str, str, list[str]]) -> AnalysisReport:
    items = [
        Obligation(
            id=f"OB-CA-001-{i:08d}",
            criterion_id="CA-001",
            requirement_id="RF-001",
            excerpt=e,
            decision=dec,  # type: ignore[arg-type]
            testability=t,  # type: ignore[arg-type]
            depends_on=[ObligationDependency(criterion_id=x, kind="obrigatoria") for x in deps],
        )
        for i, (e, dec, t, deps) in enumerate(obs)
    ]
    crit = CriterionDecision(
        criterion_id="CA-001", requirement_id="RF-001", decision="liberado", testability="total"
    )
    return AnalysisReport(
        spec_path="spec.md",
        spec_sha256="0" * 64,
        requirements_found=["RF-001"],
        criteria_found=["CA-001"],
        alerts=[],
        blocked_requirements=[],
        blocked_criteria=[],
        obligations=items,
        criterion_decisions=[crit],
        semantic_review="executada",
        schema_version="1.2",
    )


def _doc(text: str) -> str:
    return f"## RF-001 — X\n\n### Critérios de aceitação\n- CA-001: {text}\n"


def _ok(case: golden_v2.Case, rep: AnalysisReport) -> bool:
    return golden_v2.outcome_of(golden_v2.compare(case, rep)) == "passou"


L, T = "liberado", "total"
API = "A API deve responder 422 e não criar o cliente"
ONE = [{"excerpt": API, "decision": L, "testability": T}]


def test_divisao_equivalente_passa_sem_quantidade_identica() -> None:
    rep = _report(("A API deve responder 422", L, T, []), ("não criar o cliente", L, T, []))
    checks = golden_v2.compare(_case(_doc(API + "."), ONE), rep)
    assert golden_v2.outcome_of(checks) == "passou"
    (qty,) = [c for c in checks if c.field == "obrigacoes:quantidade"]
    assert not qty.required  # informativo


def test_ordem_diferente_das_partes_passa() -> None:
    rep = _report(("não criar o cliente", L, T, []), ("A API deve responder 422", L, T, []))
    assert _ok(_case(_doc(API + "."), ONE), rep)


def test_sujeito_e_modal_compartilhados_passam() -> None:
    text = "O estoque deve baixar o item e registrar a saída"
    rep = _report(("baixar o item", L, T, []), ("registrar a saída", L, T, []))
    assert _ok(_case(_doc(text + "."), [{"excerpt": text, "decision": L, "testability": T}]), rep)


def test_juncao_de_duas_esperadas_com_mesma_decisao_passa() -> None:
    exp = [
        {"excerpt": "A API deve responder 422", "decision": L, "testability": T},
        {"excerpt": "não criar o cliente", "decision": L, "testability": T},
    ]
    assert _ok(_case(_doc(API + "."), exp), _report((API, L, T, [])))


def test_negacao_perdida_reprova() -> None:
    rep = _report(("A API deve responder 422", L, T, []))
    assert not _ok(_case(_doc(API + "."), ONE), rep)


def test_excecao_perdida_reprova() -> None:
    text = "O caixa deve abrir às 8h, exceto aos domingos"
    rep = _report(("O caixa deve abrir às 8h", L, T, []))
    assert not _ok(
        _case(_doc(text + "."), [{"excerpt": text, "decision": L, "testability": T}]), rep
    )


def test_quantificador_perdido_reprova() -> None:
    text = "Todos os boletos devem ser registrados e enviados"
    rep = _report(("devem ser registrados", L, T, []), ("enviados", L, T, []))
    assert not _ok(
        _case(_doc(text + "."), [{"excerpt": text, "decision": L, "testability": T}]), rep
    )


def test_resultado_perdido_no_inicio_reprova() -> None:
    text = "O pedido deve ser gravado e o e-mail enviado"
    rep = _report(("o e-mail enviado", L, T, []))
    assert not _ok(
        _case(_doc(text + "."), [{"excerpt": text, "decision": L, "testability": T}]), rep
    )


def test_resultado_inventado_reprova() -> None:
    doc = _doc("O pedido deve gerar nota fiscal. O pedido deve enviar SMS.")
    exp = [{"excerpt": "O pedido deve gerar nota fiscal", "decision": L, "testability": T}]
    rep = _report(
        ("O pedido deve gerar nota fiscal", L, T, []), ("O pedido deve enviar SMS", L, T, [])
    )
    checks = golden_v2.compare(_case(doc, exp), rep)
    assert golden_v2.outcome_of(checks) == "falhou"
    assert any(c.field.startswith("obrigacao_inventada:") for c in checks if not c.ok)


def test_obtida_maior_que_a_esperada_com_resultado_extra_reprova() -> None:
    text = "O pedido deve gerar nota fiscal e enviar SMS"
    exp = [{"excerpt": "O pedido deve gerar nota fiscal", "decision": L, "testability": T}]
    assert not _ok(_case(_doc(text + "."), exp), _report((text, L, T, [])))


def test_condicao_na_obtida_nao_e_resultado_inventado() -> None:
    text = "Após o pagamento, o recibo deve ser emitido"
    exp = [{"excerpt": "o recibo deve ser emitido", "decision": L, "testability": T}]
    assert _ok(_case(_doc(text + "."), exp), _report((text, L, T, [])))


def test_propriedade_atomica_partida_reprova() -> None:
    text = "O lote deve baixar o estoque e gerar a fatura na mesma operação"
    rep = _report(("baixar o estoque", L, T, []), ("gerar a fatura na mesma operação", L, T, []))
    assert not _ok(
        _case(_doc(text + "."), [{"excerpt": text, "decision": L, "testability": T}]), rep
    )


def test_parte_com_decisao_diferente_reprova() -> None:
    rep = _report(
        ("A API deve responder 422", L, T, []), ("não criar o cliente", "bloqueado", T, [])
    )
    assert not _ok(_case(_doc(API + "."), ONE), rep)


def test_dependencia_preservada_na_uniao_das_partes() -> None:
    exp = [{**ONE[0], "depends_on": [{"id": "CA-009", "kind": "obrigatoria"}]}]
    ok = _report(("A API deve responder 422", L, T, ["CA-009"]), ("não criar o cliente", L, T, []))
    assert _ok(_case(_doc(API + "."), exp), ok)
    lost = _report(("A API deve responder 422", L, T, []), ("não criar o cliente", L, T, []))
    assert not _ok(_case(_doc(API + "."), exp), lost)


def test_texto_igual_com_testabilidade_diferente_reprova() -> None:
    # Texto idêntico não é prova de equivalência: os campos semânticos contam.
    assert not _ok(_case(_doc(API + "."), ONE), _report((API, L, "parcial", [])))


def test_instancias_do_mesmo_passo_passam() -> None:
    text = "Then a reserva deve ser <resultado>"
    doc = _doc(text)
    exp = [{"excerpt": text, "decision": L, "testability": T}]
    assert _ok(_case(doc, exp), _report((text, L, T, []), (text, L, T, [])))


def test_qualificador_igual_a_uma_esperada_nao_se_liga_a_esperada_maior() -> None:
    text = "O app deve exibir rapidamente o aviso e gravar o log"
    exp = [
        {"excerpt": "exibir rapidamente o aviso", "decision": L, "testability": "parcial"},
        {"excerpt": "gravar o log", "decision": L, "testability": T},
        {"excerpt": "rapidamente", "decision": "bloqueado", "testability": "indeterminada"},
    ]
    rep = _report(
        ("o aviso", L, "parcial", []),
        ("gravar o log", L, T, []),
        ("rapidamente", "bloqueado", "indeterminada", []),
    )
    checks = golden_v2.compare(_case(_doc(text + "."), exp), rep)
    bad = [c.field for c in checks if c.status == "divergente"]
    assert bad == ["coverage.extent"]  # só o agregado da fixture; obrigações equivalentes
