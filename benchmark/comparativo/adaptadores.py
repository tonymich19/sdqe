"""Adaptadores isolados: convertem a saída original de cada participante no contrato comum.

Cada adaptador só traduz; não reescreve prompts nem corrige a ferramenta. A saída bruta é
guardada pelo executor, ao lado da normalizada.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from benchmark.comparativo import contrato

_ID = re.compile(r"\b(?:CA|RF|RN|REQ|AC|FR)-\d+\b")


def _req(*textos: str | None) -> str | None:
    ids = {m for t in textos if t for m in _ID.findall(t)}
    return ids.pop() if len(ids) == 1 else None


# ------------------------------------------------- spec-auditor (lint determinístico)


def rodar_lint(script: Path, spec: Path) -> tuple[int, str, str]:
    """Roda o lint fixado (stdlib, só lê o arquivo) com ``python -I`` fora do diretório dele."""
    proc = subprocess.run(  # caminho fixado e revisado (LICENSE-REVIEW.md)
        [sys.executable, "-I", str(script), str(spec), "--format", "json"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        cwd=spec.parent,
    )
    return proc.returncode, proc.stdout, proc.stderr


def de_lint(saida: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        contrato.achado(
            "spec-auditor-lint",
            f["category"],
            f.get("severity"),
            requisito=_req(f.get("evidence"), f.get("title")),
            trecho=f.get("evidence") if f.get("line") else None,
            justificativa=f.get("title"),
        )
        for f in saida.get("findings", [])
    ]


# ------------------------------------------------- SDQE sem IA (parte determinística)


def de_sdqe(report: Any) -> list[dict[str, Any]]:
    """AnalysisReport do SDQE -> contrato comum (alertas e problemas semânticos)."""
    achados = [
        contrato.achado(
            "sdqe",
            a.code.lower(),
            a.severity.value,
            requisito=a.location.criterion_id,
            trecho=getattr(a, "term", None),
            justificativa=a.message,
        )
        for a in report.alerts
    ]
    for p in report.semantic_problems:
        achados.append(
            contrato.achado(
                "sdqe",
                p.code,
                getattr(getattr(p, "severity", None), "value", None),
                requisito=getattr(p, "criterion_id", None),
                trecho=getattr(p, "excerpt", None),
                justificativa=getattr(p, "message", None),
            )
        )
    return achados


# ------------------------------------------------- participantes LLM (apêndice comum)

_BLOCO = re.compile(r"```json\s*\n(.*?)\n```", re.DOTALL)


def bloco_json(texto: str) -> Any:
    """Último bloco ```json da resposta, ou None se ausente ou inválido (nunca é consertado)."""
    blocos = _BLOCO.findall(texto or "")
    if not blocos:
        return None
    try:
        return json.loads(blocos[-1])
    except json.JSONDecodeError:
        return None


def de_resposta_llm(participante: str, texto: str) -> list[dict[str, Any]] | None:
    """Resposta textual -> contrato. None = não normalizável (vai para revisão manual)."""
    dados = bloco_json(texto)
    if not isinstance(dados, dict) or not isinstance(dados.get("achados"), list):
        return None
    out = []
    for f in dados["achados"]:
        if not isinstance(f, dict):
            continue
        obr = f.get("obrigacoes")
        out.append(
            contrato.achado(
                participante,
                str(f.get("categoria") or "outro"),
                f.get("severidade"),
                requisito=f.get("requisito") or _req(f.get("trecho")),
                trecho=f.get("trecho"),
                justificativa=f.get("justificativa"),
                obrigacoes=[str(o) for o in obr] if isinstance(obr, list) else None,
                confianca=f.get("confianca"),
            )
        )
    return out
