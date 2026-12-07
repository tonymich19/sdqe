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
    """AnalysisReport do SDQE -> contrato comum (ver ``de_sdqe_dict``)."""
    return de_sdqe_dict(report.model_dump(mode="json"))


def de_sdqe_dict(rel: dict[str, Any]) -> list[dict[str, Any]]:
    """Relatório do SDQE (JSON) -> contrato comum: alertas e problemas semânticos da spec.

    Diagnósticos internos do motor (``contrato.DIAGNOSTICOS_SDQE``) não são achados da spec
    e ficam fora (v1.1, desvio D-02); ver ``diagnosticos_sdqe_dict``.
    """
    achados = [
        contrato.achado(
            "sdqe",
            str(a["code"]).lower(),
            a.get("severity"),
            requisito=(a.get("location") or {}).get("criterion_id"),
            trecho=a.get("term"),
            justificativa=a.get("message"),
        )
        for a in rel.get("alerts", [])
    ]
    for p in rel.get("semantic_problems", []):
        if p["code"] in contrato.DIAGNOSTICOS_SDQE:
            continue
        achados.append(
            contrato.achado(
                "sdqe",
                p["code"],
                p.get("severity"),
                requisito=p.get("criterion_id"),
                trecho=p.get("excerpt"),
                justificativa=p.get("message"),
            )
        )
    return achados


def diagnosticos_sdqe_dict(rel: dict[str, Any]) -> dict[str, int]:
    """Contagem dos diagnósticos internos do motor, relatada à parte dos achados."""
    out: dict[str, int] = {}
    for p in rel.get("semantic_problems", []):
        if p["code"] in contrato.DIAGNOSTICOS_SDQE:
            out[p["code"]] = out.get(p["code"], 0) + 1
    return out


def obrigacoes_sdqe_dict(rel: dict[str, Any]) -> list[str] | None:
    """Obrigações propostas pelo SDQE (trecho literal de cada uma); None se não houver."""
    obs = [str(o["excerpt"]) for o in rel.get("obligations") or [] if o.get("excerpt")]
    return obs or None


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
