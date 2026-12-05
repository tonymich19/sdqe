"""Reaproveitamento seguro de decisões (REQ-16, HUM-011) e respostas versionadas (REQ-12.4).

* Só decisão de pessoa é reaproveitada: concordância entre IA e revisor não basta.
* A decisão responde a uma pergunta (ID + versão) e fica presa à chave completa do critério:
  texto, obrigações, fontes, configuração, versões do contrato, do prompt e das regras,
  modelo efetivo e dependências obrigatórias. Qualquer diferença invalida só aquele critério.
* ``sdqe benchmark`` e ``sdqe golden`` não passam por aqui: medem análises novas.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.agents import spec_analyzer as sa
from sdqe.contracts import AnalysisReport, SpecDocument
from sdqe.contracts.models import BLOCKING_DEPENDENCIES
from sdqe.redaction import redact
from sdqe.semantica.motor import Decisions, reaggregate
from sdqe.semantica.perguntas import build_questions

LOG_NAME = "decisoes-humanas.jsonl"


def _sha(obj: object) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class KeyContext:
    """Partes da chave que vêm da execução, não do relatório."""

    config_sha256: str
    prompt_version: str
    model: str
    sources_sha256: dict[str, str] = field(default_factory=dict)


class ReuseKey(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    criterion_sha256: str
    obligations_sha256: str
    sources_sha256: str
    config_sha256: str
    contract_version: str
    prompt_version: str
    rules_version: str
    model: str
    mandatory_deps: tuple[str, ...] = ()


class HumanDecision(BaseModel):
    """Resposta de uma pessoa a uma pergunta, presa à versão da pergunta e à chave."""

    model_config = ConfigDict(extra="forbid")
    id: str
    question_id: str
    question_version: str
    criterion_id: str
    obligations: dict[str, Literal["liberado", "bloqueado"]] = Field(min_length=1)
    by: str = Field(min_length=1, description="Quem decidiu (pessoa)")
    on: date
    note: str | None = None
    key: ReuseKey


def reuse_key(
    doc: SpecDocument, analysis: AnalysisReport, criterion_id: str, ctx: KeyContext
) -> ReuseKey:
    owner = {c.id: (r, c) for r, c in doc.all_criteria()}
    req, crit = owner[criterion_id]
    obs = sorted((o.id, o.excerpt) for o in analysis.obligations if o.criterion_id == criterion_id)
    deps = sorted(
        {
            d.criterion_id
            for o in analysis.obligations
            if o.criterion_id == criterion_id
            for d in o.depends_on
            if d.kind in BLOCKING_DEPENDENCIES
        }
    )
    return ReuseKey(
        criterion_sha256=_sha([req.id, crit.id, crit.text]),
        obligations_sha256=_sha(obs),
        sources_sha256=_sha(ctx.sources_sha256),
        config_sha256=ctx.config_sha256,
        contract_version=analysis.schema_version,
        prompt_version=ctx.prompt_version,
        rules_version=analysis.decision_rules_version or "",
        model=ctx.model,
        mandatory_deps=tuple(deps),
    )


def load(path: Path) -> list[HumanDecision]:
    if not path.is_file():
        return []
    return [
        HumanDecision.model_validate_json(line)
        for line in path.read_text("utf-8").splitlines()
        if line.strip()
    ]


def record_answer(
    path: Path,
    doc: SpecDocument,
    analysis: AnalysisReport,
    ctx: KeyContext,
    *,
    question_id: str,
    question_version: str,
    obligations: dict[str, Literal["liberado", "bloqueado"]],
    by: str,
    on: date,
    note: str | None = None,
) -> HumanDecision:
    q = next((q for q in analysis.questions if q.id == question_id), None)
    if q is None:
        raise ValueError(f"pergunta {question_id} não existe na última análise")
    if q.version != question_version:
        raise ValueError(
            f"a versão da pergunta {question_id} mudou ({question_version} -> {q.version}); "
            "leia a pergunta atual antes de responder"
        )
    unknown = set(obligations) - set(q.obligations)
    if unknown:
        raise ValueError(f"obrigações fora da pergunta: {', '.join(sorted(unknown))}")
    criteria = {o.criterion_id for o in analysis.obligations if o.id in obligations}
    if len(criteria) != 1:
        raise ValueError("registre uma decisão por critério")
    (cid,) = criteria
    key = reuse_key(doc, analysis, cid, ctx)
    dec = HumanDecision(
        id="DH-" + _sha([question_id, question_version, obligations, by, on.isoformat()])[:8],
        question_id=question_id,
        question_version=question_version,
        criterion_id=cid,
        obligations=obligations,
        by=redact(by),
        on=on,
        note=redact(note) if note else note,
        key=key,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(dec.model_dump_json() + "\n")
    return dec


def apply_reuse(
    doc: SpecDocument,
    analysis: AnalysisReport,
    decisions: Sequence[HumanDecision],
    ctx: KeyContext,
) -> AnalysisReport:
    """Aplica as decisões humanas cuja chave e pergunta ainda valem; o resto fica como está."""
    latest: dict[str, HumanDecision] = {}
    for d in decisions:
        latest[d.criterion_id] = d
    known = {c.criterion_id for c in analysis.criterion_decisions}
    questions = {q.id: q for q in analysis.questions}
    obligations = [o.model_copy(deep=True) for o in analysis.obligations]
    applied: dict[str, str] = {}
    for cid, d in latest.items():
        if cid not in known or reuse_key(doc, analysis, cid, ctx) != d.key:
            continue
        q = questions.get(d.question_id)
        if q is not None and q.version != d.question_version:
            continue
        for o in obligations:
            if o.id in d.obligations:
                o.decision = d.obligations[o.id]
                o.decision_origin = "reaproveitada"
                o.reused_from = d.id
                if "decisao_humana" not in o.reasons:
                    o.reasons.append("decisao_humana")
        applied[cid] = d.question_id
    if not applied:
        return analysis
    decided = reaggregate(
        doc,
        Decisions(
            obligations=obligations,
            criteria=list(analysis.criterion_decisions),
            problems=list(analysis.semantic_problems),
            rules_version=analysis.decision_rules_version or "",
        ),
    )
    decided.criteria = [
        c.model_copy(update={"decision_origin": "reaproveitada"})
        if c.criterion_id in applied
        else c
        for c in decided.criteria
    ]
    blocked_reqs, blocked = sa._apply_decisions(doc, analysis.alerts, decided)
    causes, new_questions, summary = build_questions(doc, analysis.alerts, decided)
    answered = set(applied.values())
    return analysis.model_copy(
        update={
            "obligations": decided.obligations,
            "criterion_decisions": decided.criteria,
            "partially_released_criteria": decided.partially_released,
            "pending_review_criteria": decided.pending,
            "blocked_criteria": blocked,
            "blocked_requirements": blocked_reqs,
            "questions": [
                q.model_copy(update={"status": "respondida"}) if q.id in answered else q
                for q in new_questions
            ],
            "cause_groups": causes,
            "semantic_summary": summary,
        }
    ).with_findings()
