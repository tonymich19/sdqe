"""N-04 (M1): revisão humana de falha (``sdqe revisar-falha``) e registros humanos da execução.

A revisão grava a origem confirmada da falha com os hashes do critério, do teste e do
código. O ciclo copia as revisões e a rastreabilidade para ``registros_humanos.json`` e diz,
para cada revisão, se ela ainda vale (CA-016, CA-018).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sdqe.cli import main


def _break_app(root: Path) -> None:
    path = root / "app" / "estoque.py"
    path.write_text(path.read_text().replace("quantidade <= estoque", "quantidade <= estoque + 1"))


def _last_run(root: Path) -> Path:
    run = json.loads((root / ".sdqe" / "ultima-execucao.json").read_text())
    return root / run["dir"]


def _cycle(root: Path) -> Path:
    main(["--projeto", str(root), "ciclo", "--sem-ia"])
    return _last_run(root)


def test_revisar_falha_grava_origem_e_hashes(app_python: Path) -> None:
    _break_app(app_python)
    _cycle(app_python)
    code = main(
        [
            "--projeto",
            str(app_python),
            "revisar-falha",
            "CA-001",
            "--origem",
            "codigo",
            "--por",
            "Tony",
            "--motivo",
            "reserva acima do estoque aceita",
        ]
    )
    assert code == 0
    data = json.loads((app_python / ".sdqe" / "revisoes-falhas.json").read_text())
    assert data["schema_version"] == "1.0"
    (rev,) = data["reviews"]
    assert rev["criterion_id"] == "CA-001"
    assert rev["item"].endswith("test_ca_001_recusa_acima_do_estoque")
    assert rev["confirmed_origin"] == "codigo"
    assert rev["reviewed_by"] == "Tony"
    for field in ("criterion_sha256", "item_sha256", "app_sha256"):
        assert rev[field]


def test_ciclo_grava_revisao_valida(app_python: Path) -> None:
    _break_app(app_python)
    _cycle(app_python)
    main(["--projeto", str(app_python), "revisar-falha", "CA-001", "--origem", "teste",
          "--por", "Tony", "--motivo", "assercao errada"])  # fmt: skip
    run = _cycle(app_python)
    rec = json.loads((run / "registros_humanos.json").read_text())
    assert rec["kind"] == "human_records"
    (rev,) = rec["failure_reviews"]
    assert rev["valid"] is True
    assert rev["invalid_reasons"] == []
    manifest = json.loads((run / "manifest.json").read_text())
    assert manifest["inputs"]["failure_reviews_sha256"] == rec["failure_reviews_sha256"]


def test_ca_018_revisao_com_hash_divergente_nao_vale(app_python: Path) -> None:
    _break_app(app_python)
    _cycle(app_python)
    main(["--projeto", str(app_python), "revisar-falha", "CA-001", "--origem", "codigo",
          "--por", "Tony", "--motivo", "bug"])  # fmt: skip
    test = app_python / "tests" / "sdqe" / "test_sdqe_rf_001.py"
    test.write_text(test.read_text() + "\n# revisado\n")
    run = _cycle(app_python)
    (rev,) = json.loads((run / "registros_humanos.json").read_text())["failure_reviews"]
    assert rev["valid"] is False
    assert rev["invalid_reasons"] == ["teste_alterado"]
    app = app_python / "app" / "estoque.py"
    app.write_text(app.read_text() + "\n# outro\n")
    run = _cycle(app_python)
    (rev,) = json.loads((run / "registros_humanos.json").read_text())["failure_reviews"]
    assert rev["invalid_reasons"] == ["codigo_alterado", "teste_alterado"]


def test_ciclo_copia_a_rastreabilidade(app_python: Path) -> None:
    trace = {
        "schema_version": "1.0",
        "links": [
            {
                "test": "test_ca_001_recusa",
                "criteria": ["CA-001"],
                "origin": "pessoa",
                "author": "Tony",
                "coverage": {"CA-001": "completa"},
            }
        ],
    }
    (app_python / ".sdqe").mkdir(exist_ok=True)
    (app_python / ".sdqe" / "rastreabilidade.json").write_text(json.dumps(trace))
    run = _cycle(app_python)
    rec = json.loads((run / "registros_humanos.json").read_text())
    assert rec["traceability"][0]["coverage"] == {"CA-001": "completa"}
    assert rec["traceability_sha256"]


@pytest.mark.parametrize(
    ("args", "msg"),
    [
        (["CA-001", "--origem", "codigo", "--por", "Tony", "--motivo", "x"], "sem falha"),
        (["CA-999", "--origem", "codigo", "--por", "Tony", "--motivo", "x"], "não existe"),
        (["CA-001", "--origem", "codigo", "--por", " ", "--motivo", "x"], "--por"),
        (["CA-001", "--origem", "codigo", "--por", "Tony", "--motivo", " "], "--motivo"),
    ],
)
def test_revisar_falha_recusa_entrada_invalida(
    app_python: Path, capsys: pytest.CaptureFixture[str], args: list[str], msg: str
) -> None:
    _cycle(app_python)
    capsys.readouterr()
    assert main(["--projeto", str(app_python), "revisar-falha", *args]) == 2
    assert msg in capsys.readouterr().err


def test_revisar_falha_sem_ciclo(app_python: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["--projeto", str(app_python), "revisar-falha", "CA-001", "--origem", "codigo",
                 "--por", "Tony", "--motivo", "x"])  # fmt: skip
    assert code == 2
    assert "rode 'sdqe ciclo'" in capsys.readouterr().err
