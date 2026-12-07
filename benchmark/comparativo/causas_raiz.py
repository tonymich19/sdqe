"""Causas-raiz das divergências da baseline do SDQE com IA (sem IA, sem LLM juiz).

Uso: python -m benchmark.comparativo.causas_raiz [--entrada <pasta>] [--saida arq.json]

Para cada execução reprovada no Golden v2, cruza os campos divergentes com sinais objetivos
do relatório bruto e marca as famílias de causa (F1..F8, definidas em CAUSAS-RAIZ.md). Uma
execução pode ter mais de uma família; a atribuição de origem (prompt, IA, decomposição,
regra, normalização, contrato, revisão) é feita no documento, por família.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from sdqe import golden_v2
from sdqe.contracts.models import AnalysisReport
from sdqe.spec.parser import parse_text

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
PADRAO = AQUI / "resultados" / "2026-12-07-ia-baseline-sdqe"
_ENTRE_ASPAS = re.compile(r"[\"“][^\"”]*[\"”]")


def familias(
    rel: dict[str, Any], texto_criterios: dict[str, str], parcial_virou_total: bool = False
) -> set[str]:
    out: set[str] = set()
    probs = rel.get("semantic_problems", [])
    obs = rel.get("obligations", [])
    for p in probs:
        msg = p.get("message") or ""
        if p["code"] == "classificacao_incoerente" and "informação ausente" in msg:
            out.add("F1_missing_info_rebaixa")
        if p["code"] == "divergencia_revisor":
            if "decisão do critério" in msg or "OB-" in msg:
                out.add("F2b_revisor_decisao_diferente")
            if "obrigações diferentes" in msg:
                out.add("F2a_revisor_recorte_diferente")
        if p["code"] == "marcador_logico_perdido":
            marcas = [m.strip() for m in msg.split(":", 1)[-1].split(",")]
            txt = texto_criterios.get(p.get("criterion_id") or "", "")
            citados = " ".join(_ENTRE_ASPAS.findall(txt)).lower()
            if any(m.lower() in citados for m in marcas):
                out.add("F3_marcador_dentro_de_aspas")
            else:
                out.add("F4_parte_sem_obrigacao")
        if p["code"] in {"parte_material_sem_obrigacao", "obrigacao_sem_resultado"}:
            out.add("F4_parte_sem_obrigacao")
    fronteira = {
        a["location"].get("criterion_id")
        for a in rel.get("alerts", [])
        if a["code"] == "FRONTEIRA_ABERTA"
    }
    if parcial_virou_total and any(
        o["criterion_id"] in fronteira and not o["implicit"] and o["testability"] == "total"
        for o in obs
    ):
        out.add("F5_fronteira_nao_reduz_explicita")
    return out


def avaliar(entrada: Path) -> dict[str, Any]:
    gf = golden_v2.load(RAIZ / "golden" / "semantica-v2.json")
    casos = {c.id: c for c in gf.cases}
    linhas = []
    cont: Counter[str] = Counter()
    for arq in sorted((entrada / "bruto" / "sdqe").glob("*.json")):
        r = json.loads(arq.read_text("utf-8"))
        caso = casos[r["caso"]]
        rep = AnalysisReport.model_validate(r["bruto"])
        div = [c for c in golden_v2.compare(caso, rep) if c.required and c.status == "divergente"]
        if not div:
            continue
        crit_txt = _criterios(caso.input["document"])
        parcial_virou_total = any(
            c.field == "testability" and c.expected == "parcial" and c.actual == "total"
            for c in div
        )
        fam = familias(r["bruto"], crit_txt, parcial_virou_total)
        campos = sorted({c.field.split(":")[0] for c in div})
        if "critical_inesperado" in campos:
            fam.add("F6_critical_inesperado")
        if not fam:
            fam.add("F0_sem_sinal_objetivo")
        cont.update(fam)
        linhas.append(
            {
                "caso": r["caso"],
                "execucao": r["execucao"],
                "aprovado": caso.approval.state == "aprovado",
                "campos": campos,
                "familias": sorted(fam),
            }
        )
    return {"execucoes_reprovadas": len(linhas), "por_familia": dict(cont), "linhas": linhas}


def _criterios(documento: str) -> dict[str, str]:
    doc = parse_text(documento).document
    return {c.id: c.text for _, c in doc.all_criteria()}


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
