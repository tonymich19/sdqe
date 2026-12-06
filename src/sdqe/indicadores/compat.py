"""Projeção 1.0 de um documento indicators 1.1 (RF-010 do M4.0).

A projeção tira tudo o que a 1.1 acrescentou e devolve o documento que a 1.0 gravaria para as
mesmas execuções. Serve para provar que a 1.1 não muda o significado dos indicadores (CA-113)
e para listar as diferenças aditivas esperadas.
"""

from __future__ import annotations

import copy
from typing import Any

from sdqe.indicadores.documento import collect_refs

NEW_COUNTS = ("critical", "warning", "info", "critical_problems")
NEW_INDICATOR_FIELDS = ("breakdown", "gate_context")
NEW_DOC_FIELDS = ("glossary", "change_impact")


def projetar_1_0(data: dict[str, Any]) -> dict[str, Any]:
    doc = copy.deepcopy(data)
    if doc.get("schema_version") == "1.0":
        return doc
    doc["schema_version"] = "1.0"
    for key in NEW_DOC_FIELDS:
        doc.pop(key, None)
    for name, ind in doc["indicators"].items():
        for key in NEW_INDICATOR_FIELDS:
            ind.pop(key, None)
        for key in NEW_COUNTS:
            if name == "specification_quality":
                ind.get("counts", {}).pop(key, None)
        items = ind.get("items") or []
        if name == "specification_quality":
            items = [
                i for i in items if not (i["kind"] == "criterio" and i["state"] == "bloqueado")
            ]
        for it in items:
            it.pop("detail", None)
        ind["items"] = items
    for r in doc["runs"]:
        r.pop("quality_gate_status", None)
    cited = collect_refs(doc["indicators"])
    doc["evidence"] = [{**e, "excerpt": None} for e in doc["evidence"] if e["id"] in cited]
    arts = {e["artifact"] for e in doc["evidence"]}
    for ind in doc["indicators"].values():
        src = ind.get("source") or {}
        arts |= set(src.get("artifacts") or [])
        arts |= {c["artifact"] for c in src.get("complementary") or []}
    doc["artifacts"] = [a for a in doc["artifacts"] if a["id"] in arts]
    run_ids = {a["run_id"] for a in doc["artifacts"]}
    doc["runs"] = [r for r in doc["runs"] if r["run_id"] in run_ids]
    doc["as_of"] = max((r["finished_at"] or "" for r in doc["runs"]), default=None) or None
    return doc


def diferencas_aditivas(data: dict[str, Any]) -> dict[str, int]:
    """Contagem das diferenças entre o documento 1.1 e a sua projeção 1.0 (entrega do M4.0)."""
    proj = projetar_1_0(data)
    inds = data["indicators"].values()
    return {
        "itens_com_detail": sum(1 for i in inds for it in i.get("items") or [] if "detail" in it),
        "itens_bloqueados": len(data["indicators"]["specification_quality"].get("items") or [])
        - len(proj["indicators"]["specification_quality"]["items"]),
        "evidencias_novas": len(data["evidence"]) - len(proj["evidence"]),
        "evidencias_com_excerpt": sum(1 for e in data["evidence"] if e.get("excerpt")),
        "artefatos_novos": len(data["artifacts"]) - len(proj["artifacts"]),
        "execucoes_novas": len(data["runs"]) - len(proj["runs"]),
    }
