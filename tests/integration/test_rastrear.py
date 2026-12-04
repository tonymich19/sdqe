"""RF-009 (hardening do M1): hashes verificáveis no manifest e ``sdqe rastrear``.

CA-099: o manifest grava inputs.test_files e artifact_sha256, e o tests_sha256 se recalcula
a partir de test_files. CA-104 e CA-105: a revisão das asserções guarda os hashes do teste e
do critério, e o ciclo diz se ela ainda vale.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from sdqe.cli import main

TEST = "tests/sdqe/test_sdqe_rf_001.py::test_ca_001_recusa_acima_do_estoque"
TEST_FILE = "tests/sdqe/test_sdqe_rf_001.py"
TRACE = Path(".sdqe") / "rastreabilidade.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cycle(root: Path) -> Path:
    main(["--projeto", str(root), "ciclo", "--sem-ia"])
    last = json.loads((root / ".sdqe" / "ultima-execucao.json").read_text())
    return root / last["dir"]


def _rastrear(root: Path, test: str = TEST, criterion: str = "CA-001") -> int:
    return main(
        ["--projeto", str(root), "rastrear", test, "--criterio", criterion,
         "--cobertura", "completa", "--por", "Tony"]
    )  # fmt: skip


def _links(run: Path) -> list[dict[str, Any]]:
    links: list[dict[str, Any]] = json.loads((run / "registros_humanos.json").read_text())[
        "traceability"
    ]
    return links


def test_ca_099_manifest_grava_test_files_e_artifact_sha256(app_python: Path) -> None:
    run = _cycle(app_python)
    manifest = json.loads((run / "manifest.json").read_text())
    files = manifest["inputs"]["test_files"]
    assert {f["path"] for f in files} >= {TEST_FILE, "tests/sdqe/test_sdqe_rf_002.py"}
    for f in files:
        assert f["sha256"] == _sha(app_python / f["path"])
    h = hashlib.sha256()
    for f in files:
        h.update(f["path"].encode())
        h.update(b"\0")
        h.update(bytes.fromhex(f["sha256"]))
    assert h.hexdigest() == manifest["inputs"]["tests_sha256"]
    assert set(manifest["artifact_sha256"]) == set(manifest["artifacts"])
    for kind, rel in manifest["artifacts"].items():
        assert manifest["artifact_sha256"][kind] == _sha(app_python / rel)


def test_ca_104_rastrear_grava_hashes(app_python: Path) -> None:
    assert _rastrear(app_python) == 0
    data = json.loads((app_python / TRACE).read_text())
    assert data["schema_version"] == "1.1"
    (entry,) = data["links"]
    assert entry["test"] == TEST
    assert entry["origin"] == "pessoa"
    assert entry["author"] == "Tony"
    assert entry["coverage"] == {"CA-001": "completa"}
    assert entry["test_file"] == TEST_FILE
    assert entry["test_sha256"] == _sha(app_python / TEST_FILE)
    assert set(entry["criteria_sha256"]) == {"CA-001"}


def test_ca_104_rastrear_substitui_entrada_do_mesmo_teste(app_python: Path) -> None:
    assert _rastrear(app_python) == 0
    assert _rastrear(app_python, criterion="CA-002") == 0
    (entry,) = json.loads((app_python / TRACE).read_text())["links"]
    assert entry["criteria"] == ["CA-002"]


def test_ca_104_teste_ou_criterio_inexistente(app_python: Path) -> None:
    assert _rastrear(app_python, test=f"{TEST_FILE}::test_nao_existe") == 2
    assert not (app_python / TRACE).exists()
    assert _rastrear(app_python, criterion="CA-999") == 2
    assert not (app_python / TRACE).exists()
    assert _rastrear(app_python) == 0
    before = (app_python / TRACE).read_bytes()
    assert _rastrear(app_python, test="tests/nao_existe.py::test_x") == 2
    assert (app_python / TRACE).read_bytes() == before


def test_ca_104_rastrear_exige_autor(app_python: Path) -> None:
    code = main(
        ["--projeto", str(app_python), "rastrear", TEST, "--criterio", "CA-001",
         "--cobertura", "completa", "--por", " "]
    )  # fmt: skip
    assert code == 2


def test_ca_105_entrada_valida_no_ciclo(app_python: Path) -> None:
    _rastrear(app_python)
    run = _cycle(app_python)
    (entry,) = _links(run)
    assert (entry["valid"], entry["invalid_reasons"]) == (True, [])
    manifest = json.loads((run / "manifest.json").read_text())
    rec = json.loads((run / "registros_humanos.json").read_text())
    assert rec["traceability_sha256"] == manifest["inputs"]["traceability_sha256"]


def test_ca_105_teste_alterado(app_python: Path) -> None:
    _rastrear(app_python)
    path = app_python / TEST_FILE
    path.write_text(path.read_text() + "\n# alterado depois da revisão\n")
    (entry,) = _links(_cycle(app_python))
    assert (entry["valid"], entry["invalid_reasons"]) == (False, ["teste_alterado"])


def test_ca_105_criterio_alterado(app_python: Path) -> None:
    _rastrear(app_python)
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(spec.read_text().replace("6 unidades", "7 unidades"))
    (entry,) = _links(_cycle(app_python))
    assert entry["valid"] is False
    assert "criterio_alterado" in entry["invalid_reasons"]


def test_ca_105_entrada_sem_hash(app_python: Path) -> None:
    (app_python / TRACE).parent.mkdir(parents=True, exist_ok=True)
    legacy = {
        "schema_version": "1.0",
        "links": [
            {"test": TEST, "criteria": ["CA-001"], "origin": "pessoa", "author": "Tony",
             "coverage": {"CA-001": "completa"}}
        ],
    }  # fmt: skip
    (app_python / TRACE).write_text(json.dumps(legacy))
    (entry,) = _links(_cycle(app_python))
    assert entry["valid"] is False
    assert "sem_hash" in entry["invalid_reasons"]


def test_ca_105_teste_inexistente(app_python: Path) -> None:
    _rastrear(app_python)
    (app_python / TEST_FILE).unlink()
    (entry,) = _links(_cycle(app_python))
    assert "teste_inexistente" in entry["invalid_reasons"]
