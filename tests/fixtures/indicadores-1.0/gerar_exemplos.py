"""Grava em docs/dashboard/m4/m4.0/exemplos/ o indicators 1.1 real de cada cenário congelado.

Uso: python tests/fixtures/indicadores-1.0/gerar_exemplos.py
Cada documento é conferido com ``verificar`` antes de ser gravado. A saída é indentada só para
leitura humana; o ``sdqe indicadores`` grava a forma compacta (D-M40-06).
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

DEST = HERE.parents[2] / "docs" / "dashboard" / "m4" / "m4.0" / "exemplos"


def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    for nome in ("demo-python", "demo-ts", "revisao-m1"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / nome
            shutil.copytree(HERE / nome, root)
            modo = "projeto" if (root / "sdqe.json").is_file() else "execucao_base"
            doc = json.loads(canonical_json(calcular(root, modo)))
            assert verificar(doc, root) == [], nome
        out = DEST / f"{nome}-indicators-1.1.json"
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(out.name, out.stat().st_size, "bytes", "glossário:", doc.get("glossary"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
