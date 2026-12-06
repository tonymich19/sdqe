"""CA-146 (M4.0) em escala reduzida: o cenário de volume gera documento válido e verificável."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from sdqe.indicadores import calcular, canonical_json, verificar

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("volume", ROOT / "scripts" / "volume_indicadores.py")
assert _spec
assert _spec.loader
volume = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(volume)


def test_ca_146_volume_reduzido(tmp_path: Path) -> None:
    volume.montar(tmp_path, 0.05)
    text = canonical_json(calcular(tmp_path, reference=volume.files_inputs()))
    assert "\n " not in text  # D-M40-06: compacto
    data = json.loads(text)
    assert verificar(data, tmp_path) == []
    # escala 0,05 ≈ 5% do cenário: proporcionalmente bem abaixo do limite de 20 MB
    assert len(text.encode()) * 20 < volume.LIMITE
