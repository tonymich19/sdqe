"""Referência de achados (no contrato neutro) derivada do Golden v2.

Derivação mecânica e auditável: categoria pelo mapa do SDQE em ``contrato``, severidade
Critical/Warning/Info -> critico/medio/baixo, requisito só quando o campo ``about`` cita
exatamente um identificador (CA-nnn, RF-nnn...). Nada é acrescentado à expectativa do Golden.
Casos sem aprovação humana saem marcados ``adjudicado=False`` (só indicativos).
"""

from __future__ import annotations

import re
from typing import Any

from benchmark.comparativo import contrato

_ID = re.compile(r"\b(?:CA|RF|RN|REQ|AC|FR)-\d+\b")


def _requisito(about: str | None) -> str | None:
    ids = set(_ID.findall(about or ""))
    return ids.pop() if len(ids) == 1 else None


def de_caso_golden(caso: dict[str, Any]) -> dict[str, Any]:
    exp = caso.get("expected", {})
    achados = [
        {
            "requisito": _requisito(f.get("about")),
            "categoria": contrato.normalizar_categoria("sdqe", f["category"]),
            "categoria_original": f["category"],
            "severidade": contrato.normalizar_severidade("sdqe", f.get("severity")),
            "sobre": f.get("about"),
        }
        for f in exp.get("findings", [])
    ]
    return {
        "caso": caso["id"],
        "split": caso.get("split"),
        "categoria_caso": caso.get("category"),
        "tipo_documento": caso["input"].get("document_type"),
        "adjudicado": caso.get("approval", {}).get("state") == "aprovado",
        "documento": caso["input"]["document"],
        "fontes": caso["input"].get("sources", []),
        "achados": achados,
        "obrigacoes": [o["excerpt"] for o in exp.get("obligations", []) if "excerpt" in o],
    }
