"""Regressões da revisão de segurança de 04/12/2026."""

from __future__ import annotations

from pathlib import Path

import pytest

from sdqe.project import iter_files


def test_links_simbolicos_ficam_fora_da_lista_de_arquivos(tmp_path: Path) -> None:
    root = tmp_path / "app"
    (root / "src").mkdir(parents=True)
    (root / "src" / "ok.py").write_text("x = 1\n", encoding="utf-8")
    secret = tmp_path / "fora.txt"
    secret.write_text("segredo\n", encoding="utf-8")
    try:
        (root / "src" / "link.py").symlink_to(secret)
        (root / "src" / "pasta").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("sistema sem links simbólicos")
    files = [f.relative_to(root).as_posix() for f in iter_files(root / "src", root)]
    assert files == ["src/ok.py"]
    assert iter_files(root / "src" / "link.py", root) == []


def test_alteracao_nao_sai_da_copia_isolada(tmp_path: Path) -> None:
    from sdqe.contracts.spec_mutation import CodeEdit
    from sdqe.mutation.spec_engine import _apply

    copy = tmp_path / "copia"
    copy.mkdir()
    fora = tmp_path / "fora.py"
    fora.write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="fora da cópia"):
        _apply(copy, [CodeEdit(file="../fora.py", old="x = 1", new="x = 2")])
    (copy / "link.py").symlink_to(fora)
    with pytest.raises(ValueError, match="fora da cópia"):
        _apply(copy, [CodeEdit(file="link.py", old="x = 1", new="x = 2")])
    assert fora.read_text(encoding="utf-8") == "x = 1\n"
