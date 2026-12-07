"""Pontua uma pasta de saída do ``rodar_llm`` (sem chamar IA, sem LLM juiz).

Uso: python -m benchmark.comparativo.pontuar_llm --entrada <pasta de saída> --saida <pasta>
Grava resultados.json e por-caso.csv. Respostas não normalizáveis são contadas à parte e
listadas para normalização manual; não entram como "nenhum achado".
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from benchmark.comparativo import adaptadores, contrato, pontuar, referencia

RAIZ = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--golden", type=Path, default=RAIZ / "golden" / "semantica-v2.json")
    ap.add_argument(
        "--renormalizar",
        action="store_true",
        help="reaplica os adaptadores atuais à saída bruta guardada (sem chamar IA)",
    )
    a = ap.parse_args(argv)
    refs = {
        c["id"]: referencia.de_caso_golden(c)
        for c in json.loads(a.golden.read_text("utf-8"))["cases"]
    }
    regs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for arq in sorted((a.entrada / "bruto").glob("*/*.json")):
        r = json.loads(arq.read_text("utf-8"))
        if a.renormalizar:
            r = renormalizar(r)
        regs[r["participante"]].append(r)

    linhas: list[dict[str, Any]] = []
    out: dict[str, Any] = {}
    for p, rs in sorted(regs.items()):
        validos = [r for r in rs if r["normalizado"] is not None]
        casos = [{"ref": refs[r["caso"]], "pred": r["normalizado"]} for r in validos]
        por_caso: dict[str, list[list[dict[str, Any]]]] = defaultdict(list)
        for r in validos:
            por_caso[r["caso"]].append(r["normalizado"])
        cons = [c for c in (pontuar.consistencia(v) for v in por_caso.values()) if c is not None]
        trechos = [
            pontuar.evidencia_verificavel(refs[r["caso"]], ach.get("trecho"))
            for r in validos
            for ach in r["normalizado"]
        ]
        trechos_v = [t for t in trechos if t is not None]
        dec = [
            d
            for r in validos
            if (
                d := pontuar.decomposicao(
                    refs[r["caso"]]["obrigacoes"],
                    obrigacoes_do_registro(r),
                )
            )
            is not None
        ]
        custo = [sum(c.get("custo_usd") or 0.0 for c in r["chamadas"]) for r in rs]
        tokens = [_tokens(r["chamadas"]) for r in rs]
        diag: dict[str, int] = defaultdict(int)
        for r in rs:
            for k, v in (r.get("diagnosticos") or {}).items():
                diag[k] += v
        out[p] = {
            "normalizacao": contrato.NORMALIZACAO_VERSAO if a.renormalizar else "1.0",
            "execucoes": len(rs),
            "diagnosticos_internos": dict(diag) or None,
            "nao_normalizaveis": [
                f"{r['caso']}_r{r['execucao']}" for r in rs if r["normalizado"] is None
            ],
            "estrito": pontuar.agregar(casos, nivel="estrito") if casos else None,
            "grupo": pontuar.agregar(casos, nivel="grupo") if casos else None,
            "consistencia_media": mean(cons) if cons else None,
            "evidencia_literal": {"num": sum(trechos_v), "den": len(trechos_v)},
            "decomposicao": {
                "esperadas": sum(d["esperadas"] for d in dec),
                "encontradas": sum(d["encontradas"] for d in dec),
                "propostas": sum(d["propostas"] for d in dec),
            }
            if dec
            else None,
            "tempo_medio_s": mean(r["duracao_s"] for r in rs),
            "custo_total_usd": round(sum(custo), 4),
            "custo_medio_usd": round(mean(custo), 4),
            "tokens_medios": {k: mean(t[k] for t in tokens) for k in tokens[0]} if tokens else None,
        }
        for r in rs:
            res = (
                pontuar.casar(refs[r["caso"]], r["normalizado"], nivel="estrito")
                if r["normalizado"] is not None
                else None
            )
            linhas.append(
                {
                    "participante": p,
                    "caso": r["caso"],
                    "execucao": r["execucao"],
                    "adjudicado": refs[r["caso"]]["adjudicado"],
                    "normalizavel": res is not None,
                    "vp": res["vp"] if res else "",
                    "fp": res["fp"] if res else "",
                    "fn": res["fn"] if res else "",
                    "fora_do_escopo": res["fora_do_escopo"] if res else "",
                    "custo_usd": sum(c.get("custo_usd") or 0.0 for c in r["chamadas"]),
                    "duracao_s": r["duracao_s"],
                }
            )
    a.saida.mkdir(parents=True, exist_ok=True)
    (a.saida / "resultados.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8"
    )
    if linhas:
        with (a.saida / "por-caso.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0]))
            w.writeheader()
            w.writerows(linhas)
    for p, v in out.items():
        ad = v["estrito"]["adjudicados"] if v["estrito"] else {}
        print(
            p,
            "P",
            ad.get("precision"),
            "R",
            ad.get("recall"),
            "custo",
            v["custo_total_usd"],
            "nao_norm",
            len(v["nao_normalizaveis"]),
        )
    return 0


def renormalizar(r: dict[str, Any]) -> dict[str, Any]:
    """Refaz a normalização de um registro a partir da saída bruta guardada (sem IA)."""
    r = dict(r)
    bruto = r.get("bruto")
    if r["participante"] == "sdqe":
        rel = bruto if isinstance(bruto, dict) else None
        r["normalizado"] = adaptadores.de_sdqe_dict(rel) if rel is not None else None
        r["diagnosticos"] = adaptadores.diagnosticos_sdqe_dict(rel) if rel is not None else None
        r["obrigacoes"] = adaptadores.obrigacoes_sdqe_dict(rel) if rel is not None else None
    else:
        txt = bruto if isinstance(bruto, str) else None
        r["normalizado"] = (
            adaptadores.de_resposta_llm(r["participante"], txt) if txt is not None else None
        )
    return r


def obrigacoes_do_registro(r: dict[str, Any]) -> list[str] | None:
    """Obrigações do registro (SDQE) ou, na falta, as declaradas nos achados."""
    if r.get("obrigacoes") is not None:
        return list(r["obrigacoes"])
    achados = r.get("normalizado") or []
    obs = [o for a in achados if a.get("obrigacoes") is not None for o in a["obrigacoes"]]
    return obs or None


def _tokens(chamadas: list[dict[str, Any]]) -> dict[str, int]:
    t = {"entrada": 0, "saida": 0, "cache_leitura": 0, "cache_criacao": 0}
    for c in chamadas:
        for u in (c.get("modelos") or {}).values():
            t["entrada"] += u.get("input_tokens", 0)
            t["saida"] += u.get("output_tokens", 0)
            t["cache_leitura"] += u.get("cache_read_tokens", 0)
            t["cache_criacao"] += u.get("cache_creation_tokens", 0)
    return t


if __name__ == "__main__":
    raise SystemExit(main())
