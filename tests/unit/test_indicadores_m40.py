"""Enriquecimento do contrato indicators 1.1 (M4.0): RF-010 a RF-017, CA-110 a CA-143."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from indicadores_base import (
    TEST_FILES,
    Runs,
    alert,
    analysis,
    coverage,
    crit,
    execution,
    files_inputs,
    human_records,
    link,
    mutation,
    ref_inputs,
    review,
    spec_mutation,
    statuses,
    tq_report,
    tresult,
)

from sdqe.contracts.indicators import IndicatorsDocument
from sdqe.indicadores import calcular, canonical_json, verificar
from sdqe.indicadores.compat import projetar_1_0
from sdqe.indicadores.glossario import MENSAGENS

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "docs" / "schemas" / "indicators.v1.schema.json").read_text())
SCHEMA_10 = json.loads(
    (
        ROOT / "tests" / "fixtures" / "schemas-indicators-1.0" / "indicators.v1.schema.json"
    ).read_text()
)
META = {"type", "sources", "unavailable_fields", "traceability", "failure_reviews"}


@pytest.fixture
def runs(tmp_path: Path) -> Runs:
    return Runs(tmp_path)


def calc(runs: Runs, **kw: Any) -> dict[str, Any]:
    kw.setdefault("reference", ref_inputs())
    doc: dict[str, Any] = json.loads(canonical_json(calcular(runs.root, **kw)))
    jsonschema.validate(doc, SCHEMA)
    assert verificar(doc, runs.root) == []
    return doc


def ind(doc: dict[str, Any], name: str) -> dict[str, Any]:
    return doc["indicators"][name]


def item(doc: dict[str, Any], name: str, iid: str) -> dict[str, Any]:
    return next(i for i in ind(doc, name)["items"] if i["id"] == iid and "detail" in i)


def ev(doc: dict[str, Any], eid: str) -> dict[str, Any]:
    return next(e for e in doc["evidence"] if e["id"] == eid)


def source(doc: dict[str, Any], detail: dict[str, Any], role: str) -> dict[str, Any]:
    (s,) = [s for s in detail["sources"] if s["role"] == role]
    return ev(doc, s["evidence"][0])


def codes(doc: dict[str, Any], root: Path) -> list[str]:
    return [v.code for v in verificar(doc, root)]


def full_alert(**over: Any) -> dict[str, Any]:
    a = alert("Critical", "C3", 12, "R1")
    a.update(
        code="TERMO_SEM_DEFINICAO",
        message="o termo T não tem definição",
        suggestion="defina T",
        term="T",
        severity_reclassification=None,
        prd_reference=None,
    )
    a.update(over)
    return a


# ------------------------------------------------------------------ RF-010


def test_ca_110_versao_1_1(runs: Runs) -> None:
    runs.cycle()
    doc = calc(runs)
    assert (doc["schema_version"], doc["kind"], doc["indicators_version"]) == (
        "1.1",
        "indicators",
        "indicators.v1",
    )


def test_ca_111_documento_1_0_valido() -> None:
    path = (
        ROOT / "design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json"
    )
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema_version"] == "1.0"
    jsonschema.validate(data, SCHEMA)
    IndicatorsDocument.model_validate(data)


def test_ca_112_schema_1_0_rejeita_1_1(runs: Runs) -> None:
    runs.cycle()
    doc = calc(runs)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, SCHEMA_10)
    compat = (ROOT / "docs" / "compatibilidade.md").read_text(encoding="utf-8")
    assert "Indicadores 1.1" in compat
    assert "Leitores do schema 1.0 rejeitam documentos 1.1" in compat
    assert "retrocompatíve" not in compat.casefold()


def test_projecao_1_0_valida_no_schema_1_0(runs: Runs) -> None:
    runs.cycle([crit("A"), crit("B", "sem_teste")])
    runs.run("mutar", {"mutation": mutation(statuses(killed=2, survived=1))})
    doc = calc(runs)
    jsonschema.validate(projetar_1_0(doc), SCHEMA_10)


# ------------------------------------------------------------------ RF-011


def _all_details(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [i["detail"] for n in doc["indicators"].values() for i in n["items"] if i.get("detail")]


def test_ca_115_fonte_explicita_por_campo(runs: Runs) -> None:
    ref = files_inputs()
    arts = {"analysis": analysis(["C1", "C3"], alerts=[full_alert()], blocked=["C3"])}
    runs.cycle([crit("C1", origin="oficial")],
               records=human_records(links=[link("C1::t0", "C1")]),
               extra=arts, test_files=TEST_FILES, inputs=ref)  # fmt: skip
    runs.run("mutar", {"mutation": mutation(statuses(killed=1, survived=1))}, inputs=ref)
    doc = calc(runs, reference=ref)
    details = _all_details(doc)
    assert {d["type"] for d in details} >= {"alerta", "criterio", "criterio_conformidade",
                                              "teste", "mutante_codigo"}  # fmt: skip
    ids = {e["id"] for e in doc["evidence"]}
    for d in details:
        assert isinstance(d["unavailable_fields"], list)
        fields = [f for s in d["sources"] for f in s["fields"]]
        assert len(fields) == len(set(fields))
        assert set(d) - META == set(fields)
        assert len({s["role"] for s in d["sources"]}) == len(d["sources"])
        for s in d["sources"]:
            assert s["evidence"][0] in ids


def test_ca_116_campo_ausente_x_medido(runs: Runs) -> None:
    with_zero = {**tresult("B::t0"), "duration_s": 0}
    runs.cycle([crit("A"), crit("B")], results=[tresult("A::t0"), with_zero])
    doc = calc(runs)
    a = item(doc, "test_pass_rate", "A::t0")["detail"]
    b = item(doc, "test_pass_rate", "B::t0")["detail"]
    assert "duration_s" not in a
    assert "duration_s" in a["unavailable_fields"]
    assert b["duration_s"] == 0
    assert "duration_s" not in b["unavailable_fields"]


def test_ca_147_contagens_novas_so_com_medicao(runs: Runs) -> None:
    runs.run("ciclo", {"coverage": coverage([crit("A")])}, steps={"execution": "pulado"})
    sq = ind(calc(runs), "specification_quality")
    assert sq["counts"] == {}
    assert "breakdown" not in ind(calc(runs), "code_mutation_score")


def test_ca_117_ordem_das_evidencias_nao_importa(runs: Runs) -> None:
    runs.cycle([crit("A", outcomes=["falhou"])],
               records=human_records([review("A", "A::t0", "teste")]))  # fmt: skip
    doc = calc(runs)
    sc = ind(doc, "specification_compliance")
    it = next(i for i in sc["items"] if i["id"] == "A")
    it["evidence"].reverse()
    assert codes(doc, runs.root) == []
    assert it["detail"]["text"] == "texto A"
    assert source(doc, it["detail"], "criterio")["pointer"] == "/requirements/0/criteria/0"


# ------------------------------------------------------------------ RF-012


def test_ca_118_contagens_por_severidade(runs: Runs) -> None:
    als = [alert("Critical", f"C{i}") for i in range(2)]
    als += [alert("Warning", f"W{i}") for i in range(3)] + [alert("Info", "I0")]
    runs.run("analisar", {"analysis": analysis(["C0", "C1"], alerts=als)})
    c = ind(calc(runs), "specification_quality")["counts"]
    assert (c["critical"], c["warning"], c["info"], c["alerts"]) == (2, 3, 1, 6)
    assert c["critical_problems"] == 0


def test_ca_119_detalhe_do_alerta(runs: Runs) -> None:
    runs.run("analisar", {"analysis": analysis(["C3"], alerts=[full_alert()])})
    doc = calc(runs)
    d = item(doc, "specification_quality", "AL-Critical-C3")["detail"]
    assert d["type"] == "alerta"
    assert (d["code"], d["source"], d["message"]) == (
        "TERMO_SEM_DEFINICAO",
        "semantica",
        "o termo T não tem definição",
    )
    assert (d["line"], d["requirement_id"], d["criterion_id"]) == (12, "R1", "C3")
    assert (d["suggestion"], d["term"], d["reclassification"]) == ("defina T", "T", None)
    assert source(doc, d, "alerta")["pointer"] == "/alerts/0"


def test_ca_120_reclassificacao_separada(runs: Runs, tmp_path: Path) -> None:
    recl = {
        "decision_id": "D1",
        "original": "Critical",
        "to": "Warning",
        "by": "Tony",
        "on": "2026-12-04",
        "justification": "j",
        "origin": "terminal_interativo",
        "confirmed_by": "L-7",
    }
    runs.run(
        "analisar",
        {"analysis": analysis(["C3"], alerts=[full_alert(severity_reclassification=recl)])},
    )
    doc = calc(runs)
    it = item(doc, "specification_quality", "AL-Critical-C3")
    assert it["state"] == "Critical"
    r = it["detail"]["reclassification"]
    assert (r["original"], r["to"], r["by"], r["confirmed_by"]) == (
        "Critical",
        "Warning",
        "Tony",
        "L-7",
    )
    assert "justification" not in r
    sq = ind(doc, "specification_quality")
    assert sq["counts"]["critical"] == 1
    plain = Runs(tmp_path / "sem")
    plain.run("analisar", {"analysis": analysis(["C3"], alerts=[full_alert()])})
    base = ind(calc(plain), "specification_quality")
    assert (sq["classification"], sq["reasons"]) == (base["classification"], base["reasons"])


def test_ca_121_problema_do_motor(runs: Runs) -> None:
    """O id do item (AC-001) é o do achado, que não está no objeto de semantic_problems. Até o M6
    o --verificar acusava id_inexistente e o documento não era gravado (achado num projeto real,
    PricePulse S7). Agora a verificação aceita o id quando o achado recalculado do mesmo
    analysis.json tem esse id e esse ponteiro (docs/pendencias/id-do-problema-do-motor.md)."""
    an = analysis(["C2"])
    an["semantic_problems"] = [
        {"code": "referencia_fabricada", "criterion_id": "C2", "message": "trecho não está na spec"}
    ]
    runs.run("analisar", {"analysis": an})
    doc = json.loads(canonical_json(calcular(runs.root, reference=ref_inputs())))
    jsonschema.validate(doc, SCHEMA)
    assert codes(doc, runs.root) == []
    it = next(i for i in ind(doc, "specification_quality")["items"] if i["id"] == "AC-001")
    d = it["detail"]
    assert (d["type"], d["code"], d["message"]) == (
        "problema",
        "referencia_fabricada",
        "trecho não está na spec",
    )
    assert source(doc, d, "problema")["pointer"] == "/semantic_problems/0"
    assert ind(doc, "specification_quality")["counts"]["critical_problems"] == 1
    # um id que não é o do achado desse ponteiro continua sendo violação
    it["id"] = "AC-999"
    assert codes(doc, runs.root) == ["id_inexistente"]


# ------------------------------------------------------------------ RF-013


def test_ca_122_bloqueados_viram_itens(runs: Runs, tmp_path: Path) -> None:
    cs = [f"X-{i}" for i in range(1, 11)]
    runs.run("analisar", {"analysis": analysis(cs, blocked=["X-3", "X-7"])})
    doc = calc(runs)
    sq = ind(doc, "specification_quality")
    blocked = [i for i in sq["items"] if i["state"] == "bloqueado"]
    assert [(i["id"], i["kind"]) for i in blocked] == [("X-3", "criterio"), ("X-7", "criterio")]
    assert [ev(doc, i["evidence"][0])["pointer"] for i in blocked] == [
        "/blocked_criteria/0",
        "/blocked_criteria/1",
    ]
    assert sq["counts"]["blocked"] == 2
    proj = ind(projetar_1_0(doc), "specification_quality")
    assert proj["items"] == []
    assert (sq["classification"], sq["reasons"], sq["metric"]) == (
        proj["classification"],
        proj["reasons"],
        proj["metric"],
    )


def test_ca_123_detalhe_do_criterio(runs: Runs) -> None:
    c = crit("C1", outcomes=["passou", "falhou"])
    runs.cycle([c])
    doc = calc(runs)
    d = item(doc, "requirement_coverage", "C1")["detail"]
    assert (d["type"], d["requirement_id"], d["requirement_title"]) == ("criterio", "RF-001", "t")
    assert d["text"] == "texto C1"
    assert [(t["test_id"], t["outcome"]) for t in d["tests"]] == [
        ("C1::t0", "passou"),
        ("C1::t1", "falhou"),
    ]
    assert set(d["tests"][0]) <= {"test_id", "name", "file", "outcome"}
    assert source(doc, d, "requisito")["pointer"] == "/requirements/0"
    assert source(doc, d, "criterio")["pointer"] == "/requirements/0/criteria/0"


def test_ca_124_resultado_manual(runs: Runs) -> None:
    manual = {
        "criterion_id": "M",
        "path": "manual/M.md",
        "status": "falhou",
        "observed": "o",
        "evidence": "e",
        "executed_by": "P",
        "executed_at": "D",
    }
    runs.cycle([crit("M", "avaliacao_humana", kind="manual", manual=manual)])
    d = item(calc(runs), "specification_compliance", "M")["detail"]
    mr = d["manual_result"]
    assert (mr["status"], mr["executed_by"], mr["executed_at"]) == ("falhou", "P", "D")
    assert "evidence" not in mr


def test_ca_125_registros_humanos_usados(runs: Runs) -> None:
    ref = files_inputs()
    runs.cycle([crit("C1", origin="oficial"), crit("C2", outcomes=["falhou"])],
               records=human_records([review("C2", "C2::t0", "codigo")], [link("C1::t0", "C1")]),
               test_files=TEST_FILES, inputs=ref)  # fmt: skip
    doc = calc(runs, reference=ref)
    c1 = item(doc, "specification_compliance", "C1")
    assert c1["state"] == "conforme"
    (tr,) = c1["detail"]["traceability"]
    assert (tr["test"], tr["valid"], tr["used_for_state"]) == ("C1::t0", True, True)
    assert ev(doc, tr["evidence"][0])["pointer"] == "/traceability/0"
    c2 = item(doc, "specification_compliance", "C2")
    (fr,) = c2["detail"]["failure_reviews"]
    assert (fr["confirmed_origin"], fr["used_for_state"]) == ("codigo", True)


def test_ca_126_registro_invalido_so_historico(runs: Runs) -> None:
    ref = files_inputs()
    runs.cycle([crit("C1", origin="oficial"), crit("C2", outcomes=["falhou"])],
               records=human_records([review("C2", "C2::t0", "codigo", valid=False)],
                                     [link("C1::t0", "C1", test_sha="outro")]),
               test_files=TEST_FILES, inputs=ref)  # fmt: skip
    doc = calc(runs, reference=ref)
    c2 = item(doc, "specification_compliance", "C2")
    assert (c2["state"], c2["confirmed_origin"]) == ("falha_em_investigacao", None)
    (fr,) = c2["detail"]["failure_reviews"]
    assert (fr["valid"], fr["used_for_state"]) == (False, False)
    c1 = item(doc, "specification_compliance", "C1")
    assert (c1["state"], c1["reasons"]) == (
        "indicio_conformidade",
        ["rastreabilidade_incompativel"],
    )
    (tr,) = c1["detail"]["traceability"]
    assert tr["used_for_state"] is False


def test_ca_127_sem_registros_humanos(runs: Runs, tmp_path: Path) -> None:
    runs.run("ciclo", {"analysis": analysis(["A"]), "execution": execution([tresult("A::t0")]),
                       "coverage": coverage([crit("A")])})  # fmt: skip
    doc = calc(runs)
    d = item(doc, "specification_compliance", "A")["detail"]
    assert "traceability" not in d
    assert "failure_reviews" not in d
    assert {"traceability", "failure_reviews"} <= set(d["unavailable_fields"])
    assert "registros_humanos_ausentes" in ind(doc, "specification_compliance")["limitations"]
    other = Runs(tmp_path / "com")
    other.cycle([crit("A")])
    d2 = item(calc(other), "specification_compliance", "A")["detail"]
    assert (d2["traceability"], d2["failure_reviews"]) == ([], [])


# ------------------------------------------------------------------ RF-014


def test_ca_128_detalhe_do_teste(runs: Runs) -> None:
    r = {**tresult("A::t0", "falhou"), "message": "M", "duration_s": 0.12}
    runs.cycle([crit("A", outcomes=["falhou"])], results=[r])
    d = item(calc(runs), "test_pass_rate", "A::t0")["detail"]
    assert (d["type"], d["outcome"], d["message"], d["duration_s"]) == (
        "teste",
        "falhou",
        "M",
        0.12,
    )
    assert d["criterion_ids"] == ["A"]


def test_ca_129_qualidade_complementar(runs: Runs, tmp_path: Path) -> None:
    ref = files_inputs()
    runs.cycle([crit(f"C{i}") for i in range(2)], test_files=TEST_FILES, inputs=ref)
    qual = runs.run("qualificar", {"test_quality": tq_report([("C0::t0", ["instavel"], "f1"),
                                                             ("C1::t0", [], "f1")])}, inputs=ref)  # fmt: skip
    doc = calc(runs, reference=ref)
    d = item(doc, "test_pass_rate", "C0::t0")["detail"]
    assert d["quality"]["level"] == "passou"
    assert d["quality"]["defects"] == [{"code": "instavel", "detail": "x"}]
    assert source(doc, d, "qualidade")["artifact"] == f"{qual}/test_quality"
    other = Runs(tmp_path / "inc")
    other.cycle([crit("C0")])
    other.run("qualificar", {"test_quality": tq_report([("C0::t0", ["instavel"], "f1")])},
              inputs=ref_inputs(tests_sha256="outro"))  # fmt: skip
    d2 = item(calc(other), "test_pass_rate", "C0::t0")["detail"]
    assert "quality" not in d2
    assert "quality" in d2["unavailable_fields"]


# ------------------------------------------------------------------ RF-015


def test_ca_130_detalhe_mutante_codigo(runs: Runs) -> None:
    m = mutation(["Survived"])
    m["mutants"][0].update(file="app/estoque.py", line=5, column=23, original=">", replacement=">=")
    runs.run("mutar", {"mutation": m})
    d = item(calc(runs), "code_mutation_score", "M0")["detail"]
    assert (d["type"], d["operator"], d["file"], d["line"], d["column"]) == (
        "mutante_codigo",
        "comparador",
        "app/estoque.py",
        5,
        23,
    )
    assert (d["original"], d["replacement"]) == (">", ">=")


def test_ca_131_breakdown_codigo(runs: Runs) -> None:
    m = mutation(["Killed", "Killed", "Survived", "Killed"])
    m["mutants"][3]["family"] = "logico"
    runs.run("mutar", {"mutation": m})
    cm = ind(calc(runs), "code_mutation_score")
    by = cm["breakdown"]["by_operator"]
    assert (by["comparador"]["killed"], by["comparador"]["survived"]) == (2, 1)
    assert by["logico"]["killed"] == 1
    assert sum(v["total"] for v in by.values()) == cm["counts"]["total"]


def test_ca_132_detalhe_mutante_spec(runs: Runs) -> None:
    sm = spec_mutation(["Invalid", "Killed"])
    sm["mutants"][0]["mutant"].update(operator="limite", original_text="A", mutated_text="B")
    sm["mutants"][0]["invalid_reason"] = "nao_compila"
    runs.run("mutar-spec", {"spec_mutation": sm})
    doc = calc(runs)
    d = item(doc, "specification_mutation_score", "SM-CA-001-0000")["detail"]
    assert (
        d["type"],
        d["operator"],
        d["original_text"],
        d["mutated_text"],
        d["invalid_reason"],
    ) == (
        "mutante_spec",
        "limite",
        "A",
        "B",
        "nao_compila",
    )
    by = ind(doc, "specification_mutation_score")["breakdown"]["by_operator"]
    assert by["limite"]["invalid"] == 1
    assert by["relacional"]["killed"] == 1


# ------------------------------------------------------------------ RF-016


def test_ca_133_glossario(runs: Runs) -> None:
    runs.cycle([crit("A")])
    doc = calc(runs)
    assert (
        doc["glossary"]["reasons"]["evidencia_experimental"] == MENSAGENS["evidencia_experimental"]
    )
    assert set(doc["glossary"]["reasons"]) <= set(MENSAGENS)
    assert doc["glossary"]["undefined"] == []


def test_ca_133_code_fora_da_tabela(runs: Runs, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(MENSAGENS, "evidencia_experimental")
    runs.cycle([crit("A")])
    doc = calc(runs)
    assert "evidencia_experimental" not in doc["glossary"]["reasons"]
    assert doc["glossary"]["undefined"] == ["evidencia_experimental"]


def test_ca_134_trechos(runs: Runs) -> None:
    long = crit("B")
    long["text"] = "x" * 600
    runs.cycle([crit("A"), long])
    doc = calc(runs)
    a = item(doc, "requirement_coverage", "A")
    assert ev(doc, a["evidence"][0])["excerpt"] == "texto A"
    b = item(doc, "requirement_coverage", "B")
    assert ev(doc, b["evidence"][0])["excerpt"] == "x" * 500 + "…"
    rc = ind(doc, "requirement_coverage")
    assert ev(doc, rc["metric"]["evidence"][0])["excerpt"] is None


def _impact(spec_sha: str = "spec-v1") -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "kind": "impact",
        "generated_at": "2026-12-04T10:00:00Z",
        "previous": {"spec_path": "s", "spec_sha256": "old", "test_files": None},
        "current": {"spec_path": "s", "spec_sha256": spec_sha},
        "requirements": [],
        "criteria": [
            {
                "criterion_id": "C2",
                "requirement_id": "RF-001",
                "change": "alterado",
                "before": "A",
                "after": "B",
                "tests_to_review": ["T"],
                "coverage_gap": False,
            }
        ],
        "tests_to_review": ["T"],
        "unchanged": False,
    }


def test_ca_135_impacto(runs: Runs, tmp_path: Path) -> None:
    runs.cycle(extra={"impact": _impact()})
    ci = calc(runs)["change_impact"]
    assert (ci["availability"], ci["freshness"]) == ("disponivel", "atual")
    (c,) = ci["detail"]["criteria"]
    assert (c["criterion_id"], c["before"], c["after"], c["tests_to_review"]) == (
        "C2",
        "A",
        "B",
        ["T"],
    )
    assert "test_files" not in ci["detail"]["previous"]
    other = Runs(tmp_path / "sem")
    other.cycle()
    ci2 = calc(other)["change_impact"]
    assert (ci2["availability"], ci2["run_id"], ci2["freshness"]) == ("ausente", None, None)
    assert "detail" not in ci2


def test_ca_136_impacto_desatualizado_e_invalido(runs: Runs, tmp_path: Path) -> None:
    runs.cycle(extra={"impact": _impact()}, inputs=ref_inputs(spec_sha256="outra"))
    assert calc(runs)["change_impact"]["freshness"] == "desatualizado"
    bad = Runs(tmp_path / "bad")
    rid = bad.cycle(extra={"impact": _impact()})
    path = bad.root / ".sdqe" / "runs" / rid / "impact.json"
    path.write_text(path.read_text().replace('"T"', '"U"'))
    ci = calc(bad)["change_impact"]
    assert ci["availability"] == "invalido"
    assert "detail" not in ci


RISK = {
    "levels": ["alto"],
    "requirements": [
        {
            "requirement_id": "RF-001",
            "level": "alto",
            "required": ["teste"],
            "met": [],
            "missing": ["teste"],
            "manual_validation": "necessaria",
        }
    ],
    "note": "n",
}


def test_ca_137_contexto_do_gate(runs: Runs) -> None:
    cov = coverage([crit("C4")])
    cov["exception_criteria"] = ["C4"]
    rid = runs.run("ciclo", {"analysis": analysis(["C4"]), "execution": execution([tresult("C4::t0")]),
                             "coverage": cov, "registros_humanos": human_records()})  # fmt: skip
    mpath = runs.root / ".sdqe" / "runs" / rid / "manifest.json"
    man = json.loads(mpath.read_text())
    man["risk_gate"] = RISK
    mpath.write_text(json.dumps(man))
    doc = calc(runs)
    qg = ind(doc, "quality_gate")
    gc = qg["gate_context"]
    assert (gc["type"], gc["risk_gate"], gc["exceptions"]) == ("contexto_gate", RISK, ["C4"])
    assert ind(projetar_1_0(doc), "quality_gate")["gate"] == qg["gate"]


def test_ca_138_status_do_gate_por_execucao(runs: Runs, tmp_path: Path) -> None:
    rep = {"code": 1, "status": "reprovado", "profile": "padrao",
           "reasons": [{"code": "sem_teste", "artifact": "coverage.json", "items": ["A"]}]}  # fmt: skip
    a = runs.cycle(gate=rep)
    m = runs.run("mutar", {"mutation": mutation(statuses(killed=1))}, gate=None)
    status = {r["run_id"]: r["quality_gate_status"] for r in calc(runs)["runs"]}
    assert (status[a], status[m]) == ("reprovado", None)
    other = Runs(tmp_path / "ok")
    b = other.cycle()
    assert {r["run_id"]: r["quality_gate_status"] for r in calc(other)["runs"]}[b] == "aprovado"


# ------------------------------------------------------------------ RF-017


def _rich(runs: Runs) -> dict[str, Any]:
    ref = files_inputs()
    arts = {"analysis": analysis(["C1", "C2"], alerts=[full_alert()])}
    runs.cycle([crit("C1", origin="oficial"), crit("C2", outcomes=["falhou"])],
               records=human_records([review("C2", "C2::t0", "codigo", valid=False)],
                                     [link("C1::t0", "C1")]),
               extra=arts, test_files=TEST_FILES, inputs=ref)  # fmt: skip
    runs.run("mutar", {"mutation": mutation(statuses(killed=2, survived=1))}, inputs=ref)
    return calc(runs, reference=ref)


def test_ca_139_detalhe_divergente(runs: Runs) -> None:
    doc = _rich(runs)
    d = item(doc, "specification_quality", "AL-Critical-C3")["detail"]
    d["message"] = "outra"
    vs = verificar(doc, runs.root)
    assert [v.code for v in vs] == ["detalhe_divergente"]
    assert vs[0].evidence == d["sources"][0]["evidence"][0]


@pytest.mark.parametrize("mode", ["campo_sem_fonte", "evidencia_inexistente", "duas_fontes"])
def test_ca_140_detalhe_sem_fonte(runs: Runs, mode: str) -> None:
    doc = _rich(runs)
    d = item(doc, "requirement_coverage", "C1")["detail"]
    if mode == "campo_sem_fonte":
        d["inventado"] = 1
    elif mode == "evidencia_inexistente":
        d["sources"][0]["evidence"] = ["ev-000000000000"]
    else:
        d["sources"][1]["fields"].append(d["sources"][0]["fields"][0])
    assert "detalhe_sem_fonte" in codes(doc, runs.root)


def test_ca_141_trecho_divergente(runs: Runs) -> None:
    doc = _rich(runs)
    e = next(e for e in doc["evidence"] if e["excerpt"])
    e["excerpt"] = "outro"
    assert codes(doc, runs.root) == ["trecho_divergente"]


@pytest.mark.parametrize("where", ["critical", "breakdown"])
def test_ca_142_contagem_divergente(runs: Runs, where: str) -> None:
    doc = _rich(runs)
    if where == "critical":
        ind(doc, "specification_quality")["counts"]["critical"] += 1
    else:
        ind(doc, "code_mutation_score")["breakdown"]["by_operator"]["comparador"]["killed"] += 1
    assert codes(doc, runs.root) == ["contagem_divergente"]


@pytest.mark.parametrize("field", ["used_for_state", "valid"])
def test_ca_143_registro_humano_adulterado(runs: Runs, field: str) -> None:
    doc = _rich(runs)
    (fr,) = item(doc, "specification_compliance", "C2")["detail"]["failure_reviews"]
    fr[field] = not fr[field]
    assert set(codes(doc, runs.root)) == {"detalhe_divergente"}


def test_detalhe_de_mutante_adulterado(runs: Runs) -> None:
    doc = _rich(runs)
    d = item(doc, "code_mutation_score", "M0")["detail"]
    d["line"] = 999
    assert codes(doc, runs.root) == ["detalhe_divergente"]


def test_campo_indisponivel_que_existe_na_origem(runs: Runs) -> None:
    doc = _rich(runs)
    d = item(doc, "test_pass_rate", "C1::t0")["detail"]
    d["unavailable_fields"].append("name")
    del d["name"]
    d["sources"][0]["fields"].remove("name")
    assert "detalhe_divergente" in codes(doc, runs.root)


def test_documento_1_0_nao_exige_regras_novas(runs: Runs) -> None:
    doc = _rich(runs)
    assert verificar(projetar_1_0(copy.deepcopy(doc)), runs.root) == []


def test_ca_148_valores_medidos_vazios(runs: Runs) -> None:
    r = {**tresult("A::t0"), "message": None, "file": "", "criterion_ids": []}
    runs.cycle([crit("A")], results=[r])
    doc = calc(runs)
    d = item(doc, "test_pass_rate", "A::t0")["detail"]
    assert (d["message"], d["file"], d["criterion_ids"]) == (None, "", [])
    assert not {"message", "file", "criterion_ids"} & set(d["unavailable_fields"])
    for det in _all_details(doc):
        assert len({s["role"] for s in det["sources"]}) == len(det["sources"])


def test_ca_149_contexto_do_gate_sem_cobertura(runs: Runs) -> None:
    runs.run(
        "ciclo", {"analysis": analysis(["A"])}, steps={"analysis": "ok", "execution": "pulado"}
    )
    gc = ind(calc(runs), "quality_gate")["gate_context"]
    assert "exceptions" not in gc
    assert "exceptions" in gc["unavailable_fields"]


def test_ca_150_trechos_de_execucao_e_mutacao(runs: Runs) -> None:
    r = {**tresult("A::t0", "falhou"), "message": "M"}
    runs.cycle([crit("A", outcomes=["falhou"])], results=[r])
    m = mutation(["Survived"])
    m["mutants"][0]["original"] = ">"
    runs.run("mutar", {"mutation": m})
    sm = spec_mutation(["Killed"])
    sm["mutants"][0]["mutant"]["original_text"] = "A"
    runs.run("mutar-spec", {"spec_mutation": sm})
    doc = calc(runs)
    pairs = [
        ("test_pass_rate", "A::t0", "M"),
        ("code_mutation_score", "M0", ">"),
        ("specification_mutation_score", "SM-CA-001-0000", "A"),
    ]
    for name, iid, text in pairs:
        it = item(doc, name, iid)
        assert ev(doc, it["evidence"][0])["excerpt"] == text
