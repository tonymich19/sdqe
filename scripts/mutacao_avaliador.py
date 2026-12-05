"""Mutation testing do avaliador do Golden v2: tabela para a evidência (AC-236..238).

Uso: python scripts/mutacao_avaliador.py [--comparar-com <commit>]

Com --comparar-com, roda as mesmas mutações no ``golden_v2.py`` daquele commit (o avaliador
antigo), com a fixture sem os campos que ele não conhece, para mostrar o que ele deixava
passar.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from sdqe import golden_mutacao as gm

NEW_FIELDS_EXPECTED = ("criteria", "operational")
NEW_FIELDS_OBLIGATION = ("evidence_sources",)


def _old_module(rev: str) -> Any:
    src = subprocess.run(
        ["git", "show", f"{rev}:src/sdqe/golden_v2.py"], capture_output=True, text=True, check=True
    ).stdout
    tmp = Path(tempfile.mkdtemp()) / "golden_v2_antigo.py"
    tmp.write_text(src, "utf-8")
    spec = importlib.util.spec_from_file_location("golden_v2_antigo", tmp)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["golden_v2_antigo"] = mod
    spec.loader.exec_module(mod)
    return mod


def _old_results(rev: str) -> tuple[bool, dict[str, bool]]:
    mod = _old_module(rev)
    case_data = copy.deepcopy(gm.BASE_CASE)
    for k in NEW_FIELDS_EXPECTED:
        case_data["expected"].pop(k, None)
    for ob in case_data["expected"]["obligations"]:
        for k in NEW_FIELDS_OBLIGATION:
            ob.pop(k, None)
    case = mod.Case.model_validate(case_data)
    base_ok = all(c.ok for c in mod.compare(case, gm.base_report()))
    return base_ok, {
        mid: not all(c.ok for c in mod.compare(case, fn(gm.base_report())))
        for mid, _, fn in gm.MUTATIONS
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--comparar-com")
    args = ap.parse_args()
    base_ok, results = gm.run_mutations()
    old_base, old = _old_results(args.comparar_com) if args.comparar_com else (None, {})
    head = "| Mutação | Descrição | Avaliador atual | Campos que reprovaram |"
    sep = "| --- | --- | --- | --- |"
    if args.comparar_com:
        head += f" Avaliador em {args.comparar_com[:7]} |"
        sep += " --- |"
    print(f"Base aprovada pelo avaliador atual: {'sim' if base_ok else 'NÃO'}")
    if old_base is not None:
        print(
            f"Base aprovada pelo avaliador {args.comparar_com[:7]}: {'sim' if old_base else 'NÃO'}"
        )
    print(head)
    print(sep)
    for r in results:
        row = (
            f"| {r.id} | {r.description} | {'detectada' if r.detected else 'NÃO detectada'} | "
            f"{', '.join(r.fields) or '-'} |"
        )
        if args.comparar_com:
            row += f" {'detectada' if old[r.id] else 'NÃO detectada'} |"
        print(row)
    found = sum(r.detected for r in results)
    print(f"\nAvaliador atual: {found}/{len(results)} mutações materiais detectadas")
    if old:
        print(f"Avaliador {args.comparar_com[:7]}: {sum(old.values())}/{len(old)}")
        if not old_base:
            print(
                "Atenção: o avaliador antigo reprova a própria base; as detecções dele não "
                "medem nada (ex.: DEF-RUN-003)."
            )
    return 0 if base_ok and found == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
