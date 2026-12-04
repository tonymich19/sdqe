"""``sdqe indicadores`` (N-10) e a integridade das evidências (RF-008: CA-078 a CA-082, CA-095,
CA-096) com a demo Python real e o CA-050 pelo ``--verificar``."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from sdqe.cli import main

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "exemplos" / "demo-estoque-python"
OUT = Path(".sdqe") / "indicadores" / "indicators.v1.json"


@pytest.fixture(scope="module")
def demo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    dst = tmp_path_factory.mktemp("demo") / "demo"
    shutil.copytree(DEMO, dst)
    for cmd in (["ciclo", "--sem-ia"], ["mutar"], ["qualificar"]):
        main(["--projeto", str(dst), *cmd])
    assert main(["--projeto", str(dst), "indicadores"]) == 0
    return dst


@pytest.fixture
def copy(demo: Path, tmp_path: Path) -> Path:
    dst = tmp_path / "demo"
    shutil.copytree(demo, dst)
    return dst


def _doc(root: Path) -> dict[str, Any]:
    return json.loads((root / OUT).read_text(encoding="utf-8"))


def _save(root: Path, doc: dict[str, Any]) -> Path:
    path = root / "alterado.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def _verify(root: Path, path: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    capsys.readouterr()
    code = main(["--projeto", str(root), "indicadores", "--verificar", str(path)])
    return code, capsys.readouterr().out


def test_ca_082_demo_sem_violacao(demo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc(demo)
    assert doc["kind"] == "indicators"
    assert doc["project"]["data_origin"] == "simulado"
    assert doc["reference"]["source"] == "projeto"
    names = set(doc["indicators"])
    assert names == {
        "specification_quality",
        "requirement_coverage",
        "specification_compliance",
        "test_pass_rate",
        "code_mutation_score",
        "specification_mutation_score",
        "quality_gate",
    }
    assert doc["indicators"]["code_mutation_score"]["availability"] == "disponivel"
    assert doc["indicators"]["code_mutation_score"]["freshness"] == "atual"
    assert doc["indicators"]["requirement_coverage"]["freshness"] == "atual"
    assert doc["indicators"]["specification_mutation_score"]["availability"] == "ausente"
    assert _verify(demo, demo / OUT, capsys)[0] == 0


def test_ca_101_complemento_real_conferido_por_arquivo(demo: Path) -> None:
    """Na demo real, o file_sha256 de cada teste de qualificar confere com inputs.test_files."""
    tpr = _doc(demo)["indicators"]["test_pass_rate"]
    (comp,) = tpr["source"]["complementary"]
    assert "file_sha256" in comp["hashes_checked"]
    assert "complemento_nao_verificavel" not in [r["code"] for r in tpr["reasons"]]


def test_ca_100_artefato_adulterado_na_demo(copy: Path) -> None:
    runs = sorted((copy / ".sdqe" / "runs").iterdir())
    cycle = next(d for d in runs if (d / "coverage.json").is_file())
    path = cycle / "coverage.json"
    path.write_text(path.read_text().replace('"coberto"', '"sem_teste"', 1), encoding="utf-8")
    assert main(["--projeto", str(copy), "indicadores"]) == 0
    rc = _doc(copy)["indicators"]["requirement_coverage"]
    assert rc["availability"] == "invalido"
    assert rc["availability_reason"]["code"] == "artefato_adulterado"


def test_saida_em_outro_arquivo(copy: Path) -> None:
    dst = copy / "fora.json"
    assert main(["--projeto", str(copy), "indicadores", "--saida", str(dst)]) == 0
    assert json.loads(dst.read_text())["kind"] == "indicators"


def test_ca_049_reexecucao_identica(copy: Path) -> None:
    before = (copy / OUT).read_bytes()
    assert main(["--projeto", str(copy), "indicadores"]) == 0
    assert (copy / OUT).read_bytes() == before


def test_ca_078_hash_divergente(copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc(copy)
    art = doc["artifacts"][0]
    path = copy / art["path"]
    path.write_text(path.read_text() + " ", encoding="utf-8")
    code, out = _verify(copy, copy / OUT, capsys)
    assert code == 1
    assert "hash_divergente evidence=" in out
    assert f"artifact={art['id']}" in out


def test_ca_079_ponteiro_invalido(copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc(copy)
    doc["evidence"][0]["pointer"] = "/nao/existe"
    code, out = _verify(copy, _save(copy, doc), capsys)
    assert code == 1
    assert "ponteiro_invalido" in out
    assert "pointer=/nao/existe" in out


def test_ca_080_execucao_inexistente(copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc(copy)
    doc["artifacts"][0]["run_id"] = "20990101T000000Z-000000"
    code, out = _verify(copy, _save(copy, doc), capsys)
    assert code == 1
    assert "execucao_inexistente" in out


def test_ca_081_id_inexistente(copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc(copy)
    item = doc["indicators"]["requirement_coverage"]["items"][0]
    item["id"] = "CA-999"
    code, out = _verify(copy, _save(copy, doc), capsys)
    assert code == 1
    assert "id_inexistente" in out


def test_ca_096_evidencia_e_artefato_inexistentes(
    copy: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    doc = _doc(copy)
    doc["indicators"]["requirement_coverage"]["items"][0]["evidence"] = ["ev-000000000000"]
    code, out = _verify(copy, _save(copy, doc), capsys)
    assert code == 1
    assert "evidencia_inexistente" in out
    doc = _doc(copy)
    (copy / doc["artifacts"][0]["path"]).unlink()
    code, out = _verify(copy, copy / OUT, capsys)
    assert code == 1
    assert "artefato_inexistente" in out


def test_ca_050_verificar_rejeita_documento(copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc(copy)
    doc["indicators"]["test_pass_rate"]["metric"]["evidence"] = []
    code, out = _verify(copy, _save(copy, doc), capsys)
    assert code == 2
    line = next(ln for ln in out.splitlines() if ln.startswith("documento_invalido "))
    assert line.startswith("documento_invalido /indicators/test_pass_rate/metric/evidence: ")
    assert line.split(": ", 1)[1].strip()


def test_verificar_json_quebrado(copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = copy / "quebrado.json"
    path.write_text("{", encoding="utf-8")
    code, out = _verify(copy, path, capsys)
    assert code == 2
    assert out.startswith("documento_invalido ")


def test_verificar_campo_errado(copy: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc(copy)
    doc["indicators"]["test_pass_rate"]["availability"] = "talvez"
    code, out = _verify(copy, _save(copy, doc), capsys)
    assert code == 2
    assert "documento_invalido /indicators/test_pass_rate/availability: " in out


def test_ca_095_nao_grava_com_violacao(
    copy: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from sdqe.indicadores import documento

    (copy / OUT).unlink()
    original = documento.Registry.evidence

    def broken(self: documento.Registry, artifact: str, pointer: str, **kw: Any) -> str:
        return original(self, artifact, "/nao/existe" + pointer, **kw)

    monkeypatch.setattr(documento.Registry, "evidence", broken)
    capsys.readouterr()
    assert main(["--projeto", str(copy), "indicadores"]) == 2
    out = capsys.readouterr().out
    assert any(ln.startswith("ponteiro_invalido evidence=") for ln in out.splitlines())
    assert not (copy / OUT).exists()
