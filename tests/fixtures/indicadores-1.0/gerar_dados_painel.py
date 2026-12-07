"""Grava em frontend/testes/dados/ o documento 1.1 de cada demo congelada e a projeção 1.0 dele.

Uso: python tests/fixtures/indicadores-1.0/gerar_dados_painel.py (com o núcleo atual instalado).
O painel usa os dois para conferir que o Overview é o mesmo com 1.0 e 1.1 (CA-145 do M4.0).
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from gerar_esperado import calcular  # noqa: E402

from sdqe.indicadores import canonical_json, verificar  # noqa: E402
from sdqe.indicadores.compat import projetar_1_0  # noqa: E402

DEST = HERE.parents[2] / "frontend" / "testes" / "dados"


def main() -> int:
    for nome in ("demo-python", "demo-ts"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / nome
            shutil.copytree(HERE / nome, root)
            doc = json.loads(canonical_json(calcular(root, "projeto")))
            assert verificar(doc, root) == [], nome
        (DEST / f"{nome}-1.1.json").write_text(canonical_json(doc), encoding="utf-8")
        (DEST / f"{nome}-1.1-projecao-1.0.json").write_text(
            canonical_json(projetar_1_0(doc)), encoding="utf-8"
        )
        print(nome, len(json.dumps(doc)), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
