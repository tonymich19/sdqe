"""Hardening do M1: RF-009 (CA-099 a CA-109) e lacunas apontadas pelos mutantes sobreviventes.

Evidência adulterada, incompatível ou que não pode ser conferida não sustenta "conforme" nem
entra como fonte complementar.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from indicadores_base import (
    TEST_FILES,
    Runs,
    coverage,
    crit,
    execution,
    files_inputs,
    human_records,
    link,
    mutation,
    ref_inputs,
    statuses,
    tq_report,
    tresult,
)

from sdqe.contracts.indicators import rule_violations
from sdqe.indicadores import calcular, canonical_json
from sdqe.indicadores.integridade import _MISSING, resolve

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "docs" / "schemas" / "indicators.v1.schema.json").read_text())
REF = files_inputs()


@pytest.fixture
def runs(tmp_path: Path) -> Runs:
    return Runs(tmp_path)


def calc(runs: Runs, reference: dict[str, str | None] | None = REF) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads(canonical_json(calcular(runs.root, reference=reference)))
    jsonschema.validate(doc, SCHEMA)
    return doc


def ind(doc: dict[str, Any], name: str) -> dict[str, Any]:
    return doc["indicators"][name]


def codes(i: dict[str, Any]) -> list[str]:
    return [r["code"] for r in i["reasons"]]


def _run_dir(runs: Runs, run_id: str) -> Path:
    return runs.root / ".sdqe" / "runs" / run_id


def _tamper(runs: Runs, run_id: str, kind: str) -> None:
    path = _run_dir(runs, run_id) / f"{kind}.json"
    data = json.loads(path.read_text())
    data["summary"] = "alterado depois da execução"
    path.write_text(json.dumps(data))


# ------------------------------------------------------------------ artefato adulterado


def test_ca_100_artefato_adulterado_sem_alternativa(runs: Runs) -> None:
    rid = runs.cycle(test_files=TEST_FILES, inputs=REF)
    _tamper(runs, rid, "coverage")
    rc = ind(calc(runs), "requirement_coverage")
    assert (rc["availability"], rc["classification"]) == ("invalido", None)
    assert rc["availability_reason"]["code"] == "artefato_adulterado"


def test_ca_100_artefato_adulterado_usa_anterior(runs: Runs) -> None:
    old = runs.cycle(test_files=TEST_FILES, inputs=REF)
    new = runs.cycle(test_files=TEST_FILES, inputs=REF)
    _tamper(runs, new, "coverage")
    doc = calc(runs)
    rc = ind(doc, "requirement_coverage")
    assert rc["source"]["run_id"] == old
    assert rc["latest_attempt"]["artifact_availability"] == "invalido"
    assert {"indicator": "requirement_coverage", "run_id": new} in doc["snapshot"][
        "newer_failed_attempts"
    ]


def test_artefato_sem_hash_gravado_continua_legivel(runs: Runs) -> None:
    runs.cycle(artifact_hashes=False)
    rc = ind(calc(runs, ref_inputs()), "requirement_coverage")
    assert rc["availability"] == "disponivel"


# ------------------------------------------------------------------ fonte complementar


def _five() -> list[dict[str, Any]]:
    return [crit(f"C{i}") for i in range(5)]


def _tq(sha_t: str | None = "f1") -> dict[str, Any]:
    return tq_report(
        [("C0::t0", ["instavel"], sha_t)] + [(f"C{i}::t0", [], "f1") for i in range(1, 5)]
    )


def _tpr(doc: dict[str, Any]) -> dict[str, Any]:
    return ind(doc, "test_pass_rate")


def test_ca_058_complemento_conferido_por_arquivo(runs: Runs) -> None:
    runs.cycle(_five(), test_files=TEST_FILES, inputs=REF)
    qual = runs.run("qualificar", {"test_quality": _tq()}, inputs=REF, test_files=TEST_FILES)
    t = _tpr(calc(runs))
    assert t["source"]["complementary"][0]["run_id"] == qual
    assert t["classification"] == "atencao"


def test_ca_101_file_sha256_divergente(runs: Runs) -> None:
    runs.cycle(_five(), test_files=TEST_FILES, inputs=REF)
    runs.run("qualificar", {"test_quality": _tq("ee")}, inputs=REF, test_files=TEST_FILES)
    t = _tpr(calc(runs))
    assert t["source"]["complementary"] == []
    (r,) = [r for r in t["reasons"] if r["code"] == "complemento_incompativel"]
    assert "C0::t0" in r["items"]
    assert t["classification"] == "adequado"


def test_ca_102_fonte_primaria_sem_test_files(runs: Runs) -> None:
    runs.cycle(_five(), inputs=REF)
    runs.run("qualificar", {"test_quality": _tq()}, inputs=REF)
    t = _tpr(calc(runs))
    assert t["source"]["complementary"] == []
    assert "complemento_nao_verificavel" in codes(t)
    assert "complemento_incompativel" not in codes(t)


def test_ca_102_teste_sem_file_sha256(runs: Runs) -> None:
    runs.cycle(_five(), test_files=TEST_FILES, inputs=REF)
    runs.run("qualificar", {"test_quality": _tq(None)}, inputs=REF, test_files=TEST_FILES)
    t = _tpr(calc(runs))
    assert t["source"]["complementary"] == []
    assert "complemento_nao_verificavel" in codes(t)
    assert "complemento_incompativel" not in codes(t)


def test_ca_102_arquivo_fora_de_test_files(runs: Runs) -> None:
    files = {"tests/u.py": "f2"}
    ref = files_inputs(files)
    runs.cycle(_five(), test_files=files, inputs=ref)
    runs.run("qualificar", {"test_quality": _tq()}, inputs=ref, test_files=files)
    t = _tpr(calc(runs, ref))
    assert t["source"]["complementary"] == []
    assert "complemento_nao_verificavel" in codes(t)


def test_ca_103_test_files_inconsistente(runs: Runs) -> None:
    runs.cycle(_five(), test_files={**TEST_FILES, "tests/u.py": "aa"}, inputs=REF)
    runs.run("qualificar", {"test_quality": _tq()}, inputs=REF, test_files=TEST_FILES)
    t = _tpr(calc(runs))
    assert t["source"]["complementary"] == []
    assert "complemento_nao_verificavel" in codes(t)


def test_test_files_com_hash_nao_hexadecimal_e_inconsistente(runs: Runs) -> None:
    runs.cycle(_five(), test_files={**TEST_FILES, "tests/u.py": "zz"}, inputs=REF)
    runs.run("qualificar", {"test_quality": _tq()}, inputs=REF, test_files=TEST_FILES)
    assert "complemento_nao_verificavel" in codes(_tpr(calc(runs)))


# ------------------------------------------------------------------ rastreabilidade


def _state(doc: dict[str, Any], cid: str = "A") -> dict[str, Any]:
    sc = ind(doc, "specification_compliance")
    item: dict[str, Any] = next(i for i in sc["items"] if i["id"] == cid)
    return item


def _conforme_cycle(runs: Runs, ln: dict[str, Any], **kw: Any) -> str:
    kw.setdefault("test_files", TEST_FILES)
    kw.setdefault("inputs", REF)
    records = kw.pop("records", None) or human_records(links=[ln])
    return runs.cycle([crit("A", origin="oficial")], records=records, **kw)


def test_ca_071_conforme_verificavel(runs: Runs) -> None:
    _conforme_cycle(runs, link("A::t0", "A"))
    item = _state(calc(runs))
    assert item["state"] == "conforme"
    assert item["limitations"] == []


def test_ca_106_rastreabilidade_desatualizada(runs: Runs) -> None:
    _conforme_cycle(runs, link("A::t0", "A", invalid=["teste_alterado"]))
    item = _state(calc(runs))
    assert item["state"] == "indicio_conformidade"
    assert item["reasons"] == ["rastreabilidade_desatualizada"]


@pytest.mark.parametrize("invalid", [["criterio_alterado"], ["teste_inexistente"]])
def test_ca_106_outros_motivos_desatualizam(runs: Runs, invalid: list[str]) -> None:
    _conforme_cycle(runs, link("A::t0", "A", invalid=invalid))
    assert _state(calc(runs))["reasons"] == ["rastreabilidade_desatualizada"]


def test_ca_107_rastreabilidade_sem_hash(runs: Runs) -> None:
    ln = link("A::t0", "A", invalid=["sem_hash"], test_sha=None)
    _conforme_cycle(runs, ln)
    item = _state(calc(runs))
    assert item["state"] == "indicio_conformidade"
    assert item["reasons"] == ["rastreabilidade_nao_verificavel"]


def test_ca_108_hash_do_teste_incompativel_com_a_execucao(runs: Runs) -> None:
    _conforme_cycle(runs, link("A::t0", "A", test_sha="ab"))
    item = _state(calc(runs))
    assert item["state"] == "indicio_conformidade"
    assert item["reasons"] == ["rastreabilidade_incompativel"]


def test_ca_108_arquivo_do_teste_fora_de_test_files(runs: Runs) -> None:
    _conforme_cycle(runs, link("A::t0", "A", test_file="tests/outro.py"))
    assert _state(calc(runs))["reasons"] == ["rastreabilidade_incompativel"]


def test_ca_108_test_files_inconsistente(runs: Runs) -> None:
    _conforme_cycle(runs, link("A::t0", "A"), test_files={**TEST_FILES, "tests/u.py": "aa"})
    assert _state(calc(runs))["reasons"] == ["rastreabilidade_incompativel"]


def test_ca_108_traceability_sha256_incompativel(runs: Runs) -> None:
    records = human_records(links=[link("A::t0", "A")])
    records["traceability_sha256"] = "outra-rastreabilidade"
    _conforme_cycle(runs, {}, records=records)
    item = _state(calc(runs))
    assert item["state"] == "indicio_conformidade"
    assert item["reasons"] == ["rastreabilidade_incompativel"]


def test_ca_109_manifest_sem_artifact_sha256(runs: Runs) -> None:
    _conforme_cycle(runs, link("A::t0", "A"), artifact_hashes=False)
    item = _state(calc(runs))
    assert item["state"] == "indicio_conformidade"
    assert item["reasons"] == ["evidencia_nao_verificavel"]


def test_ca_109_registros_humanos_inexistente(runs: Runs) -> None:
    rid = _conforme_cycle(runs, link("A::t0", "A"))
    (_run_dir(runs, rid) / "registros_humanos.json").unlink()
    item = _state(calc(runs))
    assert item["state"] == "indicio_conformidade"
    assert item["reasons"] == ["evidencia_nao_verificavel"]


def test_ca_109_registros_humanos_adulterado(runs: Runs) -> None:
    rid = _conforme_cycle(runs, link("A::t0", "A"))
    path = _run_dir(runs, rid) / "registros_humanos.json"
    data = json.loads(path.read_text())
    data["traceability"][0]["author"] = "Outra pessoa"
    path.write_text(json.dumps(data))
    assert _state(calc(runs))["reasons"] == ["evidencia_nao_verificavel"]


def test_vale_a_primeira_entrada_que_confere(runs: Runs) -> None:
    links = [link("A::t0", "A", invalid=["teste_alterado"]), link("A::t0", "A")]
    _conforme_cycle(runs, {}, records=human_records(links=links))
    assert _state(calc(runs))["state"] == "conforme"


def test_sem_entrada_que_confere_vale_o_motivo_da_primeira(runs: Runs) -> None:
    links = [
        link("A::t0", "A", invalid=["sem_hash"], test_sha=None),
        link("A::t0", "A", invalid=["teste_alterado"]),
    ]
    _conforme_cycle(runs, {}, records=human_records(links=links))
    assert _state(calc(runs))["reasons"] == ["rastreabilidade_nao_verificavel"]


def test_entrada_inferida_continua_sem_revisao(runs: Runs) -> None:
    _conforme_cycle(runs, link("A::t0", "A", "inferida"))
    assert _state(calc(runs))["reasons"] == ["assercoes_nao_revisadas"]


# ------------------------------------------------------------------ lacunas dos mutantes


def test_referencia_execucao_base_ignora_execucao_posterior_que_nao_e_ciclo(
    runs: Runs,
) -> None:
    """Mutantes __init__.py:74 (== -> != e or -> and): a base é o último ciclo."""
    cycle = runs.cycle(inputs=ref_inputs(app_sha256="do-ciclo"))
    runs.run("mutar", {"mutation": mutation(statuses(killed=1))}, inputs=ref_inputs())
    doc = calcular(runs.root, reference=None).model_dump(mode="json")
    assert doc["reference"]["run_id"] == cycle
    assert doc["reference"]["inputs"]["app_sha256"] == "do-ciclo"


def test_coverage_da_0_1_2_sem_measured_e_invalido(runs: Runs) -> None:
    """Mutantes leitura.py:48 ((0, 1, 2) -> (1, 1, 2), (0, 2, 2), (0, 1, 3)): o limite vale."""
    cov = coverage([crit("A")], measured=None)
    arts = {"execution": execution([tresult("A::t0")]), "coverage": cov}
    runs.run("ciclo", arts, version="0.1.2")
    rc = ind(calc(runs, ref_inputs()), "requirement_coverage")
    assert rc["availability"] == "invalido"
    assert rc["availability_reason"]["code"] == "artefato_invalido"
    runs.run("ciclo", arts, version="0.1.1")
    rc = ind(calc(runs, ref_inputs()), "requirement_coverage")
    assert rc["availability"] == "disponivel"


def test_mutar_nao_e_tentativa_de_cobertura(runs: Runs) -> None:
    """Mutante selecao.py:77 (and -> or): uma execução de mutar não produz cobertura."""
    cycle = runs.cycle()
    runs.run("mutar", {"mutation": mutation(statuses(killed=1))})
    doc = calc(runs, ref_inputs())
    for name in ("requirement_coverage", "specification_compliance", "test_pass_rate"):
        assert ind(doc, name)["source"]["run_id"] == cycle
        assert ind(doc, name)["latest_attempt"] is None
    assert doc["snapshot"]["newer_failed_attempts"] == []


def test_metricas_nao_sao_inferidas_sem_motivo(runs: Runs) -> None:
    """Mutantes calculos.py:68 e indicators.py:59 (inferred False -> True)."""
    runs.cycle()
    doc = calc(runs, ref_inputs())
    for name, i in doc["indicators"].items():
        for m in [i["metric"], *i["secondary_metrics"]]:
            assert m["inferred"] is False, (name, m["name"])


def test_regra_incompleto_so_rejeita_adequado() -> None:
    """Mutante indicators.py:257 (cl == "adequado" -> !=)."""
    base = {"metric": {}, "freshness": "atual"}
    ok = {"indicators": {"x": {**base, "availability": "incompleto", "classification": "atencao"}}}
    assert rule_violations(ok) == []
    bad = {
        "indicators": {"x": {**base, "availability": "incompleto", "classification": "adequado"}}
    }
    assert rule_violations(bad) == [
        ("/indicators/x/classification", "availability incompleto não admite adequado")
    ]


@pytest.mark.parametrize(
    ("data", "pointer"),
    [([1, 2], "/x"), ({"a": 1}, "/0"), ([1], "/1"), ({"a": [1]}, "/a/-")],
)
def test_ponteiro_que_nao_resolve(data: Any, pointer: str) -> None:
    """Mutante integridade.py:40 (and -> or): índice não numérico ou chave numérica ausente."""
    assert resolve(data, pointer) is _MISSING
