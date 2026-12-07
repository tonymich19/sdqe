"""Tabela do piloto: participantes LLM × SDQE (1ª execução) nos mesmos casos, sem IA.

Uso:
    python -m benchmark.comparativo.resumir_piloto [--normalizacao 1.0|1.1] [--saida arq.json]

Com 1.0 usa o ``normalizado`` gravado na hora da execução; com 1.1 reaplica os adaptadores
atuais à saída bruta (desvio D-02). O piloto é pequeno (5 casos, 1 execução, 1 caso válido):
a tabela descreve, não ordena participantes (BENCHMARK-PROTOCOL.md, seção 11).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any

from benchmark.comparativo import pontuar, pontuar_llm, referencia

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
PILOTO = AQUI / "resultados" / "2026-12-07-ia-piloto"
BASELINE = AQUI / "resultados" / "2026-12-07-ia-baseline-sdqe"


def _registros(pasta: Path, casos: set[str] | None, execucao: int | None) -> list[dict[str, Any]]:
    out = []
    for arq in sorted((pasta / "bruto").glob("*/*.json")):
        r = json.loads(arq.read_text("utf-8"))
        if casos is not None and r["caso"] not in casos:
            continue
        if execucao is not None and r["execucao"] != execucao:
            continue
        out.append(r)
    return out


def resumo(normalizacao: str) -> dict[str, Any]:
    golden = json.loads((RAIZ / "golden" / "semantica-v2.json").read_text("utf-8"))
    refs = {c["id"]: referencia.de_caso_golden(c) for c in golden["cases"]}
    piloto = _registros(PILOTO, None, None)
    casos = {r["caso"] for r in piloto}
    regs = piloto + _registros(BASELINE, casos, 1)
    if normalizacao == "1.1":
        regs = [pontuar_llm.renormalizar(r) for r in regs]
    por_part: dict[str, list[dict[str, Any]]] = {}
    for r in regs:
        por_part.setdefault(r["participante"], []).append(r)
    tabela: dict[str, Any] = {}
    for p, rs in sorted(por_part.items()):
        lin: dict[str, Any] = {"casos": len(rs)}
        for nivel in ("estrito", "grupo"):
            vp = esp = crit_e = crit_a = 0
            for r in rs:
                c = pontuar.casar(refs[r["caso"]], r["normalizado"] or [], nivel=nivel)
                vp += c["vp"]
                esp += c["vp"] + c["fn"]
                crit_e += c["criticos_esperados"]
                crit_a += c["criticos_encontrados"]
            lin[f"recall_{nivel}"] = f"{vp}/{esp}"
            lin[f"criticos_{nivel}"] = f"{crit_a}/{crit_e}"
        achados = [a for r in rs for a in (r["normalizado"] or [])]
        lin["achados_por_caso"] = round(len(achados) / len(rs), 1)
        lin["categoria_outro"] = sum(1 for a in achados if a["categoria"] == "outro")
        lin["severidade_desconhecida"] = sum(
            1 for a in achados if a["severidade_normalizada"] is None
        )
        validos = [r for r in rs if not refs[r["caso"]]["achados"]]
        lin["alto_ou_critico_em_spec_valida"] = sum(
            1
            for r in validos
            for a in (r["normalizado"] or [])
            if a["severidade_normalizada"] in ("critico", "alto")
            and a["categoria"] not in ("estrutura",)
        )
        ev = [
            v
            for r in rs
            for a in (r["normalizado"] or [])
            if (v := pontuar.evidencia_verificavel(refs[r["caso"]], a.get("trecho"))) is not None
        ]
        lin["evidencia_literal"] = f"{sum(ev)}/{len(ev)}"
        dec = [
            d
            for r in rs
            if (
                d := pontuar.decomposicao(
                    refs[r["caso"]]["obrigacoes"], pontuar_llm.obrigacoes_do_registro(r)
                )
            )
            is not None
        ]
        lin["casos_com_obrigacoes"] = f"{len(dec)}/{len(rs)}"
        lin["obrigacoes_encontradas"] = (
            f"{sum(d['encontradas'] for d in dec)}/{sum(d['esperadas'] for d in dec)}"
            if dec
            else None
        )
        lin["tempo_medio_s"] = round(mean(r["duracao_s"] for r in rs), 1)
        lin["custo_medio_usd"] = round(
            mean(sum(c.get("custo_usd") or 0.0 for c in r["chamadas"]) for r in rs), 3
        )
        tabela[p] = lin
    return {"normalizacao": normalizacao, "casos": sorted(casos), "participantes": tabela}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--normalizacao", choices=("1.0", "1.1"), default="1.1")
    ap.add_argument("--saida", type=Path)
    a = ap.parse_args(argv)
    res = resumo(a.normalizacao)
    texto = json.dumps(res, ensure_ascii=False, indent=1)
    if a.saida:
        a.saida.write_text(texto + "\n", "utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
