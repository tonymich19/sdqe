"""Golden v2 (pass/fail por campo) sobre os relatórios brutos da baseline do SDQE, sem IA.

Uso: python -m benchmark.comparativo.golden_baseline [--entrada <pasta>] [--saida arq.json]

Reaplica ``golden_v2.compare``/``outcome_of`` do commit em uso a cada relatório guardado em
``bruto/sdqe``. Não chama IA e não altera o analisador.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from sdqe import golden_v2
from sdqe.contracts.models import AnalysisReport

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
PADRAO = AQUI / "resultados" / "2026-12-07-ia-baseline-sdqe"


def avaliar(entrada: Path) -> dict[str, Any]:
    gf = golden_v2.load(RAIZ / "golden" / "semantica-v2.json")
    casos = {c.id: c for c in gf.cases}
    por_exec: dict[int, Counter[str]] = defaultdict(Counter)
    oficial: dict[int, Counter[str]] = defaultdict(Counter)
    por_caso: dict[str, dict[int, str]] = defaultdict(dict)
    divergentes: Counter[str] = Counter()
    for arq in sorted((entrada / "bruto" / "sdqe").glob("*.json")):
        r = json.loads(arq.read_text("utf-8"))
        caso = casos[r["caso"]]
        if r["bruto"] is None:
            res = "nao_avaliado"
        else:
            checks = golden_v2.compare(caso, AnalysisReport.model_validate(r["bruto"]))
            res = golden_v2.outcome_of(checks)
            divergentes.update(c.field for c in checks if c.required and c.status == "divergente")
        por_exec[r["execucao"]][res] += 1
        if caso.approval.state == "aprovado":
            oficial[r["execucao"]][res] += 1
        por_caso[caso.id][r["execucao"]] = res
    return {
        "por_execucao": {n: dict(c) for n, c in sorted(por_exec.items())},
        "oficial_aprovados": {n: dict(c) for n, c in sorted(oficial.items())},
        "campos_divergentes": dict(divergentes.most_common()),
        "aprovados_por_caso": {
            k: "".join(v[n][0].upper() for n in sorted(v))
            for k, v in sorted(por_caso.items())
            if casos[k].approval.state == "aprovado"
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", type=Path, default=PADRAO)
    ap.add_argument("--saida", type=Path)
    a = ap.parse_args(argv)
    texto = json.dumps(avaliar(a.entrada), ensure_ascii=False, indent=1)
    if a.saida:
        a.saida.write_text(texto + "\n", "utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
