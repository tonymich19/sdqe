"""Pontuação determinística do benchmark comparativo (sem LLM como juiz).

Casamento um-para-um entre achados esperados (referência) e achados normalizados do
participante, por requisito e categoria. Toda métrica sai com numerador e denominador; sem
denominador, o valor é ``None`` (inconclusivo), nunca zero.
"""

from __future__ import annotations

import itertools
import re
import unicodedata
from collections import defaultdict
from typing import Any

from benchmark.comparativo import contrato


def _chave_cat(categoria: str, nivel: str) -> str:
    return contrato.GRUPO[categoria] if nivel == "grupo" else categoria


def casar(ref: dict[str, Any], pred: list[dict[str, Any]], *, nivel: str) -> dict[str, Any]:
    esperados = list(ref["achados"])
    semanticos = [p for p in pred if contrato.semantico(p["categoria"])]
    fora = len(pred) - len(semanticos)
    livres = list(range(len(esperados)))
    vp = 0
    casados: list[tuple[dict[str, Any], dict[str, Any]]] = []
    fp_cats: list[str] = []
    # Primeiro casa quem tem requisito igual; depois quem não informa requisito.
    ordem = sorted(semanticos, key=lambda p: p["requisito"] is None)
    for p in ordem:
        alvo = None
        for i in livres:
            e = esperados[i]
            if _chave_cat(e["categoria"], nivel) != _chave_cat(p["categoria"], nivel):
                continue
            if p["requisito"] is None or e["requisito"] is None or p["requisito"] == e["requisito"]:
                alvo = i
                break
        if alvo is None:
            fp_cats.append(p["categoria"])
        else:
            livres.remove(alvo)
            vp += 1
            casados.append((esperados[alvo], p))
    criticos = [e for e in esperados if e.get("severidade") == "critico"]
    return {
        "vp": vp,
        "fp": len(semanticos) - vp,
        "fn": len(livres),
        "fora_do_escopo": fora,
        "criticos_esperados": len(criticos),
        "criticos_encontrados": sum(1 for e, _ in casados if e.get("severidade") == "critico"),
        "vp_por_categoria": [e["categoria"] for e, _ in casados],
        "fn_por_categoria": [esperados[i]["categoria"] for i in livres],
        "fp_por_categoria": fp_cats,
    }


def _taxa(num: int, den: int) -> dict[str, Any]:
    return {"valor": (num / den) if den else None, "num": num, "den": den}


def metricas(
    *, vp: int, fp: int, fn: int, casos_sem_defeito: int, casos_sem_defeito_com_fp: int
) -> dict[str, Any]:
    p = _taxa(vp, vp + fp)
    r = _taxa(vp, vp + fn)
    if p["valor"] is None or r["valor"] is None or (p["valor"] + r["valor"]) == 0:
        f1: float | None = None if p["valor"] is None or r["valor"] is None else 0.0
    else:
        f1 = 2 * p["valor"] * r["valor"] / (p["valor"] + r["valor"])
    return {
        "precision": p,
        "recall": r,
        "f1": {"valor": f1},
        "taxa_fn": _taxa(fn, vp + fn),
        "taxa_fp_casos_validos": _taxa(casos_sem_defeito_com_fp, casos_sem_defeito),
    }


def _norm(texto: str) -> str:
    t = unicodedata.normalize("NFC", texto).lower()
    t = re.sub(r"[\"'“”‘’.,;:]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def evidencia_verificavel(ref: dict[str, Any], trecho: str | None) -> bool | None:
    if not trecho:
        return None
    return _norm(trecho) in _norm(ref["documento"])


def _chaves(run: list[dict[str, Any]]) -> set[tuple[str | None, str]]:
    return {(a["requisito"], a["categoria"]) for a in run if contrato.semantico(a["categoria"])}


def consistencia(execucoes: list[list[dict[str, Any]]]) -> float | None:
    """Média do índice de Jaccard entre pares de execuções do mesmo caso."""
    if len(execucoes) < 2:
        return None
    valores = []
    for a, b in itertools.combinations([_chaves(r) for r in execucoes], 2):
        uniao = a | b
        valores.append(1.0 if not uniao else len(a & b) / len(uniao))
    return sum(valores) / len(valores)


def decomposicao(esperadas: list[str], propostas: list[str] | None) -> dict[str, int] | None:
    """Obrigações esperadas encontradas (contenção de texto normalizado). None = não suportado."""
    if propostas is None:
        return None
    livres = [_norm(p) for p in propostas]
    encontradas = 0
    for e in esperadas:
        ne = _norm(e)
        for i, p in enumerate(livres):
            if ne in p or p in ne:
                encontradas += 1
                livres.pop(i)
                break
    return {"esperadas": len(esperadas), "encontradas": encontradas, "propostas": len(propostas)}


def agregar(casos: list[dict[str, Any]], *, nivel: str) -> dict[str, Any]:
    def bloco(sel: list[dict[str, Any]]) -> dict[str, Any]:
        vp = fp = fn = sem = sem_fp = crit_e = crit_ok = fora = 0
        for c in sel:
            r = casar(c["ref"], c["pred"], nivel=nivel)
            vp, fp, fn = vp + r["vp"], fp + r["fp"], fn + r["fn"]
            crit_e += r["criticos_esperados"]
            crit_ok += r["criticos_encontrados"]
            fora += r["fora_do_escopo"]
            if not c["ref"]["achados"]:
                sem += 1
                sem_fp += 1 if r["fp"] else 0
        m = metricas(vp=vp, fp=fp, fn=fn, casos_sem_defeito=sem, casos_sem_defeito_com_fp=sem_fp)
        m["recall_critico"] = _taxa(crit_ok, crit_e)
        m["casos"] = len(sel)
        m["fora_do_escopo"] = fora
        m["totais"] = {"vp": vp, "fp": fp, "fn": fn}
        return m

    por_cat: dict[str, dict[str, int]] = defaultdict(lambda: {"vp": 0, "fp": 0, "fn": 0})
    for c in casos:
        r = casar(c["ref"], c["pred"], nivel=nivel)
        for k, campo in (
            ("vp", "vp_por_categoria"),
            ("fp", "fp_por_categoria"),
            ("fn", "fn_por_categoria"),
        ):
            for cat in r[campo]:
                por_cat[cat][k] += 1
    return {
        "nivel": nivel,
        "adjudicados": bloco([c for c in casos if c["ref"]["adjudicado"]]),
        "todos_indicativo": bloco(casos),
        "por_categoria": dict(por_cat),
    }
