"""REQ-05 (SEM-007, SEM-012): registro explícito de fontes, com hash e autoridade."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from sdqe.intake.fontes import SourceDecl, SourceError, SourceRegistry, register_sources


def _decl(**kw: str) -> SourceDecl:
    base = {
        "id": "spec",
        "path": "docs/spec.md",
        "type": "functional_spec",
        "purpose": "comportamento esperado",
        "authority": "define_comportamento",
    }
    base.update(kw)
    return SourceDecl.model_validate(base)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "spec.md").write_text("- CA-001: o status deve ser X.\n", "utf-8")
    (tmp_path / "docs" / "glossario.md").write_text(
        "Cliente premium: cliente com 5 pedidos pagos.\n", "utf-8"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("x = 1\n", "utf-8")
    return tmp_path


def test_registro_tem_id_tipo_hash_finalidade_e_autoridade(root: Path) -> None:
    reg = register_sources(root, [_decl()])
    src = reg.get("spec")
    assert src is not None
    data = (root / "docs" / "spec.md").read_bytes()
    assert src.sha256 == hashlib.sha256(data).hexdigest()
    assert src.type == "functional_spec"
    assert src.purpose
    assert src.authority == "define_comportamento"


def test_fonte_sem_registro_nao_e_usada(root: Path) -> None:
    reg = register_sources(root, [_decl()])
    assert reg.get("glossario") is None
    with pytest.raises(SourceError, match="não registrada"):
        reg.require("glossario")
    with pytest.raises(ValueError, match="purpose"):
        SourceDecl.model_validate({"id": "g", "path": "docs/glossario.md", "type": "glossary"})


@pytest.mark.parametrize(
    "path",
    ["https://exemplo.com/spec.md", "../fora.md", "/etc/passwd", "docs/nao-existe.md"],
)
def test_fonte_externa_recusada(root: Path, path: str) -> None:
    with pytest.raises(SourceError):
        register_sources(root, [_decl(path=path)])


def test_link_simbolico_recusado(root: Path) -> None:
    (root / "docs" / "atalho.md").symlink_to(root / "docs" / "spec.md")
    with pytest.raises(SourceError, match="link simbólico"):
        register_sources(root, [_decl(path="docs/atalho.md")])


def test_implementacao_so_com_autoridade_localizacao(root: Path) -> None:
    impl = _decl(id="app", path="src/app.py", type="implementation", authority="esclarece")
    with pytest.raises(SourceError, match="localizacao"):
        register_sources(root, [_decl(), impl])
    ok = _decl(id="app", path="src/app.py", type="implementation", authority="localizacao")
    reg = register_sources(root, [_decl(), ok])
    assert reg.can_define_expected("app") is False
    assert reg.can_define_expected("spec") is True


def test_uma_so_fonte_define_comportamento(root: Path) -> None:
    outra = _decl(id="glossario", path="docs/glossario.md", type="glossary")
    with pytest.raises(SourceError, match="define_comportamento"):
        register_sources(root, [_decl(), outra])


def test_ids_repetidos_recusados(root: Path) -> None:
    g = _decl(path="docs/glossario.md", type="glossary", authority="contexto")
    with pytest.raises(SourceError, match="repetido"):
        register_sources(root, [_decl(), g])


def test_autoridade_padrao_contexto_nao_esclarece(root: Path) -> None:
    g = SourceDecl.model_validate(
        {"id": "g", "path": "docs/glossario.md", "type": "glossary", "purpose": "termos"}
    )
    assert g.authority == "contexto"
    reg = register_sources(root, [_decl(), g])
    assert reg.can_clarify("g") is False
    assert isinstance(reg, SourceRegistry)


def test_trecho_conferido_na_fonte(root: Path) -> None:
    g = _decl(id="g", path="docs/glossario.md", type="glossary", authority="esclarece")
    reg = register_sources(root, [_decl(), g])
    assert reg.find_excerpt("g", "cliente com 5 pedidos  pagos") == 1  # espaços normalizados
    assert reg.find_excerpt("g", "cliente com 10 pedidos") is None
    assert reg.find_excerpt("inexistente", "x") is None
