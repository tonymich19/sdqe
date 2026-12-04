"""Histórico de decisões e divergências da análise da spec (motor de decisão determinístico).

Fluxo: Especificação -> Análise semântica (IA extrai) -> Conferência de evidências
(Python) -> Motor de decisão (Python aplica regras fixas) -> Achados.

Cada execução com revisão semântica grava, por critério, a decisão tomada e a chave das
entradas que a produziram: hash da spec, hash do texto do critério, hash do PRD e das
decisões, versão do prompt, modelo, versão do SDQE e hash da configuração. Escolhas:

* O arquivo é JSONL e só recebe linhas novas (nada é reescrito nem apagado).
* Sem cache e sem votação: cada execução fica registrada como aconteceu. Quando as mesmas
  entradas produzem decisões diferentes, o critério é marcado ``instavel`` e todos os
  resultados individuais aparecem lado a lado.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from sdqe import __version__
from sdqe.contracts import AnalysisReport, Severity
from sdqe.contracts.spec import SpecDocument

LOG_NAME = "historico-decisoes.jsonl"
_ORDER = {Severity.CRITICAL.value: 3, Severity.WARNING.value: 2, Severity.INFO.value: 1}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DecisionKey(_Strict):
    spec_sha256: str
    criterion_sha256: str
    prd_sha256: str | None
    decisions_sha256: str | None
    prompt_version: str
    model: str
    sdqe_version: str
    config_sha256: str


class CriterionDecision(_Strict):
    run_id: str
    at: str
    criterion_id: str
    key: DecisionKey
    blocked: bool
    max_severity: str | None
    alerts: list[str]  # "SEVERIDADE código [termo]", ordenado


class Divergence(_Strict):
    criterion_id: str
    key: DecisionKey
    runs: int
    status: Literal["estavel", "instavel"]
    fields: dict[str, dict[str, int]]  # campo -> valor -> quantas execuções
    run_ids: list[str]


def sha(text: str | None) -> str | None:
    return None if text is None else hashlib.sha256(text.encode("utf-8")).hexdigest()


def _alert_key(sev: str, code: str, term: str | None) -> str:
    return f"{sev} {code}" + (f" [{term.lower()}]" if term else "")


def decisions_from(
    report: AnalysisReport,
    doc: SpecDocument,
    *,
    run_id: str,
    prompt_version: str,
    model: str,
    config_sha256: str,
    prd_sha256: str | None = None,
    decisions_sha256: str | None = None,
) -> list[CriterionDecision]:
    at = datetime.now(UTC).isoformat(timespec="seconds")
    out: list[CriterionDecision] = []
    for _req, crit in doc.all_criteria():
        mine = [a for a in report.alerts if a.location.criterion_id == crit.id]
        sevs = [a.severity.value for a in mine]
        out.append(
            CriterionDecision(
                run_id=run_id,
                at=at,
                criterion_id=crit.id,
                key=DecisionKey(
                    spec_sha256=doc.sha256,
                    criterion_sha256=sha(" ".join(crit.text.split())) or "",
                    prd_sha256=prd_sha256,
                    decisions_sha256=decisions_sha256,
                    prompt_version=prompt_version,
                    model=model,
                    sdqe_version=__version__,
                    config_sha256=config_sha256,
                ),
                blocked=crit.id in report.blocked_criteria,
                max_severity=max(sevs, key=lambda s: _ORDER[s]) if sevs else None,
                alerts=sorted({_alert_key(a.severity.value, a.code, a.term) for a in mine}),
            )
        )
    return out


def append(path: Path, decisions: list[CriterionDecision]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for d in decisions:
            fh.write(d.model_dump_json() + "\n")


def read(path: Path) -> list[CriterionDecision]:
    if not path.is_file():
        return []
    return [
        CriterionDecision.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def divergences(history: list[CriterionDecision]) -> list[Divergence]:
    """Agrupa por critério e chave completa; mostra cada valor e quantas vezes apareceu."""
    groups: dict[tuple[str, str], list[CriterionDecision]] = defaultdict(list)
    for d in history:
        groups[(d.criterion_id, d.key.model_dump_json())].append(d)
    out: list[Divergence] = []
    for (cid, _k), items in sorted(groups.items()):
        fields: dict[str, dict[str, int]] = {}
        for d in items:
            values = {
                "bloqueado": str(d.blocked),
                "severidade_maxima": str(d.max_severity),
                "alertas": " | ".join(d.alerts) or "(nenhum)",
            }
            for name, v in values.items():
                counts = fields.setdefault(name, {})
                counts[v] = counts.get(v, 0) + 1
        unstable = any(len(v) > 1 for v in fields.values())
        out.append(
            Divergence(
                criterion_id=cid,
                key=items[0].key,
                runs=len(items),
                status="instavel" if unstable else "estavel",
                fields=fields,
                run_ids=[d.run_id for d in items],
            )
        )
    return out


def summarize(divs: list[Divergence]) -> str:
    multi = [d for d in divs if d.runs > 1]
    unstable = [d for d in multi if d.status == "instavel"]
    lines = [
        f"Histórico: {len(divs)} grupo(s) critério+entradas; {len(multi)} com mais de uma "
        f"execução; {len(unstable)} instável(is). Sem votação: cada execução vale por si."
    ]
    for d in unstable:
        lines.append(f"  {d.criterion_id} ({d.runs} execuções, prompt {d.key.prompt_version}):")
        for name, counts in d.fields.items():
            if len(counts) > 1:
                vals = "; ".join(f"{v} ×{n}" for v, n in counts.items())
                lines.append(f"    {name}: {vals}")
    return "\n".join(lines)


def config_fingerprint(config_json: str) -> str:
    return sha(json.dumps(json.loads(config_json), sort_keys=True)) or ""
