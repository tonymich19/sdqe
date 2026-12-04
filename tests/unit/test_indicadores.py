"""Camada de indicadores (M1): RF-000 a RF-007 da spec do M1 (CA-001 a CA-098)."""

from __future__ import annotations

import ast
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
    failure,
    files_inputs,
    human_records,
    impact,
    link,
    mutation,
    prd_analysis,
    ref_inputs,
    review,
    spec_mutation,
    statuses,
    tq_report,
    tresult,
)

from sdqe.indicadores import calcular, canonical_json

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "docs" / "schemas" / "indicators.v1.schema.json").read_text())


@pytest.fixture
def runs(tmp_path: Path) -> Runs:
    return Runs(tmp_path)


def calc(runs: Runs, **kw: Any) -> dict[str, Any]:
    kw.setdefault("reference", ref_inputs())
    doc: dict[str, Any] = json.loads(canonical_json(calcular(runs.root, **kw)))
    jsonschema.validate(doc, SCHEMA)
    return doc


def ind(doc: dict[str, Any], name: str) -> dict[str, Any]:
    return doc["indicators"][name]


def ev(doc: dict[str, Any], eid: str) -> dict[str, Any]:
    return next(e for e in doc["evidence"] if e["id"] == eid)


def codes(i: dict[str, Any]) -> list[str]:
    return [r["code"] for r in i["reasons"]]


# ------------------------------------------------------------------ RF-000


def test_ca_055_arredondamento_uma_casa(runs: Runs) -> None:
    runs.cycle([crit("CA-001"), crit("CA-002"), crit("CA-003", "sem_teste")])
    assert ind(calc(runs), "requirement_coverage")["metric"]["value"] == 66.7


def test_ca_086_meia_unidade_para_cima(runs: Runs) -> None:
    cs = [crit("CA-001")] + [crit(f"CA-{i:03d}", "sem_teste") for i in range(2, 17)]
    runs.cycle(cs)
    assert ind(calc(runs), "requirement_coverage")["metric"]["value"] == 6.3


def test_ca_056_melhor_origem(runs: Runs) -> None:
    runs.cycle([crit("CA-001", origin="oficial")])
    item = ind(calc(runs), "requirement_coverage")["items"][0]
    assert item["origin"] == "oficial"
    assert item["evidence_level"] == "revisada"


# ------------------------------------------------------------------ RF-001


def test_ca_001_validation_readiness_e_critico(runs: Runs) -> None:
    ids = [f"X-{i}" for i in range(1, 11)]
    a = analysis(ids, alerts=[alert("Critical", "X-3", 12)], blocked=["X-3"])
    runs.run("analisar", {"analysis": a})
    sq = ind(calc(runs), "specification_quality")
    assert sq["metric"]["value"] == 90.0
    assert sq["metric"]["label"] == "Validation Readiness"
    assert sq["classification"] == "critico"


def test_ca_002_warning_e_atencao(runs: Runs) -> None:
    runs.run(
        "analisar",
        {"analysis": analysis(["X-1"], alerts=[alert("Warning", "X-1"), alert("Warning", None)])},
    )
    sq = ind(calc(runs), "specification_quality")
    assert sq["classification"] == "atencao"
    (w,) = [r for r in sq["reasons"] if r["code"] == "warning"]
    assert w["items"] == ["AL-Warning-None", "AL-Warning-X-1"]


def test_ca_003_somente_estrutural(runs: Runs) -> None:
    runs.run("analisar", {"analysis": analysis(["X-1"], semantic="nao_executada")})
    sq = ind(calc(runs), "specification_quality")
    assert sq["classification"] == "atencao"
    assert "somente_estrutural" in codes(sq)


def test_ca_004_sem_analysis(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=1))})
    sq = ind(calc(runs), "specification_quality")
    assert sq["metric"]["value"] is None
    assert sq["classification"] is None
    assert sq["availability"] == "ausente"
    assert sq["availability_reason"]["code"] == "sem_execucao"
    assert sq["freshness"] is None


def test_ca_005_evidencia_do_alerta(runs: Runs) -> None:
    a = analysis(["X-1", "X-2"], alerts=[alert("Critical", "X-1", 7), alert("Critical", "X-2")])
    runs.run("analisar", {"analysis": a})
    doc = calc(runs)
    sq = ind(doc, "specification_quality")
    by_item = {it["id"]: it for it in sq["items"]}
    e1 = ev(doc, by_item["AL-Critical-X-1"]["evidence"][0])
    assert e1["pointer"] == "/alerts/0"
    assert e1["line"] == 7
    e2 = ev(doc, by_item["AL-Critical-X-2"]["evidence"][0])
    assert e2["pointer"] == "/alerts/1"
    assert "line" not in e2 or e2["line"] is None
    assert e2.get("excerpt") is None


def test_ca_006_rotulos(runs: Runs) -> None:
    runs.run("analisar", {"analysis": analysis(["X-1"])})
    sq = ind(calc(runs), "specification_quality")
    assert sq["label"] == "Specification Quality"
    assert sq["metric"]["label"] == "Validation Readiness"


def test_ca_007_critical_global(runs: Runs) -> None:
    runs.run("analisar", {"analysis": analysis(["X-1"], alerts=[alert("Critical")])})
    sq = ind(calc(runs), "specification_quality")
    assert sq["classification"] == "critico"
    r = next(r for r in sq["reasons"] if r["code"] == "critical_global")
    assert r["items"] == []


def test_ca_061_prd_regra_pendente(runs: Runs) -> None:
    runs.run(
        "ciclo", {"analysis": analysis(["X-1"]), "prd_analysis": prd_analysis(pending=["RN-1"])}
    )
    sq = ind(calc(runs), "specification_quality")
    assert sq["classification"] == "atencao"
    assert "prd_regra_pendente" in codes(sq)


def test_ca_097_spec_prematura(runs: Runs) -> None:
    runs.run(
        "ciclo", {"analysis": analysis(["X-1"]), "prd_analysis": prd_analysis(premature=["RF-001"])}
    )
    sq = ind(calc(runs), "specification_quality")
    assert sq["classification"] == "critico"
    r = next(r for r in sq["reasons"] if r["code"] == "spec_prematura")
    assert r["items"] == ["RF-001"]


def test_ca_062_zero_criterios(runs: Runs) -> None:
    runs.run("analisar", {"analysis": analysis([])})
    sq = ind(calc(runs), "specification_quality")
    assert (sq["metric"]["value"], sq["classification"], sq["availability"]) == (
        None,
        None,
        "disponivel",
    )
    assert sq["availability_reason"]["code"] == "sem_criterios"


# ------------------------------------------------------------------ RF-002


def test_ca_008_cobertura_e_sem_teste(runs: Runs) -> None:
    runs.cycle([crit(f"X-{i}") for i in range(1, 6)] + [crit("X-5b", "sem_teste")])
    rc = ind(calc(runs), "requirement_coverage")
    assert rc["metric"]["value"] == 83.3
    assert rc["classification"] == "critico"
    assert next(i for i in rc["items"] if i["id"] == "X-5b")["state"] == "sem_teste"


def test_ca_009_cobertura_nao_medida(runs: Runs) -> None:
    runs.run(
        "ciclo",
        {"coverage": coverage([crit("CA-001")], measured=False), "execution": execution([])},
    )
    rc = ind(calc(runs), "requirement_coverage")
    assert rc["metric"]["value"] is None
    assert rc["classification"] is None
    assert rc["availability"] == "ausente"
    assert rc["availability_reason"]["code"] == "cobertura_nao_medida"


def test_ca_010_bloqueados_e_manuais_fora(runs: Runs) -> None:
    cs = [crit("A"), crit("B", "bloqueado_critical"), crit("C", "bloqueado_critical")]
    cs += [crit(f"M{i}", "avaliacao_humana", kind="manual") for i in range(3)]
    runs.cycle(cs)
    rc = ind(calc(runs), "requirement_coverage")
    assert rc["metric"]["denominator"] == 1
    assert rc["counts"]["blocked"] == 2
    assert rc["counts"]["manual"] == 3


@pytest.mark.parametrize("origin", ["experimental", "qualificada"])
def test_ca_011_evidencia_experimental(runs: Runs, origin: str) -> None:
    runs.cycle([crit("CA-001", origin=origin)])
    rc = ind(calc(runs), "requirement_coverage")
    assert rc["items"][0]["evidence_level"] == "experimental"
    assert rc["classification"] != "adequado"


def test_ca_012_reviewed_coverage(runs: Runs) -> None:
    runs.cycle(
        [crit("A", origin="oficial"), crit("B", origin="aprovado_humano")] + [crit(x) for x in "CD"]
    )
    rc = ind(calc(runs), "requirement_coverage")
    reviewed = next(m for m in rc["secondary_metrics"] if m["name"] == "reviewed_coverage")
    assert reviewed["value"] == 50.0


def test_ca_013_manuais_nao_mudam_cobertura(runs: Runs, tmp_path: Path) -> None:
    base = [crit("A"), crit("B"), crit("C"), crit("D", "sem_teste")]
    runs.cycle(
        [
            *base,
            crit("M1", "avaliacao_humana", kind="manual"),
            crit("M2", "avaliacao_humana", kind="manual"),
        ]
    )
    other = Runs(tmp_path / "outro")
    other.cycle(base)
    a = ind(calc(runs), "requirement_coverage")["metric"]["value"]
    b = ind(calc(other), "requirement_coverage")["metric"]["value"]
    assert a == b == 75.0


def test_ca_057_coberto_parcial(runs: Runs) -> None:
    runs.cycle([crit("A", origin="oficial"), crit("B", "coberto_parcial", origin="oficial")])
    assert ind(calc(runs), "requirement_coverage")["classification"] == "atencao"


def test_adequado_com_evidencia_revisada(runs: Runs) -> None:
    runs.cycle([crit("A", origin="oficial"), crit("B", origin="aprovado_humano")])
    assert ind(calc(runs), "requirement_coverage")["classification"] == "adequado"


def test_ca_063_zero_elegiveis(runs: Runs) -> None:
    runs.cycle([crit("B", "bloqueado_critical")])
    rc = ind(calc(runs), "requirement_coverage")
    assert rc["metric"]["value"] is None
    reviewed = next(m for m in rc["secondary_metrics"] if m["name"] == "reviewed_coverage")
    assert reviewed["value"] is None
    assert (rc["classification"], rc["availability"]) == (None, "disponivel")
    assert rc["availability_reason"]["code"] == "sem_criterios_elegiveis"


def test_ca_014_measured_inferido(runs: Runs) -> None:
    cs = [crit("A")]
    runs.run(
        "ciclo",
        {"coverage": coverage(cs, measured=None), "execution": execution(cs[0]["tests"])},
        version="0.1.1",
    )
    rc = ind(calc(runs), "requirement_coverage")
    assert rc["metric"]["inferred"] is True
    assert rc["metric"]["value"] == 100.0


@pytest.mark.parametrize("execution_text", [None, "{nao json", json.dumps({"kind": "execution"})])
def test_ca_014_measured_desconhecido(runs: Runs, execution_text: str | None) -> None:
    arts: dict[str, Any] = {"coverage": coverage([crit("A")], measured=None)}
    if execution_text is not None:
        arts["execution"] = execution_text
    runs.run("ciclo", arts, version="0.1.1")
    rc = ind(calc(runs), "requirement_coverage")
    assert (rc["availability"], rc["metric"]["value"]) == ("invalido", None)
    assert rc["availability_reason"]["code"] == "measured_desconhecido"


# ------------------------------------------------------------------ RF-003


def _sc(doc: dict[str, Any]) -> dict[str, Any]:
    return ind(doc, "specification_compliance")


def _state(doc: dict[str, Any], cid: str) -> dict[str, Any]:
    return next(i for i in _sc(doc)["items"] if i["id"] == cid)


def test_ca_015_falha_em_investigacao(runs: Runs) -> None:
    ref = files_inputs()
    runs.cycle([crit("A", outcomes=["falhou"]), crit("B", origin="oficial")],
               records=human_records(links=[link("B::t0", "B")]),
               test_files=TEST_FILES, inputs=ref)  # fmt: skip
    doc = calc(runs, reference=ref)
    assert _state(doc, "A")["state"] == "falha_em_investigacao"
    assert _state(doc, "B")["state"] == "conforme"
    assert _sc(doc)["classification"] == "atencao"


def test_ca_016_nao_conforme_confirmado(runs: Runs) -> None:
    runs.cycle([crit("A", outcomes=["falhou"])],
               records=human_records([review("A", "A::t0", "codigo")]))  # fmt: skip
    doc = calc(runs)
    item = _state(doc, "A")
    assert item["state"] == "nao_conforme_confirmado"
    assert item["confirmed_origin"] == "codigo"
    assert "confirmed_origin" not in item["inferred_fields"]
    assert _sc(doc)["classification"] == "critico"


@pytest.mark.parametrize(
    ("origin", "reason"), [("teste", "teste_com_defeito"), ("spec", "spec_em_revisao")]
)
def test_ca_017_origem_teste_ou_spec(runs: Runs, origin: str, reason: str) -> None:
    runs.cycle(
        [crit("A", outcomes=["falhou"])], records=human_records([review("A", "A::t0", origin)])
    )
    item = _state(calc(runs), "A")
    assert item["state"] == "nao_verificado"
    assert reason in item["reasons"]


def test_ca_018_revisao_invalida_ignorada(runs: Runs) -> None:
    runs.cycle([crit("A", outcomes=["falhou"])],
               records=human_records([review("A", "A::t0", "codigo", valid=False)]))  # fmt: skip
    item = _state(calc(runs), "A")
    assert item["state"] == "falha_em_investigacao"
    assert item["confirmed_origin"] is None


def test_ca_019_sem_teste_nunca_confirmado(runs: Runs) -> None:
    runs.cycle([crit("A", "sem_teste")])
    item = _state(calc(runs), "A")
    assert item["state"] == "nao_verificado"
    assert item["reasons"] == ["sem_teste"]


def test_ca_020_conformidade_comprovada_zero(runs: Runs) -> None:
    runs.cycle([crit(f"X{i}") for i in range(5)] + [crit("X5", "sem_teste")])
    doc = calc(runs)
    sc = _sc(doc)
    assert sc["metric"]["value"] == 0.0
    states = [i["state"] for i in sc["items"]]
    assert states.count("indicio_conformidade") == 5
    assert states.count("nao_verificado") == 1
    assert sc["classification"] == "atencao"
    r = next(r for r in sc["reasons"] if r["code"] == "conformidade_nao_comprovada")
    assert len(r["items"]) == 6


def test_ca_021_id_no_nome_nao_prova(runs: Runs) -> None:
    runs.cycle([crit("A")])
    assert _state(calc(runs), "A")["state"] == "indicio_conformidade"


@pytest.mark.parametrize("missing", ["evidence", "executed_by"])
def test_ca_022_roteiro_sem_evidencia(runs: Runs, missing: str) -> None:
    manual = {
        "criterion_id": "M",
        "path": "m.md",
        "status": "passou",
        "evidence": "foto",
        "executed_by": "Ana",
    }
    manual[missing] = ""
    runs.cycle([crit("M", "avaliacao_humana", kind="manual", manual=manual)])
    item = _state(calc(runs), "M")
    assert item["state"] == "nao_verificado"
    assert item["reasons"] == ["roteiro_sem_evidencia"]


def test_roteiro_com_evidencia_e_conforme(runs: Runs) -> None:
    manual = {
        "criterion_id": "M",
        "path": "m.md",
        "status": "passou",
        "evidence": "foto",
        "executed_by": "Ana",
    }
    runs.cycle([crit("M", "avaliacao_humana", kind="manual", manual=manual)])
    assert _state(calc(runs), "M")["state"] == "conforme"


def test_ca_023_origem_provavel(runs: Runs) -> None:
    runs.cycle([crit("X-2", outcomes=["falhou"])], extra={"coverage": coverage(
        [crit("X-2", outcomes=["falhou"])], failures=[failure("X-2", "X-2::t0", "codigo")])})  # fmt: skip
    item = _state(calc(runs), "X-2")
    assert item["probable_origin"] == "codigo"
    assert "probable_origin" in item["inferred_fields"]


def test_ca_069_falha_sem_triagem(runs: Runs) -> None:
    runs.cycle([crit("A", outcomes=["falhou"])])
    item = _state(calc(runs), "A")
    assert item["state"] == "falha_em_investigacao"
    assert item["probable_origin"] is None


def test_ca_070_sem_revisao_de_assercoes(runs: Runs) -> None:
    runs.cycle([crit("A", origin="oficial")])
    item = _state(calc(runs), "A")
    assert item["state"] == "indicio_conformidade"
    assert "assercoes_nao_revisadas" in item["reasons"]


def test_ca_071_revisao_de_assercoes(runs: Runs) -> None:
    ref = files_inputs()
    runs.cycle(
        [crit("A", origin="oficial")],
        records=human_records(links=[link("A::t0", "A")]),
        test_files=TEST_FILES,
        inputs=ref,
    )
    item = _state(calc(runs, reference=ref), "A")
    assert item["state"] == "conforme"
    assert item["limitations"] == []


@pytest.mark.parametrize(("origin", "cov"), [("inferida", "completa"), ("pessoa", "parcial")])
def test_ca_085_rastreabilidade_insuficiente(runs: Runs, origin: str, cov: str) -> None:
    runs.cycle(
        [crit("A", origin="oficial")],
        records=human_records(links=[link("A::t0", "A", origin, cov)]),
    )
    item = _state(calc(runs), "A")
    assert item["state"] == "indicio_conformidade"
    assert "assercoes_nao_revisadas" in item["reasons"]


def test_conforme_parcial(runs: Runs) -> None:
    runs.cycle([crit("A", "coberto_parcial", origin="oficial")])
    assert _state(calc(runs), "A")["state"] == "conforme_parcial"


def test_compliance_zero_criterios(runs: Runs) -> None:
    runs.cycle([])
    sc = _sc(calc(runs))
    assert (sc["metric"]["value"], sc["classification"], sc["availability"]) == (
        None,
        None,
        "disponivel",
    )
    assert sc["availability_reason"]["code"] == "sem_criterios"


# ------------------------------------------------------------------ RF-004


def _tpr(doc: dict[str, Any]) -> dict[str, Any]:
    return ind(doc, "test_pass_rate")


def test_ca_024_tudo_passou(runs: Runs) -> None:
    runs.cycle([crit(f"C{i}") for i in range(5)])
    t = _tpr(calc(runs))
    assert (t["metric"]["value"], t["classification"]) == (100.0, "adequado")
    assert "complemento_incompativel" not in codes(t)


def test_ca_025_nao_executou(runs: Runs) -> None:
    res = [tresult(f"C{i}::t", "passou", ["C1"]) for i in range(9)] + [
        tresult("C9::t", "nao_executou", ["C1"])
    ]
    runs.cycle([crit("C1")], results=res)
    t = _tpr(calc(runs))
    assert (t["metric"]["value"], t["classification"]) == (90.0, "critico")


@pytest.mark.parametrize(
    ("step", "avail"),
    [("falhou", "incompleto"), ("ok", "ausente"), ("pulado", "ausente"), (None, "ausente")],
)
def test_ca_026_sem_resultados(runs: Runs, step: str | None, avail: str) -> None:
    steps = {"execution": step} if step else {"coverage": "ok"}
    runs.cycle([crit("C1", outcomes=[])], results=[], steps=steps,
               status="incompleta" if step == "falhou" else "completa")  # fmt: skip
    t = _tpr(calc(runs))
    assert t["metric"]["value"] is None
    assert t["availability"] == avail
    code = "sem_execucao" if step == "pulado" else "sem_resultados"
    assert t["availability_reason"]["code"] == code


def _manual(status: str) -> dict[str, Any]:
    m = {
        "criterion_id": "M",
        "path": f"{status}.md",
        "status": status,
        "evidence": "e",
        "executed_by": "Ana",
    }
    return crit(f"M-{status}-{id(m)}", "avaliacao_humana", kind="manual", manual=m)


def test_ca_027_manual_pass_rate(runs: Runs) -> None:
    cs = [crit("A"), _manual("passou"), _manual("passou"), _manual("falhou")]
    runs.cycle(cs, extra={"manual_execution": {"schema_version": "1.0", "kind": "manual_execution",
               "results": [c["manual_result"] for c in cs[1:]]}})  # fmt: skip
    t = _tpr(calc(runs))
    manual = next(m for m in t["secondary_metrics"] if m["name"] == "manual_pass_rate")
    assert manual["value"] == 66.7
    assert t["metric"]["value"] == 100.0
    assert t["classification"] == "adequado"


def test_ca_064_sem_roteiros_executados(runs: Runs) -> None:
    runs.cycle([crit("A"), _manual("pendente"), _manual("pendente")])
    t = _tpr(calc(runs))
    manual = next(m for m in t["secondary_metrics"] if m["name"] == "manual_pass_rate")
    assert manual["value"] is None
    assert "sem_roteiros_executados" in codes(t)


def test_ca_058_ca_072_instavel_complementar(runs: Runs) -> None:
    cs = [crit(f"C{i}") for i in range(5)]
    ref = files_inputs()
    primary = runs.cycle(cs, test_files=TEST_FILES, inputs=ref)
    tq = tq_report(
        [("C0::t0", ["instavel"], "f1")] + [(f"C{i}::t0", [], "f1") for i in range(1, 5)]
    )
    qual = runs.run("qualificar", {"test_quality": tq}, inputs=ref)
    doc = calc(runs, reference=ref)
    t = _tpr(doc)
    assert t["source"]["run_id"] == primary
    assert t["classification"] == "atencao"
    (comp,) = t["source"]["complementary"]
    assert comp["run_id"] == qual
    assert comp["artifact"] == f"{qual}/test_quality"
    assert comp["purpose"] == "instabilidade"
    assert set(comp["hashes_checked"]) == {
        "app_sha256",
        "tests_sha256",
        "config_sha256",
        "file_sha256",
    }
    assert ev(doc, comp["evidence"][0])["pointer"] == "/tests/0"


def test_ca_073_complemento_incompativel(runs: Runs) -> None:
    runs.cycle([crit(f"C{i}") for i in range(5)])
    tq = tq_report([("C0::t0", ["instavel"], "f1")])
    runs.run("qualificar", {"test_quality": tq}, inputs=ref_inputs(tests_sha256="outro"))
    t = _tpr(calc(runs))
    assert t["source"]["complementary"] == []
    (r,) = [r for r in t["reasons"] if r["code"] == "complemento_incompativel"]
    assert r["items"] == []
    assert t["classification"] == "adequado"


def test_complemento_sem_file_sha_nao_confere(runs: Runs) -> None:
    runs.cycle([crit("C0")])
    runs.run("qualificar", {"test_quality": tq_report([("C0::t0", ["instavel"], None)])})
    t = _tpr(calc(runs))
    assert t["source"]["complementary"] == []
    assert "complemento_nao_verificavel" in codes(t)


def test_ca_087_qualificar_mais_recente(runs: Runs) -> None:
    ref = files_inputs()
    runs.cycle([crit("C0")], test_files=TEST_FILES, inputs=ref)
    tq_old = tq_report([("C0::t0", ["instavel"], "f1")])
    runs.run("qualificar", {"test_quality": tq_old}, inputs=ref)
    newer = runs.run("qualificar", {"test_quality": tq_report([("C0::t0", [], "f1")])}, inputs=ref)
    doc = calc(runs, reference=ref)
    t = _tpr(doc)
    assert t["source"]["complementary"][0]["run_id"] == newer
    assert t["classification"] == "adequado"


def test_ca_059_teste_sem_criterio(runs: Runs) -> None:
    res = [tresult(f"C{i}::t", "passou", [f"C{i}"]) for i in range(4)] + [
        tresult("x::t", "passou", [])
    ]
    runs.cycle([crit("C0")], results=res)
    assert _tpr(calc(runs))["classification"] == "atencao"


def test_ca_028_test_id_repetido(runs: Runs) -> None:
    res = [tresult("C0::t"), tresult("C0::t")]
    runs.cycle([crit("C0")], results=res)
    doc = calc(runs)
    t = _tpr(doc)
    assert t["availability"] == "invalido"
    assert t["availability_reason"]["code"] == "test_id_repetido"
    for name in ("requirement_coverage", "specification_compliance"):
        assert ind(doc, name)["availability"] == "disponivel"


# ------------------------------------------------------------------ RF-005


def _cms(doc: dict[str, Any]) -> dict[str, Any]:
    return ind(doc, "code_mutation_score")


def _sm(m: dict[str, Any], name: str) -> dict[str, Any]:
    return next(x for x in m["secondary_metrics"] if x["name"] == name)


def test_ca_029_score_e_proporcoes(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=6, survived=2, invalid=3))})
    m = _cms(calc(runs))
    assert m["metric"]["value"] == 75.0
    assert _sm(m, "classified_ratio")["value"] == 100.0
    assert _sm(m, "scorable_ratio")["value"] == 72.7


def test_ca_030_sem_pontuaveis(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(invalid=4))})
    m = _cms(calc(runs))
    assert (m["metric"]["value"], m["classification"], m["availability"]) == (
        None,
        None,
        "disponivel",
    )
    assert m["availability_reason"]["code"] == "sem_mutantes_pontuaveis"


def test_ca_092_sem_pontuaveis_com_sem_classificacao(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(invalid=3, unclassified=2))})
    m = _cms(calc(runs))
    assert m["metric"]["bounds"] is None
    assert (m["metric"]["value"], m["classification"], m["availability"]) == (
        None,
        None,
        "incompleto",
    )
    assert m["availability_reason"]["code"] == "sem_mutantes_pontuaveis"


def test_ca_031_fora_do_denominador(runs: Runs) -> None:
    sts = statuses(killed=3, survived=1, indeterminate=2, not_measured=2, unclassified=1)
    runs.run("mutar-spec", {"spec_mutation": spec_mutation(sts)})
    m = ind(calc(runs), "specification_mutation_score")
    assert m["metric"]["denominator"] == 4
    assert m["metric"]["value"] == 75.0


def test_ca_032_sem_score_combinado(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=1))})
    runs.run("mutar-spec", {"spec_mutation": spec_mutation(statuses(killed=1))})
    doc = calc(runs)

    def keys(node: Any) -> set[str]:
        if isinstance(node, dict):
            return set(node) | {k for v in node.values() for k in keys(v)}
        if isinstance(node, list):
            return {k for v in node for k in keys(v)}
        return set()

    outside = {k: v for k, v in doc.items() if k != "indicators"}
    others = {k: v for k, v in doc["indicators"].items() if "mutation" not in k}
    forbidden = {"killed", "survived", "score", "mutation_score", "mutants", "score_bounds"}
    assert not (keys(outside) | keys(others)) & forbidden
    names = {m["name"] for i in others.values() for m in [i["metric"], *i["secondary_metrics"]]}
    assert not any("mutation" in n or "mutant" in n for n in names)


def test_ca_033_formato_0_1_0(runs: Runs) -> None:
    rid = runs.run(
        "mutar-spec",
        {"spec_mutation": spec_mutation(statuses(killed=2, indeterminate=1), legacy=True)},
        version="0.1.0",
    )
    doc = calc(runs)
    m = ind(doc, "specification_mutation_score")
    assert m["counts"]["indeterminate"] == 1
    assert next(r for r in doc["runs"] if r["run_id"] == rid)["format"] == "0.1.0"


def test_ca_034_limites(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=4, survived=1, unclassified=2))})
    m = _cms(calc(runs))
    assert m["metric"]["value"] == 80.0
    assert m["availability"] == "incompleto"
    assert m["metric"]["bounds"] == {"low": 57.1, "high": 85.7}


def test_ca_035_alegacao_de_equivalencia(runs: Runs) -> None:
    runs.run(
        "mutar-spec",
        {"spec_mutation": spec_mutation(statuses(killed=1, survived=1), claims={1: "igual"})},
    )
    m = ind(calc(runs), "specification_mutation_score")
    item = next(i for i in m["items"] if i["state"] == "Survived")
    assert item["equivalence_claim_pending"] is True
    assert m["counts"]["survived"] == 1


def test_ca_065_originais_alterados(runs: Runs) -> None:
    runs.run(
        "mutar", {"mutation": mutation(statuses(killed=3, survived=1), originals_intact=False)}
    )
    m = _cms(calc(runs))
    assert m["classification"] == "critico"
    assert "originals_intact" in codes(m)


def test_ca_066_suite_experimental(runs: Runs) -> None:
    runs.run(
        "mutar-spec", {"spec_mutation": spec_mutation(statuses(killed=5), suite="experimental")}
    )
    assert ind(calc(runs), "specification_mutation_score")["classification"] == "atencao"


def test_mutacao_adequada(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=5))})
    assert _cms(calc(runs))["classification"] == "adequado"


def test_ca_036_contagens_sempre(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=1))})
    c = _cms(calc(runs))["counts"]
    for k in (
        "killed",
        "survived",
        "invalid",
        "equivalent",
        "indeterminate",
        "not_measured",
        "unclassified",
        "total",
    ):
        assert k in c
    assert c["survived"] == 0


def test_ca_037_score_inconsistente(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=6, survived=2), score=70.0)})
    m = _cms(calc(runs))
    assert m["availability"] == "invalido"
    assert m["availability_reason"]["code"] == "score_inconsistente"


# ------------------------------------------------------------------ RF-006 (indicador)


def test_ca_043_manifest_sem_gate(runs: Runs) -> None:
    runs.cycle(gate=None)
    qg = ind(calc(runs), "quality_gate")
    assert (qg["availability"], qg["classification"]) == ("ausente", None)
    assert qg["availability_reason"]["code"] == "gate_nao_gravado"
    assert "gate" not in qg


def test_gate_copiado(runs: Runs) -> None:
    gate = {"code": 1, "status": "reprovado", "profile": "padrao",
            "reasons": [{"code": "criterio_sem_teste", "artifact": "coverage.json", "items": ["A"]}]}  # fmt: skip
    runs.cycle(gate=gate)
    qg = ind(calc(runs), "quality_gate")
    assert qg["gate"] == gate
    assert qg["classification"] == "critico"


def test_ca_089_gate_incompleto_so_etapa(runs: Runs) -> None:
    runs.cycle(status="incompleta", steps={"execution": "falhou"})
    qg = ind(calc(runs), "quality_gate")
    assert (qg["classification"], qg["availability"]) == ("atencao", "incompleto")


# ------------------------------------------------------------------ RF-007


def test_ca_044_mutacao_desatualizada(runs: Runs) -> None:
    runs.run(
        "mutar", {"mutation": mutation(statuses(killed=1))}, inputs=ref_inputs(app_sha256="velho")
    )
    m = _cms(calc(runs))
    assert m["freshness"] == "desatualizado"
    assert "app_sha256" in m["mismatched_inputs"]


def test_ca_044_sem_mutar(runs: Runs) -> None:
    runs.cycle()
    m = _cms(calc(runs))
    assert (m["availability"], m["freshness"], m["classification"]) == ("ausente", None, None)


def test_ca_045_ciclo_antigo_compativel(runs: Runs) -> None:
    old = runs.cycle()
    runs.cycle(inputs=ref_inputs(tests_sha256="novo"))
    doc = calc(runs)
    for name in ("requirement_coverage", "specification_compliance", "test_pass_rate"):
        assert ind(doc, name)["source"]["run_id"] == old
        assert ind(doc, name)["freshness"] == "atual"


def test_ca_068_sem_projeto(runs: Runs) -> None:
    runs.cycle()
    last = runs.cycle(inputs=ref_inputs(app_sha256="v2"))
    doc = calcular(runs.root, reference=None).model_dump(mode="json")
    assert doc["reference"]["source"] == "execucao_base"
    assert doc["reference"]["run_id"] == last
    assert doc["reference"]["inputs"]["app_sha256"] == "v2"
    assert calc(runs)["reference"]["source"] == "projeto"


def test_ca_046_classificacao_mantida_quando_desatualizado(runs: Runs) -> None:
    runs.cycle([crit("A", "sem_teste")], inputs=ref_inputs(spec_sha256="velha"))
    rc = ind(calc(runs), "requirement_coverage")
    assert (rc["freshness"], rc["classification"]) == ("desatualizado", "critico")


def _history(doc: dict[str, Any], name: str) -> list[dict[str, Any]]:
    return ind(doc, name)["critical_history"]


def test_ca_047_critico_sem_medicao_posterior(runs: Runs) -> None:
    rid = runs.cycle([crit("A", "sem_teste")], inputs=ref_inputs(spec_sha256="velha"))
    (rec,) = _history(calc(runs), "requirement_coverage")
    assert (rec["run_id"], rec["resolved"], rec["resolution"]) == (rid, False, None)
    assert rec["items"] == ["A"]


def test_ca_060_revalidado(runs: Runs) -> None:
    old = runs.cycle([crit("X-5", "sem_teste")])
    new = runs.cycle([crit("X-5")])
    doc = calc(runs)
    (rec,) = _history(doc, "requirement_coverage")
    assert rec["run_id"] == old
    assert rec["resolved"] is True
    assert rec["resolution"]["kind"] == "revalidado"
    assert rec["resolution"]["run_id"] == new
    e = ev(doc, rec["resolution"]["evidence"][0])
    assert e["artifact"] == f"{new}/coverage"
    assert e["pointer"] == "/requirements/0/criteria/0"


def test_ca_074_item_que_sumiu_nao_resolve(runs: Runs) -> None:
    runs.cycle([crit("X-5", "sem_teste"), crit("X-6")])
    runs.cycle([crit("X-6", "coberto_parcial")])
    (rec,) = _history(calc(runs), "requirement_coverage")
    assert (rec["resolved"], rec["resolution"]) == (False, None)


def test_ca_075_criterio_removido(runs: Runs) -> None:
    runs.cycle([crit("X-5", "sem_teste"), crit("X-6")])
    new = runs.cycle([crit("X-6")], extra={"impact": impact(["X-5"])})
    doc = calc(runs, spec_ids={"X-6"})
    (rec,) = _history(doc, "requirement_coverage")
    assert rec["resolved"] is True
    assert rec["resolution"]["kind"] == "especificacao_alterada"
    e = ev(doc, rec["resolution"]["evidence"][0])
    assert (e["artifact"], e["pointer"]) == (f"{new}/impact", "/criteria/0")


def test_ca_075_removido_mas_ainda_na_spec(runs: Runs) -> None:
    runs.cycle([crit("X-5", "sem_teste"), crit("X-6")])
    runs.cycle([crit("X-6")], extra={"impact": impact(["X-5"])})
    (rec,) = _history(calc(runs, spec_ids={"X-5", "X-6"}), "requirement_coverage")
    assert rec["resolved"] is False


def test_ca_090_resolucao_mista(runs: Runs) -> None:
    runs.cycle([crit("X-5", "sem_teste"), crit("X-6", "sem_teste")])
    runs.cycle([crit("X-5")], extra={"impact": impact(["X-6"])})
    (rec,) = _history(calc(runs, spec_ids={"X-5"}), "requirement_coverage")
    assert rec["resolution"]["kind"] == "misto"


def test_ca_091_codigo_de_motivo_revalidado(runs: Runs) -> None:
    runs.run("mutar", {"mutation": mutation(statuses(killed=1), originals_intact=False)})
    runs.run("mutar", {"mutation": mutation(statuses(killed=1))})
    (rec,) = _history(calc(runs), "code_mutation_score")
    assert rec["items"] == ["originals_intact"]
    assert rec["resolution"]["kind"] == "revalidado"


def test_medicao_posterior_desatualizada_nao_resolve(runs: Runs) -> None:
    runs.cycle([crit("X-5", "sem_teste")])
    runs.cycle([crit("X-5")], inputs=ref_inputs(tests_sha256="outro"))
    recs = _history(calc(runs), "requirement_coverage")
    assert recs[0]["resolved"] is False


def test_ca_076_tentativa_recente_incompleta(runs: Runs) -> None:
    old = runs.cycle()
    new = runs.cycle(status="incompleta", steps={"execution": "falhou"})
    doc = calc(runs)
    rc = ind(doc, "requirement_coverage")
    assert rc["source"]["run_id"] == old
    assert rc["latest_attempt"]["run_id"] == new
    assert rc["latest_attempt"]["run_status"] == "incompleta"
    assert {"indicator": "requirement_coverage", "run_id": new} in doc["snapshot"][
        "newer_failed_attempts"
    ]


def test_ca_076_tentativa_recente_invalida(runs: Runs) -> None:
    old = runs.cycle()
    new = runs.cycle(extra={"coverage": "{quebrado"})
    doc = calc(runs)
    rc = ind(doc, "requirement_coverage")
    assert rc["source"]["run_id"] == old
    assert rc["latest_attempt"]["artifact_availability"] == "invalido"
    assert {"indicator": "requirement_coverage", "run_id": new} in doc["snapshot"][
        "newer_failed_attempts"
    ]


def test_ca_093_sem_execucao_posterior(runs: Runs) -> None:
    runs.cycle()
    doc = calc(runs)
    for name in ("requirement_coverage", "specification_compliance", "test_pass_rate"):
        assert ind(doc, name)["latest_attempt"] is None


def test_incompleta_compativel_preferida_so_sem_completa(runs: Runs) -> None:
    only = runs.cycle(status="incompleta", steps={"execution": "parcial"})
    rc = ind(calc(runs), "requirement_coverage")
    assert rc["source"]["run_id"] == only
    assert rc["availability"] == "incompleto"
    assert rc["classification"] != "adequado"


def test_ca_077_consistente_mas_incompleto(runs: Runs) -> None:
    runs.cycle()
    runs.run("mutar-spec", {"spec_mutation": spec_mutation(statuses(killed=1))})
    doc = calc(runs)
    snap = doc["snapshot"]
    assert snap["temporal"]["consistent"] is True
    assert snap["completeness"]["complete"] is False
    assert "code_mutation_score" in snap["completeness"]["missing"]


def test_ca_094_snapshot(runs: Runs) -> None:
    runs.cycle([crit("A", "sem_teste")])
    runs.run(
        "mutar", {"mutation": mutation(statuses(killed=1))}, inputs=ref_inputs(app_sha256="velho")
    )
    doc = calc(runs)
    snap = doc["snapshot"]
    assert snap["temporal"]["consistent"] is False
    assert snap["temporal"]["stale"] == ["code_mutation_score"]
    assert snap["quality"]["counts"]["critico"] >= 1
    assert {"indicator": "requirement_coverage"}.items() <= snap["quality"]["unresolved_critical"][
        0
    ].items()


def test_ca_048_incompleto_nunca_adequado(runs: Runs) -> None:
    runs.run(
        "mutar",
        {"mutation": mutation(statuses(killed=5))},
        status="incompleta",
        steps={"mutation": "parcial"},
    )
    m = _cms(calc(runs))
    assert m["availability"] == "incompleto"
    assert m["classification"] == "atencao"


def test_ca_049_deterministico(runs: Runs) -> None:
    runs.cycle([crit("A"), crit("B", "sem_teste")])
    runs.run("mutar", {"mutation": mutation(statuses(killed=2, survived=1))})
    a = canonical_json(calcular(runs.root, reference=ref_inputs()))
    b = canonical_json(calcular(runs.root, reference=ref_inputs()))
    assert a == b
    doc = json.loads(a)
    assert "generated_at" not in doc
    assert doc["as_of"] == max(r["finished_at"] for r in doc["runs"])


def test_ca_050_schema_rejeita_valor_sem_evidencia(runs: Runs) -> None:
    runs.cycle()
    doc = json.loads(canonical_json(calcular(runs.root, reference=ref_inputs())))
    jsonschema.validate(doc, SCHEMA)
    doc["indicators"]["test_pass_rate"]["metric"]["evidence"] = []
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, SCHEMA)


def test_ca_051_data_origin(runs: Runs) -> None:
    runs.cycle()
    assert calc(runs)["project"]["data_origin"] == "nao_declarada"
    assert calc(runs, data_origin="simulado")["project"]["data_origin"] == "simulado"


@pytest.mark.parametrize(
    "bad", ["{nao json", json.dumps({**coverage([crit("A")]), "requirements": "x"})]
)
def test_ca_052_artefato_invalido(runs: Runs, bad: str) -> None:
    runs.cycle(extra={"coverage": bad})
    rc = ind(calc(runs), "requirement_coverage")
    assert (rc["availability"], rc["metric"]["value"]) == ("invalido", None)
    assert rc["availability_reason"]["code"] == "artefato_invalido"


def test_ca_052_campo_obrigatorio_ausente(runs: Runs) -> None:
    data = mutation(statuses(killed=1))
    del data["killed"]
    runs.run("mutar", {"mutation": data})
    assert _cms(calc(runs))["availability"] == "invalido"


def test_ca_053_imports_da_camada() -> None:
    pkg = ROOT / "src" / "sdqe" / "indicadores"
    files = sorted(pkg.glob("*.py"))
    assert files
    for f in files:
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for n in names:
                if n == "sdqe" or n.startswith("sdqe."):
                    assert n.startswith(("sdqe.contracts", "sdqe.indicadores")), (f.name, n)


def test_runs_e_artefatos_registrados(runs: Runs) -> None:
    rid = runs.cycle()
    doc = calc(runs)
    run = next(r for r in doc["runs"] if r["run_id"] == rid)
    assert run["command"] == "ciclo"
    assert run["data_origin"] == "simulado"
    for a in doc["artifacts"]:
        assert a["id"] == f"{a['run_id']}/{a['kind']}"
        assert len(a["sha256"]) == 64
    refs = {e["artifact"] for e in doc["evidence"]}
    assert refs <= {a["id"] for a in doc["artifacts"]}


def test_motivos_em_ordem(runs: Runs) -> None:
    runs.run(
        "analisar",
        {"analysis": analysis(["X"], alerts=[alert("Warning", "X")], semantic="nao_executada")},
    )
    sq = ind(calc(runs), "specification_quality")
    keys = [(r["code"], r["items"]) for r in sq["reasons"]]
    assert keys == sorted(keys)


def test_sem_execucoes(runs: Runs) -> None:
    doc = calc(runs)
    assert all(i["availability"] == "ausente" for i in doc["indicators"].values())
    assert doc["as_of"] is None
