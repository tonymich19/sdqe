"""Reaproveitamento seguro de decisões (REQ-16, HUM-011) e respostas versionadas (REQ-12.4).

* Só decisão de pessoa é reaproveitada: concordância entre IA e revisor não basta.
* A decisão responde a uma pergunta (ID + versão) e fica presa à chave completa do critério:
  texto, obrigações, fontes, configuração, versões do contrato, do prompt e das regras,
  modelo efetivo e dependências obrigatórias. Qualquer diferença invalida só aquele critério.
* ``sdqe benchmark`` e ``sdqe golden`` não passam por aqui: medem análises novas.

Human Override (D-HO-01..09, aprovadas em 05/12/2026, HO-001):

* Toda liberação exige justificativa; a linha guarda a decisão, a severidade e os alertas
  originais de cada obrigação citada.
* ``origin`` registra o canal: ``terminal_interativo`` (terminal + ID da pergunta digitado) ou
  ``nao_interativo``. Isso NÃO autentica a pessoa: um agente pode operar um pseudoterminal
  (D-HO-03). Decisão ``nao_interativo`` (ou antiga, sem ``origin``) fica ``nao_confirmada`` e
  não muda nada até uma linha de confirmação feita em terminal.
* A chave é calculada sobre o conteúdo (não sobre o ID): texto do critério, descrição do
  requisito, texto das dependências obrigatórias, trechos das obrigações, fontes, configuração,
  versões e modelo; só espaços em branco consecutivos não contam.
* O arquivo só recebe linhas no fim; vale, por obrigação, a decisão efetiva mais abaixo.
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
from sdqe.contracts import AnalysisReport, ObligationOverride, Severity, SpecDocument
from sdqe.contracts.models import BLOCKING_DEPENDENCIES, HumanOrigin, ObligationDecision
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


def _norm(text: str) -> str:
    """Espaços em branco consecutivos viram um; as pontas são aparadas (CA-043)."""
    return " ".join(text.split())


def normalized_sha(text: str) -> str:
    """SHA-256 do texto com espaços em branco normalizados (fonte "spec" da chave)."""
    return hashlib.sha256(_norm(text).encode("utf-8")).hexdigest()


class ReuseKey(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    criterion_sha256: str
    requirement_sha256: str = Field(
        default="", description="Descrição do requisito dono do critério (CA-041)"
    )
    dependencies_sha256: str = Field(
        default="", description="Texto dos critérios de que ele depende de forma obrigatória"
    )
    obligations_sha256: str
    sources_sha256: str
    config_sha256: str
    contract_version: str
    prompt_version: str
    rules_version: str
    model: str
    mandatory_deps: tuple[str, ...] = ()


class OriginalState(BaseModel):
    """Como a análise automática tinha deixado a obrigação quando a pessoa decidiu."""

    model_config = ConfigDict(extra="forbid")
    decision: ObligationDecision
    severity: Severity | None = None
    alert_ids: list[str] = []


class HumanDecision(BaseModel):
    """Resposta de uma pessoa a uma pergunta, presa à versão da pergunta e à chave."""

    model_config = ConfigDict(extra="forbid")
    id: str
    question_id: str
    question_version: str
    criterion_id: str
    obligations: dict[str, Literal["liberado", "bloqueado"]] = Field(min_length=1)
    by: str = Field(min_length=1, description="Quem decidiu, como declarado (não autenticado)")
    on: date
    note: str | None = None
    key: ReuseKey
    justification: str | None = None
    origin: HumanOrigin | None = Field(
        default=None,
        description="Canal do registro; None = linha anterior ao Human Override (D-HO-04). "
        "Não autentica a pessoa (D-HO-03).",
    )
    status: Literal["confirmada", "nao_confirmada"] = "nao_confirmada"
    originals: dict[str, OriginalState] = {}

    @property
    def confirmed_at_record(self) -> bool:
        return self.status == "confirmada" and self.origin == "terminal_interativo"


class Confirmation(BaseModel):
    """Linha que confirma, em terminal, uma decisão gravada como não confirmada (CA-010)."""

    model_config = ConfigDict(extra="forbid")
    id: str
    confirms: str
    origin: Literal["terminal_interativo"] = "terminal_interativo"
    on: date


Entry = HumanDecision | Confirmation


class JustificationRequired(ValueError):
    """Liberação sem justificativa (D-HO-02)."""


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
    texts = {c.id: c.text for _, c in doc.all_criteria()}
    return ReuseKey(
        criterion_sha256=_sha([req.id, crit.id, _norm(crit.text)]),
        requirement_sha256=_sha([req.id, _norm(req.description)]),
        dependencies_sha256=_sha([[d, _norm(texts.get(d, ""))] for d in deps]),
        obligations_sha256=_sha([[i, _norm(e)] for i, e in obs]),
        sources_sha256=_sha(ctx.sources_sha256),
        config_sha256=ctx.config_sha256,
        contract_version=analysis.schema_version,
        prompt_version=ctx.prompt_version,
        rules_version=analysis.decision_rules_version or "",
        model=ctx.model,
        mandatory_deps=tuple(deps),
    )


def load_entries(path: Path) -> list[Entry]:
    """Todas as linhas, na ordem do arquivo (decisões e confirmações)."""
    if not path.is_file():
        return []
    out: list[Entry] = []
    for line in path.read_text("utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        out.append(
            Confirmation.model_validate(raw)
            if "confirms" in raw
            else HumanDecision.model_validate(raw)
        )
    return out


def load(path: Path) -> list[HumanDecision]:
    return [e for e in load_entries(path) if isinstance(e, HumanDecision)]


def _append(path: Path, entry: Entry) -> None:
    """O arquivo nunca é reescrito: só recebe linhas no fim (CA-005)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(entry.model_dump_json() + "\n")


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
    justification: str | None = None,
    origin: HumanOrigin = "nao_interativo",
) -> HumanDecision:
    """Valida e grava a decisão. ``origin`` vem do CLI, que só usa ``terminal_interativo``
    depois de o ID da pergunta ser digitado num terminal; nada aqui lê variável de ambiente."""
    if "liberado" in obligations.values() and not (justification or "").strip():
        raise JustificationRequired(
            "toda liberação exige --justificativa (texto com algo além de espaços)"
        )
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
    current = {o.id: o for o in analysis.obligations}
    seq = len(load_entries(path))
    dec = HumanDecision(
        id="DH-"
        + _sha(
            [question_id, question_version, obligations, by, on.isoformat(), justification, seq]
        )[:8],
        question_id=question_id,
        question_version=question_version,
        criterion_id=cid,
        obligations=obligations,
        by=redact(by),
        on=on,
        note=redact(note) if note else note,
        key=key,
        justification=redact(justification.strip()) if justification else None,
        origin=origin,
        status="confirmada" if origin == "terminal_interativo" else "nao_confirmada",
        originals={
            ob: OriginalState(
                decision=(
                    current[ob].override.original_decision  # type: ignore[union-attr]
                    if current[ob].override is not None
                    else current[ob].decision
                ),
                severity=current[ob].severity,
                alert_ids=list(current[ob].alert_ids),
            )
            for ob in obligations
        },
    )
    _append(path, dec)
    return dec


@dataclass(frozen=True)
class Effective:
    """Decisão com efeito: confirmada na gravação ou por uma linha de confirmação."""

    decision: HumanDecision
    position: int
    confirmed_by: str | None


def _effective(entries: Sequence[Entry]) -> tuple[list[Effective], list[str]]:
    confirmations = {
        e.confirms: (i, e.id) for i, e in enumerate(entries) if isinstance(e, Confirmation)
    }
    effective: list[Effective] = []
    unconfirmed: list[str] = []
    for i, e in enumerate(entries):
        if not isinstance(e, HumanDecision):
            continue
        if e.confirmed_at_record:
            effective.append(Effective(e, i, None))
        elif e.id in confirmations:
            pos, cid = confirmations[e.id]
            effective.append(Effective(e, pos, cid))
        else:
            unconfirmed.append(e.id)
    effective.sort(key=lambda x: x.position)
    return effective, unconfirmed


def _still_valid(
    doc: SpecDocument, analysis: AnalysisReport, d: HumanDecision, ctx: KeyContext
) -> bool:
    known = {c.criterion_id for c in analysis.criterion_decisions}
    if d.criterion_id not in known or reuse_key(doc, analysis, d.criterion_id, ctx) != d.key:
        return False
    q = next((q for q in analysis.questions if q.id == d.question_id), None)
    return q is None or q.version == d.question_version


def record_confirmation(
    path: Path,
    doc: SpecDocument,
    analysis: AnalysisReport,
    ctx: KeyContext,
    *,
    decision_id: str,
    on: date,
) -> tuple[Confirmation, HumanDecision]:
    """Confirma uma decisão não confirmada. O CLI só chama isto depois de o ID da pergunta ser
    digitado num terminal (CA-010, CA-031, CA-046)."""
    entries = load_entries(path)
    target = next(
        (e for e in entries if isinstance(e, HumanDecision) and e.id == decision_id), None
    )
    if target is None:
        raise ValueError(f"decisão {decision_id} não existe em {path.name}")
    _, unconfirmed = _effective(entries)
    if decision_id not in unconfirmed:
        raise ValueError(f"decisão {decision_id} já está confirmada")
    if not _still_valid(doc, analysis, target, ctx):
        raise ValueError(
            f"decisão {decision_id} expirou (a chave do critério ou a versão da pergunta "
            "mudou); registre uma decisão nova"
        )
    conf = Confirmation(
        id="DC-" + _sha([decision_id, on.isoformat(), len(entries)])[:8],
        confirms=decision_id,
        on=on,
    )
    _append(path, conf)
    return conf, target


def apply_reuse(
    doc: SpecDocument,
    analysis: AnalysisReport,
    decisions: Sequence[Entry],
    ctx: KeyContext,
) -> AnalysisReport:
    """Aplica as decisões humanas efetivas cuja chave e pergunta ainda valem.

    Decisão não confirmada não muda nada (vai para ``unconfirmed_decisions``); confirmada que
    não vale mais vai para ``expired_decisions``. Liberação de obrigação que a análise não
    liberou ganha ``override`` (exceção, nunca cobertura). Severidade e alertas não mudam.
    """
    effective, unconfirmed = _effective(decisions)
    valid: list[Effective] = []
    expired: list[str] = []
    for eff in effective:
        if _still_valid(doc, analysis, eff.decision, ctx):
            valid.append(eff)
        else:
            expired.append(eff.decision.id)
    final: dict[str, tuple[Literal["liberado", "bloqueado"], Effective]] = {}
    for eff in valid:
        for ob, value in eff.decision.obligations.items():
            final[ob] = (value, eff)
    bookkeeping = {"unconfirmed_decisions": unconfirmed, "expired_decisions": expired}
    if not final:
        return analysis.model_copy(update=bookkeeping)
    original = {o.id: o for o in analysis.obligations}
    obligations = [o.model_copy(deep=True) for o in analysis.obligations]
    applied: dict[str, str] = {}
    overridden: dict[str, list[str]] = {}
    for o in obligations:
        if o.id not in final:
            continue
        value, eff = final[o.id]
        d = eff.decision
        o.decision = value
        o.decision_origin = "reaproveitada"
        o.reused_from = d.id
        if "decisao_humana" not in o.reasons:
            o.reasons.append("decisao_humana")
        before = original[o.id]
        if value == "liberado" and before.decision != "liberado":
            o.override = ObligationOverride(
                decision_id=d.id,
                by=d.by,
                on=d.on,
                justification=d.justification or "",
                origin="terminal_interativo",
                confirmed_by=eff.confirmed_by,
                original_decision=before.decision,
                original_severity=before.severity,
            )
            overridden.setdefault(o.criterion_id, []).append(o.id)
        applied[o.criterion_id] = d.question_id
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
        c.model_copy(
            update={
                "decision_origin": "reaproveitada",
                "override_obligations": sorted(overridden.get(c.criterion_id, [])),
            }
        )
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
            # A pergunta respondida continua listada, para a pessoa poder rever ou revogar.
            "questions": [
                q.model_copy(update={"status": "respondida"})
                for q in analysis.questions
                if q.id in answered
            ]
            + [q for q in new_questions if q.id not in answered],
            "cause_groups": causes,
            "semantic_summary": summary,
            **bookkeeping,
        }
    ).with_findings()


ExceptionState = Literal["ativa", "nao_confirmada", "expirada", "revogada", "substituida"]


@dataclass(frozen=True)
class ExceptionRow:
    decision: HumanDecision
    state: ExceptionState
    confirmed_by: str | None

    def line(self) -> str:
        d = self.decision
        released = sorted(ob for ob, v in d.obligations.items() if v == "liberado")
        sev = sorted(
            {
                str(d.originals[ob].severity) if d.originals[ob].severity else "nenhuma"
                for ob in released
                if ob in d.originals
            }
        ) or ["nao_registrada"]
        origin: str = d.origin or "nao_registrada"
        if self.confirmed_by:
            origin += f" (confirmada em terminal por {self.confirmed_by})"
        return (
            f"{d.id} {self.state} {d.criterion_id} {','.join(released)} por {d.by} em "
            f"{d.on.isoformat()} origem {origin} severidade original {','.join(sev)}: "
            f"{d.justification or '(sem justificativa registrada)'}"
        )


def exception_history(entries: Sequence[Entry], analysis: AnalysisReport) -> list[ExceptionRow]:
    """RF-006: cada decisão que libera obrigações, na ordem do arquivo, com o estado atual.

    ``analysis`` é a última análise gravada (já com as decisões aplicadas): é ela que diz o
    que está ativo e o que expirou.
    """
    effective, unconfirmed = _effective(entries)
    confirmed_by = {e.decision.id: e.confirmed_by for e in effective}
    expired = set(analysis.expired_decisions)
    active = {o.override.decision_id for o in analysis.obligations if o.override is not None}
    active |= {
        o.reused_from for o in analysis.obligations if o.reused_from and o.decision == "liberado"
    }
    final: dict[str, tuple[str, str]] = {}
    for eff in effective:
        if eff.decision.id in expired:
            continue
        for ob, value in eff.decision.obligations.items():
            final[ob] = (value, eff.decision.id)
    rows: list[ExceptionRow] = []
    for e in entries:
        if not isinstance(e, HumanDecision) or "liberado" not in e.obligations.values():
            continue
        state: ExceptionState
        if e.id in unconfirmed or e.id not in confirmed_by:
            state = "nao_confirmada"
        elif e.id in expired:
            state = "expirada"
        elif e.id in active:
            state = "ativa"
        elif any(
            final.get(ob, ("", ""))[0] == "bloqueado"
            for ob, v in e.obligations.items()
            if v == "liberado"
        ):
            state = "revogada"
        else:
            state = "substituida"
        rows.append(ExceptionRow(e, state, confirmed_by.get(e.id)))
    return rows
