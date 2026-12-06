"""docs/indicadores-detalhe.md é gerado da tabela do núcleo e não pode divergir (M4.0)."""

import importlib.util
from pathlib import Path

from sdqe.indicadores import detalhe

ROOT = Path(__file__).resolve().parents[2]


def _gerador():
    spec = importlib.util.spec_from_file_location(
        "gerar_tabela_detalhe", ROOT / "scripts" / "gerar_tabela_detalhe.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_documento_em_dia_com_a_tabela():
    mod = _gerador()
    assert (ROOT / "docs" / "indicadores-detalhe.md").read_text(encoding="utf-8") == mod.render()


def test_todo_tipo_e_papel_tem_origem_documentada():
    mod = _gerador()
    for dtype, roles in detalhe.FIELDS.items():
        assert set(roles) == set(mod.ORIGEM[dtype][1]), dtype
    for names in detalhe.ENTRIES.values():
        assert set(names) <= set(mod.ENTRADAS)
