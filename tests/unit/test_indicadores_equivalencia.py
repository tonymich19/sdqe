"""CA-113 e CA-114 (M4.0): a projeção 1.0 do documento 1.1 é igual ao documento 1.0 congelado.

Os cenários em tests/fixtures/indicadores-1.0/ têm execuções gravadas e o documento que o código
do commit 92b7614 (indicators 1.0) calculou para elas (``gerar_esperado.py``).
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from sdqe.indicadores import canonical_json, verificar
from sdqe.indicadores.compat import projetar_1_0

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "tests" / "fixtures" / "indicadores-1.0"
_spec = importlib.util.spec_from_file_location("gerar_esperado", FIX / "gerar_esperado.py")
assert _spec
assert _spec.loader
gerar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gerar)

CENARIOS = [(root.name, modo) for root, modo in gerar.cenarios()]


@pytest.fixture
def copia(tmp_path: Path, request: pytest.FixtureRequest) -> Path:
    nome = request.param
    dst = tmp_path / nome
    shutil.copytree(FIX / nome, dst)
    return dst


def _diff(a: Any, b: Any, path: str = "") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}/{k}: só em {'1.1' if k in a else '1.0'}")
            else:
                out += _diff(a[k], b[k], f"{path}/{k}")
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [
            d for i, (x, y) in enumerate(zip(a, b, strict=True)) for d in _diff(x, y, f"{path}/{i}")
        ]
    return [] if a == b else [f"{path}: {a!r} != {b!r}"]


def test_ha_cenarios() -> None:
    assert len(CENARIOS) >= 5
    assert {n for n, _ in CENARIOS} >= {"demo-python", "demo-ts", "revisao-m1"}


@pytest.mark.parametrize(("nome", "modo"), CENARIOS)
def test_ca_113_projecao_igual_ao_1_0(nome: str, modo: str, tmp_path: Path) -> None:
    root = tmp_path / nome
    shutil.copytree(FIX / nome, root)
    doc = json.loads(canonical_json(gerar.calcular(root, modo)))
    assert doc["schema_version"] == "1.1"
    assert verificar(doc, root) == []
    esperado = json.loads((root / f"esperado-1.0-{modo}.json").read_text(encoding="utf-8"))
    assert _diff(projetar_1_0(doc), esperado) == []


@pytest.mark.parametrize(("nome", "modo"), CENARIOS)
def test_ca_114_documento_1_0_verifica(nome: str, modo: str, tmp_path: Path) -> None:
    root = tmp_path / nome
    shutil.copytree(FIX / nome, root)
    esperado = json.loads((root / f"esperado-1.0-{modo}.json").read_text(encoding="utf-8"))
    assert verificar(esperado, root) == []
