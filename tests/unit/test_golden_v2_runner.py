"""REQ-18 / AC-161: execução do Golden v2 (comparação objetiva, divisão reservada, placar).

IA SIMULADA (FakeLLM): prova as regras de comparação do runner, não a qualidade do modelo.
Os casos aqui são fictícios e não são os do arquivo golden/semantica-v2.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from sdqe import golden_v2
from sdqe.cli import main
from sdqe.spec.parser import parse_text

DOC = (
    "## RF-001 — Pedidos\n\n### Critérios de aceitação\n"
    '- CA-001: Ao pagar, o status do pedido deve ser "Pago".\n'
    "- CA-002: Ao pagar, a tela deve ser agradável.\n"
)


def _case(cid: str, split: str = "desenvolvimento", **expected: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "obligations": [
            {
                "excerpt": 'o status do pedido deve ser "Pago"',
                "decision": "liberado",
                "testability": "total",
            },
            {
                "excerpt": "a tela deve ser agradável",
                "decision": "bloqueado",
                # juízo de valor sem critério: impossível pela taxonomia da RC-03 (05/12)
                "testability": "impossivel",
            },
        ],
        "findings": [
            {"category": "termo_sem_definicao", "severity": "Critical", "about": "agradável"}
        ],
        "testability": "parcial",
        "decision": "liberado_parcialmente",
        "coverage": {"extent": "parcial_no_maximo", "note": "fictício"},
    }
    base.update(expected)
    return {
        "id": cid,
        "version": 1,
        "category": "criterio_parcialmente_testavel",
        "input": {"document_type": "functional_spec", "document": DOC},
        "expected": base,
        "justification": "Caso fictício do teste do runner.",
        "origin": "proposta_ia",
        "approval": {
            "state": "nao_aprovado",
            "by": None,
            "on": None,
            "approved_version": None,
            "source": "teste",
        },
        "depends_on_decision": [],
        "split": split,
    }


def _file(tmp_path: Path, *cases: dict[str, Any]) -> Path:
    data = {
        "schema_version": "2.0",
        "dataset_version": "teste",
        "status": "proposta_nao_aprovada",
        "note": "fictício",
        "categories": sorted({c["category"] for c in cases}),
        "cases": list(cases),
    }
    p = tmp_path / "golden.json"
    p.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    return p


def _answer(prompt: str) -> dict[str, Any]:
    spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
    out = []
    for r in spec:
        for c in r["criterios"]:
            chk: dict[str, Any] = {
                "criterion_id": c["id"],
                "result_excerpt": c["texto"],
                "undefined_terms": [],
                "contradicts": [],
            }
            if c["id"] == "CA-002":
                chk["result_excerpt"] = "a tela deve ser agradável"
                chk["undefined_terms"] = [{"term": "agradável", "why": "subjetivo"}]
            out.append(chk)
    return {"criteria": out, "findings": []}


def test_secao_criterios_de_aceitacao_reconhecida() -> None:
    parsed = parse_text(DOC, "spec.md")
    assert [c.id for _, c in parsed.document.all_criteria()] == ["CA-001", "CA-002"]
    assert not [i for i in parsed.issues if i.code == "SECAO_DESCONHECIDA"]


def test_caso_que_bate_passa_campo_a_campo(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": _answer, "revisao_semantica": _answer})
    rep = golden_v2.run(golden_v2.load(_file(tmp_path, _case("G2-901"))), llm)
    (res,) = rep.cases
    assert res.outcome == "passou", [c for c in res.checks if not c.ok]
    fields = {c.field for c in res.checks}
    assert {"decision", "testability", "coverage.extent", "finding:termo_sem_definicao"} <= fields
    assert any(f.startswith("obligation:") for f in fields)


def test_divergencia_aparece_no_campo(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": _answer, "revisao_semantica": _answer})
    case = _case("G2-902", decision="liberado", testability="total")
    (res,) = golden_v2.run(golden_v2.load(_file(tmp_path, case)), llm).cases
    assert res.outcome == "falhou"
    bad = {c.field: c for c in res.checks if not c.ok}
    assert bad["decision"].expected == "liberado"
    assert bad["decision"].actual == "liberado_parcialmente"


def test_critical_inesperado_reprova(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": _answer, "revisao_semantica": _answer})
    case = _case("G2-903", findings=[])
    (res,) = golden_v2.run(golden_v2.load(_file(tmp_path, case)), llm).cases
    assert res.outcome == "falhou"
    assert any(c.field == "critical_inesperado" and not c.ok for c in res.checks)


def test_separacao_reservada(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": _answer, "revisao_semantica": _answer})
    gf = golden_v2.load(_file(tmp_path, _case("G2-904"), _case("G2-905", split="avaliacao")))
    rep = golden_v2.run(gf, llm)
    assert [c.id for c in rep.cases] == ["G2-904"]
    assert rep.held_out_used is False
    rep2 = golden_v2.run(gf, llm, include_held_out=True)
    assert [c.id for c in rep2.cases] == ["G2-904", "G2-905"]
    assert rep2.held_out_used is True


def test_sem_ia_nao_executado(tmp_path: Path) -> None:
    (res,) = golden_v2.run(golden_v2.load(_file(tmp_path, _case("G2-906"))), None).cases
    assert res.outcome == "nao_executado"


def test_placar_so_com_aprovacao_humana_presa_a_versao(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": _answer, "revisao_semantica": _answer})
    ok = _case("G2-907")
    ok["approval"] = {
        "state": "aprovado",
        "by": "Pessoa Fictícia",
        "on": "2026-12-05",
        "approved_version": 1,
        "source": "teste",
        "record": "HUM-999",
    }
    old = _case("G2-908")
    old["version"] = 2
    old["approval"] = {**ok["approval"], "approved_version": 1}
    rep = golden_v2.run(golden_v2.load(_file(tmp_path, ok, old, _case("G2-909"))), llm)
    assert {c.id: c.approval for c in rep.cases} == {
        "G2-907": "aprovado",
        "G2-908": "pendente_revisao_humana",
        "G2-909": "pendente_revisao_humana",
    }
    assert (rep.scored_total, rep.scored_passed) == (1, 1)
    assert rep.pending_total == 2
    text = golden_v2.summarize(rep)
    assert "não contam no placar" in text


def test_cli_detecta_o_formato_v2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = _file(tmp_path, _case("G2-910"))
    out = tmp_path / "rel.json"
    code = main(["golden", "--arquivo", str(path), "--saida", str(out)])
    assert code == 0  # nada no placar e nada falhou: só não executado
    assert "Golden v2" in capsys.readouterr().out
    assert json.loads(out.read_text("utf-8"))["cases"][0]["outcome"] == "nao_executado"


def test_cli_aceita_executavel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}
    original = golden_v2.run

    def fake_run(gf, llm, include_held_out=False):  # type: ignore[no-untyped-def]
        seen["exe"] = llm.executable
        return original(gf, None)

    monkeypatch.setattr(golden_v2, "run", fake_run)
    path = _file(tmp_path, _case("G2-911"))
    assert main(["golden", "--arquivo", str(path), "--com-ia", "--executavel", "/x/claude"]) == 0
    assert seen["exe"] == "/x/claude"


def _typed(cid: str, doc_type: str, document: str, **expected: Any) -> dict[str, Any]:
    case = _case(cid, **expected)
    case["input"] = {"document_type": doc_type, "document": document}
    return case


def test_checklist_avaliado_sem_ia_e_sem_teste_funcional(tmp_path: Path) -> None:
    doc = "# Checklist fictício\n\n- [ ] Revisar o registro\n- [ ] Conferir de forma adequada\n"
    case = _typed(
        "G2-907",
        "process_checklist",
        doc,
        obligations=[],
        findings=[],
        testability="nao_aplicavel",
        decision="nao_aplicavel",
        coverage={"extent": "nao_aplicavel", "note": "fictício"},
    )
    (res,) = golden_v2.run(golden_v2.load(_file(tmp_path, case)), None).cases
    assert res.outcome == "passou", res.checks
    fields = {c.field: c for c in res.checks}
    assert fields["classificacao"].actual == "process_checklist"
    assert fields["sem_teste_funcional"].actual == "0"


GHERKIN = (
    "Feature: Reservas fictícias\n\n  Background:\n    Given um usuário autenticado\n\n"
    "  Scenario Outline: limite\n    When ele reserva para <n> pessoas\n"
    "    Then a reserva deve ser <resultado>\n\n    Examples:\n      | n | resultado |\n"
    "      | 1 | aceita    |\n      | 9 | recusada  |\n"
)
MANUAL = (
    "# CT-09 Caso fictício\n\n| Passo | Ação | Resultado esperado |\n| --- | --- | --- |\n"
    '| 1 | Abrir o pedido | Botão Pagar habilitado |\n| 2 | Clicar em Pagar | Status "Pago" |\n'
)


def test_gherkin_vira_criterio_com_contexto_preservado() -> None:
    from sdqe.intake.normalizacao import parse_by_type

    doc = parse_by_type(GHERKIN, "gherkin", "f.feature").document
    (req,) = doc.requirements
    (crit,) = req.criteria
    assert crit.text == "Then a reserva deve ser <resultado>"
    assert crit.line == 8
    for parte in ("Background:", "Given um usuário autenticado", "Scenario Outline:", "Examples:"):
        assert parte in req.description
    assert "| 9 | recusada  |" in req.description


def test_caso_manual_vira_criterios_por_resultado_esperado() -> None:
    from sdqe.intake.normalizacao import parse_by_type

    doc = parse_by_type(MANUAL, "manual_test_case", "ct.md").document
    (req,) = doc.requirements
    assert [c.text for c in req.criteria] == ["Botão Pagar habilitado", 'Status "Pago"']
    assert [c.line for c in req.criteria] == [5, 6]
    assert "Clicar em Pagar" in req.description


@pytest.mark.parametrize(
    ("doc_type", "document"), [("gherkin", GHERKIN), ("manual_test_case", MANUAL)]
)
def test_gherkin_e_manual_passam_pela_revisao_semantica(  # type: ignore[no-untyped-def]
    tmp_path: Path, fake_llm, doc_type: str, document: str
) -> None:
    def answer(prompt: str) -> dict[str, Any]:
        spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
        crits = [c for r in spec for c in r["criterios"]]
        return {
            "criteria": [
                {
                    "criterion_id": c["id"],
                    "result_excerpt": c["texto"],
                    "undefined_terms": [],
                    "contradicts": [],
                }
                for c in crits
            ],
            "findings": [],
        }

    llm = fake_llm({"analise_semantica": answer, "revisao_semantica": answer})
    case = _typed("G2-908", doc_type, document, obligations=[], findings=[])
    (res,) = golden_v2.run(golden_v2.load(_file(tmp_path, case)), llm).cases
    assert res.outcome != "nao_executado", res.detail
    fields = {c.field: c for c in res.checks}
    assert fields["decision"].actual == "liberado"


SIMULADA = {
    "criteria": [
        {
            "criterion_id": "CA-001",
            "result_excerpt": 'o status do pedido deve ser "Pago"',
            "undefined_terms": [],
            "contradicts": [],
        },
        {
            "criterion_id": "CA-009",
            "result_excerpt": "deve enviar SMS",
            "undefined_terms": [],
            "contradicts": [],
            "obligations": [{"excerpt": "deve enviar SMS", "testability": "total"}],
        },
    ],
    "findings": [],
}


def _simulado(cid: str, answer: object) -> dict[str, Any]:
    doc = '## RF-001 — Pedidos\n\n### Critérios de aceitação\n- CA-001: Ao pagar, o status do pedido deve ser "Pago".\n'
    case = _case(
        cid,
        obligations=[
            {
                "excerpt": 'o status do pedido deve ser "Pago"',
                "decision": "liberado",
                "testability": "total",
            }
        ],
        findings=[],
        testability="total",
        decision="liberado",
        coverage={"extent": "integral_possivel", "note": "fictício"},
    )
    case["input"] = {
        "document_type": "functional_spec",
        "document": doc,
        "simulated_ai_answer": answer,
        "expected_discarded": ["CA-009", "deve enviar SMS"],
    }
    return case


def test_resposta_simulada_no_contrato_prova_o_descarte_sem_ia(tmp_path: Path) -> None:
    (res,) = golden_v2.run(
        golden_v2.load(_file(tmp_path, _simulado("G2-909", SIMULADA))), None
    ).cases
    assert res.outcome == "passou", res.checks
    fields = {c.field: c for c in res.checks}
    assert fields["descartado:CA-009"].ok
    assert fields["descartado:deve enviar SMS"].ok


def test_resposta_simulada_fora_do_contrato_e_fixture_invalida(tmp_path: Path) -> None:
    # DEC-13: antes "nao_executado"; fixture fora do contrato agora tem estado próprio.
    invalida = {"obligations": [{"criterion_id": "CA-009", "excerpt": "deve enviar SMS"}]}
    (res,) = golden_v2.run(
        golden_v2.load(_file(tmp_path, _simulado("G2-910", invalida))), None
    ).cases
    assert res.outcome == "fixture_invalida"
    assert "fora do contrato" in res.detail
