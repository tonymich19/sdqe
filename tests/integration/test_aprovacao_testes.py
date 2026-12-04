"""P-04/P-11/P-14: origem da cobertura, aprovação humana dos testes e --exigir-oficial."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sdqe import __version__
from sdqe.cli import main
from sdqe.contracts import CoverageReport


def _last_coverage(app: Path) -> CoverageReport:
    run = json.loads((app / ".sdqe" / "ultima-execucao.json").read_text("utf-8"))
    return CoverageReport.model_validate_json(
        (app / run["dir"] / "coverage.json").read_text("utf-8")
    )


def test_cobertura_experimental_ate_aprovacao_humana(app_python: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    p = str(app_python)
    assert main(["--projeto", p, "ciclo", "--sem-ia"]) == 0
    out = capsys.readouterr().out
    assert "por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial)" in out
    assert "sdqe aprovar-suite --por NOME" in out
    cov = _last_coverage(app_python)
    assert cov.suite == "experimental"
    assert cov.experimental_only
    assert {cc.origin for rc in cov.requirements for cc in rc.criteria if cc.tests} == {
        "experimental"
    }
    # --exigir-oficial: coberto só por testes experimentais é problema de qualidade
    assert main(["--projeto", p, "ciclo", "--sem-ia", "--exigir-oficial"]) == 1
    capsys.readouterr()

    files = sorted(
        f.relative_to(app_python).as_posix() for f in (app_python / "tests").rglob("test_*.py")
    )
    assert main(["--projeto", p, "aprovar-testes", *files, "--por", "Ana"]) == 0
    assert main(["--projeto", p, "ciclo", "--sem-ia"]) == 0
    assert "por testes aprovados por pessoa (suíte não oficial)" in capsys.readouterr().out
    assert _last_coverage(app_python).origin_counts["aprovado_humano"] > 0

    assert main(["--projeto", p, "aprovar-suite", "--por", "Ana"]) == 0
    assert main(["--projeto", p, "ciclo", "--sem-ia", "--exigir-oficial"]) == 0
    assert "completamente cobertos por testes oficiais" in capsys.readouterr().out

    # mudou um teste: perde o selo e volta a ser experimental
    target = app_python / files[0]
    target.write_text(target.read_text("utf-8") + "\n# alterado\n", encoding="utf-8")
    assert main(["--projeto", p, "ciclo", "--sem-ia", "--exigir-oficial"]) == 1
    assert _last_coverage(app_python).suite == "experimental"


def test_aprovar_testes_recusa_arquivo_fora_dos_testes(app_python: Path) -> None:
    assert (
        main(["--projeto", str(app_python), "aprovar-testes", "app/__init__.py", "--por", "A"]) == 2
    )
    assert (
        main(["--projeto", str(app_python), "aprovar-testes", "nao/existe.py", "--por", "A"]) == 2
    )
    assert main(["--projeto", str(app_python), "aprovar-testes", "tests", "--por", " "]) == 2


def test_analisar_sem_execucao_diz_cobertura_nao_medida(app_python: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    main(["--projeto", str(app_python), "analisar", "--sem-ia"])
    assert (
        "Cobertura: não medida (nenhum teste executado nesta execução)" in capsys.readouterr().out
    )


def test_versao_mostra_build(capsys) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(SystemExit):
        main(["--version"])
    out = capsys.readouterr().out
    assert out.startswith(f"sdqe {__version__} (build ")


def test_iniciar_grava_bloco_de_aprovacao(tmp_path: Path) -> None:
    assert main(["--projeto", str(tmp_path), "iniciar", "--integracao", "python-pytest"]) == 0
    cfg = json.loads((tmp_path / "sdqe.json").read_text("utf-8"))
    assert cfg["approval"] == {"file": "sdqe-aprovacoes.json", "approvers": []}
    assert cfg["llm"] == {"model": "opus"}
