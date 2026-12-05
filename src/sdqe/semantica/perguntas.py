"""Causas únicas e perguntas específicas (REQ-11, REQ-12).

Agrupar achados nunca muda decisão. As perguntas saem de moldes fixos por tipo de causa: o
texto da IA (mensagem e sugestão) só aparece como hipótese marcada, nunca como regra.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from sdqe.contracts import (
    Alert,
    CauseGroup,
    ClarificationQuestion,
    QuestionSource,
    SemanticProblem,
    SemanticSummary,
    Severity,
    SpecDocument,
)
from sdqe.redaction import redact
from sdqe.semantica.motor import Decisions

_ORDER = {Severity.CRITICAL: 0, Severity.WARNING: 1, Severity.INFO: 2}
_CRIT_ID = re.compile(r"\bCA-\d+\b")
# Problemas do motor que só uma pessoa resolve (os demais são erro da IA: vão ao revisor).
QUESTION_PROBLEMS = {
    "conflito_entre_fontes",
    "assincrono_incompleto",
    "resultado_inventado",
    "divergencia_revisor",
}
HYPOTHESIS = "Hipótese da IA (não é regra): "

_TEMPLATES: dict[str, tuple[str, str, str]] = {
    # código: (o que falta, por que impede, decisão necessária); {term} é o termo literal.
    "TERMO_SEM_DEFINICAO": (
        'O que "{term}" significa de forma verificável.',
        "Sem isso, o teste das obrigações afetadas teria de adivinhar o resultado esperado.",
        'Escrever na spec o que "{term}" inclui (lista, regra ou medida), ou declarar uma '
        'fonte com autoridade "esclarece" que o defina.',
    ),
    "RESULTADO_AUSENTE": (
        "O resultado observável que um teste deve conferir.",
        "Sem resultado escrito não há o que verificar.",
        "Escrever no critério o resultado esperado.",
    ),
    "CONTRADICAO": (
        "Qual regra vale quando os critérios se contradizem.",
        "Os critérios não podem ser verdadeiros juntos; qualquer teste violaria um deles.",
        "Escolher qual critério vale ou reescrever os dois para que valham juntos.",
    ),
    "conflito_entre_fontes": (
        "Qual regra vale entre a spec e a fonte declarada que a contradiz.",
        "A spec continua valendo, mas a fonte diz outra coisa; o teste pode estar errado.",
        "Corrigir a spec ou a fonte. Até lá a spec vale e a obrigação fica pendente.",
    ),
    "assincrono_incompleto": (
        "O gatilho, a condição de conclusão e a janela de tempo do processo assíncrono.",
        "Sem janela escrita o teste teria de inventar quanto esperar.",
        "Escrever na spec quando o processo começa, como se sabe que terminou e o prazo.",
    ),
    "divergencia_revisor": (
        "Qual leitura do critério vale: duas avaliações independentes chegaram a decisões "
        "diferentes.",
        "Sem uma leitura confirmada por pessoa, o teste pode verificar a coisa errada.",
        "Confirmar a leitura ou reescrever o critério; as duas avaliações estão no relatório.",
    ),
    "resultado_inventado": (
        "Os valores do resultado esperado que nenhuma fonte autorizada escreve.",
        "O teste conferiria valores que a spec não define.",
        "Confirmar na spec os valores (códigos, mensagens, números) que o teste deve conferir.",
    ),
}
_DEFAULT = (
    "{message}",
    "A spec não dá ao teste o que ele precisa.",
    "Corrigir a spec conforme o alerta.",
)


def _h(*parts: object, n: int = 8) -> str:
    raw = json.dumps(parts, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:n]


@dataclass
class _Group:
    key: str
    code: str
    term: str | None
    criteria: set[str] = field(default_factory=set)
    obligations: set[str] = field(default_factory=set)
    alerts: list[Alert] = field(default_factory=list)
    problems: list[SemanticProblem] = field(default_factory=list)


def _alert_key(a: Alert) -> tuple[str, set[str]]:
    crits = {a.location.criterion_id} if a.location.criterion_id else set()
    if a.code == "CONTRADICAO":
        crits |= set(_CRIT_ID.findall(a.message))
        return f"CONTRADICAO|{'+'.join(sorted(crits))}", crits
    if a.term:
        return f"{a.code}|{a.term.casefold().strip()}", crits
    where = a.location.criterion_id or a.location.requirement_id or "spec"
    return f"{a.code}|{where}", crits


def _group(alerts: Sequence[Alert], decisions: Decisions) -> list[_Group]:
    groups: dict[str, _Group] = {}
    by_crit = {c.criterion_id for c in decisions.criteria}
    for a in alerts:
        key, crits = _alert_key(a)
        g = groups.setdefault(key, _Group(key=key, code=a.code, term=a.term))
        g.alerts.append(a)
        g.criteria |= {c for c in crits if c in by_crit}
        hit = {o.id for o in decisions.obligations if a.id and a.id in o.alert_ids}
        g.obligations |= hit or {
            o.id for o in decisions.obligations if o.criterion_id in g.criteria
        }
    for p in decisions.problems:
        if p.code not in QUESTION_PROBLEMS:
            continue
        key = f"{p.code}|{p.criterion_id}"
        g = groups.setdefault(key, _Group(key=key, code=p.code, term=None))
        g.problems.append(p)
        g.criteria.add(p.criterion_id)
        g.obligations |= (
            {p.obligation_id}
            if p.obligation_id
            else {o.id for o in decisions.obligations if o.criterion_id == p.criterion_id}
        )
    return list(groups.values())


def _question(doc: SpecDocument, g: _Group) -> ClarificationQuestion:
    owner = {c.id: c for _, c in doc.all_criteria()}
    first = owner[min(g.criteria)] if g.criteria else None
    missing_t, why, decision = _TEMPLATES.get(g.code, _DEFAULT)
    structural = next((a for a in g.alerts if a.source == "estrutural"), None)
    missing = missing_t.format(
        term=g.term or "", message=structural.message if structural else g.code
    )
    decision = decision.format(term=g.term or "")
    hypotheses: list[str] = []
    for a in g.alerts:
        if a.source == "estrutural":
            continue
        for text in (a.message, a.suggestion):
            if text and (h := HYPOTHESIS + redact(text)) not in hypotheses:
                hypotheses.append(h)
    for p in g.problems:
        if (
            h := HYPOTHESIS + redact(p.message)
        ) not in hypotheses and p.code != "resultado_inventado":
            hypotheses.append(h)
    criteria = sorted(g.criteria)
    obligations = sorted(g.obligations)
    excerpt = first.text if first else g.key
    return ClarificationQuestion(
        id=f"QS-{_h(g.key)}",
        # Espaços em branco não mudam a pergunta (Human Override, CA-043).
        version=_h(
            " ".join(missing.split()),
            " ".join(why.split()),
            " ".join(decision.split()),
            criteria,
            obligations,
            " ".join(excerpt.split()),
            n=12,
        ),
        group_key=g.key,
        missing=missing,
        why=why,
        decision_needed=decision,
        criteria=criteria,
        obligations=obligations,
        alert_ids=sorted(a.id for a in g.alerts if a.id),
        problem_codes=sorted({p.code for p in g.problems}),
        source=QuestionSource(
            source_id="spec", line=first.line if first else None, excerpt=excerpt
        ),
        hypotheses=hypotheses,
    )


def build_questions(
    doc: SpecDocument, alerts: Sequence[Alert], decisions: Decisions
) -> tuple[list[CauseGroup], list[ClarificationQuestion], SemanticSummary]:
    groups = _group(alerts, decisions)
    causes: list[CauseGroup] = []
    questions: list[ClarificationQuestion] = []
    for g in groups:
        sev = [a.severity for a in g.alerts]
        severity = min(sev, key=_ORDER.__getitem__) if sev else None
        question = None
        if severity is Severity.CRITICAL or g.problems:
            question = _question(doc, g)
            questions.append(question)
        causes.append(
            CauseGroup(
                id=f"CG-{_h(g.key)}",
                key=g.key,
                code=g.code,
                severity=severity,
                criteria=sorted(g.criteria),
                obligations=sorted(g.obligations),
                alert_ids=sorted(a.id for a in g.alerts if a.id),
                problem_codes=sorted({p.code for p in g.problems}),
                terms=[g.term] if g.term else [],
                question_id=question.id if question else None,
            )
        )
    summary = SemanticSummary(
        raw_alerts=len(alerts),
        unique_causes=len(causes),
        affected_criteria=len({c for g in causes for c in g.criteria}),
        blocked_obligations=sum(o.decision == "bloqueado" for o in decisions.obligations),
        pending_obligations=sum(o.decision == "pendente_revisao" for o in decisions.obligations),
    )
    return causes, questions, summary
