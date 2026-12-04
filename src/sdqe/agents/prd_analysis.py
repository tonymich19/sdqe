"""Agente 1 — Analisador da Especificação, etapas 1 e 2: o PRD antes da spec.

O PRD também é documento de requisitos, então lê-lo e apontar problemas continua sendo
responsabilidade do Agente 1 (a lista de cinco agentes não muda).

Escolhas de implementação:

* O Claude Code CLI propõe perguntas concretas para cada regra ``RN-xxx``, cada uma com o
  trecho literal que a motivou. O Python confere que o trecho existe na regra, calcula a
  linha e descarta perguntas sem trecho verificável.
* A pergunta é ``Critical`` quando, sem a resposta, não dá para escrever a parte da spec
  que depende da regra; contradição é sempre ``Critical``. As demais são ``Warning``.
* Uma regra com pergunta ``Critical`` aberta fica ``pendente``: ela não é liberada para a
  spec, e a spec que a citar recebe ``Critical`` (escrita antes do esclarecimento). As
  regras claras seguem.
* As perguntas ficam num arquivo versionado junto com o PRD, para que os IDs
  (``PQ-RN-001-01``) usados nas decisões continuem válidos. Uma regra só é reanalisada
  quando seu texto muda; a numeração continua de onde parou, para que uma decisão antiga
  nunca responda uma pergunta nova por acaso.
* O SDQE nunca escreve respostas nem decisões: só lê o PRD e o arquivo de decisões.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.contracts import (
    PrdAnalysisReport,
    PrdDecision,
    PrdQuestion,
    PrdRuleStatus,
    Severity,
    SpecDocument,
    StepError,
)
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.prd.parser import PrdDocument, PrdRule

QUESTIONS_KIND = "prd_questions"


class LLMPrdQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rule_id: str = Field(description="ID exato da regra, ex.: RN-001")
    category: Literal["ausente", "ambigua", "contraditoria"]
    blocking: bool = Field(
        description="true se, sem a resposta, não dá para escrever essa parte da spec"
    )
    question: str = Field(description="Pergunta concreta para a pessoa responsável")
    excerpt: str = Field(description="Trecho copiado literalmente da regra que motivou a dúvida")


class LLMPrdReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    questions: list[LLMPrdQuestion]


PROMPT = """Você é o Agente 1 do SDQE e está revisando um PRD ANTES de a spec ser escrita.
Para cada regra abaixo, faça perguntas concretas sobre informação ausente, ambígua ou
contraditória que impediria escrever critérios de aceite testáveis. Regras:
- Cada pergunta cita em "excerpt" um trecho copiado LITERALMENTE do texto da regra.
- blocking=true quando, sem a resposta, a parte da spec não pode ser escrita sem inventar
  um comportamento; contradição é sempre blocking=true.
- Não proponha respostas nem valores de negócio. Não pergunte o que as decisões já
  registradas respondem. Se a regra estiver clara, não faça pergunta.
Responda em português.

REGRAS A REVISAR:
{rules}

OUTRAS REGRAS DO PRD (só contexto, já revisadas): não faça perguntas sobre elas. Se uma
regra a revisar contradiz alguma delas, pergunte na regra a revisar (category
"contraditoria"), cite o trecho da regra a revisar e diga na pergunta com qual regra conflita.
{context}

DECISÕES JÁ REGISTRADAS (respostas confirmadas com a pessoa responsável):
{decisions}
"""


def question_version(rule_id: str, rule_sha: str, question: str, excerpt: str) -> str:
    """Versão de uma pergunta: muda se a regra, o texto da regra, a pergunta ou o trecho mudar."""
    raw = "\n".join((rule_id, rule_sha, question, excerpt)).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]


def _binding_problem(d: PrdDecision, q: PrdQuestion) -> str | None:
    """Por que a decisão ``d``, que cita o ID de ``q``, não a responde (None se confere)."""
    if d.rule_id is None or d.rule_id != q.rule_id:
        return f"regra citada {d.rule_id or '(nenhuma)'}, pergunta é da {q.rule_id}"
    if d.question_version != q.version:
        return (
            f"versão citada {d.question_version or '(nenhuma)'}, versão atual da pergunta "
            f"{q.version}"
        )
    return None


def _load(path: Path) -> dict[str, dict[str, object]]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    rules = data.get("rules", {}) if isinstance(data, dict) else {}
    return rules if isinstance(rules, dict) else {}


def _save(path: Path, rules: dict[str, dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": "1.0", "kind": QUESTIONS_KIND, "rules": rules}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _ask(
    rules: list[PrdRule],
    decisions: list[PrdDecision],
    llm: StructuredLLM,
    others: Sequence[PrdRule] = (),
) -> list[LLMPrdQuestion]:
    payload = [{"id": r.id, "titulo": r.title, "texto": r.text} for r in rules]
    ids = {r.id for r in rules}
    context = [{"id": r.id, "titulo": r.title, "texto": r.text} for r in others if r.id not in ids]
    decs = [
        {"id": d.id, "regra": d.rule_id, "pergunta": d.question_id, "resposta": d.answer}
        for d in decisions
    ]
    review = llm.ask(
        PROMPT.format(
            rules=json.dumps(payload, ensure_ascii=False, indent=1),
            context=json.dumps(context, ensure_ascii=False, indent=1) if context else "(nenhuma)",
            decisions=json.dumps(decs, ensure_ascii=False, indent=1) if decs else "(nenhuma)",
        ),
        LLMPrdReview,
        task="analise_prd",
    )
    return review.questions


def analyze_prd(  # noqa: PLR0915
    prd: PrdDocument,
    decisions: list[PrdDecision],
    decision_errors: list[StepError],
    questions_file: Path,
    spec: SpecDocument | None,
    llm: StructuredLLM | None,
    *,
    decisions_path: str | None = None,
) -> PrdAnalysisReport:
    stored = _load(questions_file)
    errors = list(decision_errors)
    to_review = [r for r in prd.rules if stored.get(r.id, {}).get("sha256") != r.sha256]
    reviewed: set[str] = set()
    semantic: Literal["executada", "nao_executada", "falhou", "reaproveitada"] = (
        "reaproveitada" if prd.rules else "nao_executada"
    )
    if not prd.rules:
        errors.append(
            StepError(
                step="prd",
                code="prd_sem_regras",
                message="Nenhuma regra no formato '## RN-001 — Título' foi encontrada no PRD.",
            )
        )
    if to_review and llm is None:
        semantic = "nao_executada"
    elif to_review and llm is not None:
        try:
            found = _ask(to_review, decisions, llm, prd.rules)
            semantic = "executada"
        except LLMError as exc:
            semantic = "falhou"
            errors.append(
                StepError(step="prd", code=exc.code, message=exc.message, detail=exc.detail)
            )
        else:
            by_rule: dict[str, list[dict[str, object]]] = {r.id: [] for r in to_review}
            for q in found:
                rule = prd.rule(q.rule_id)
                line = rule.locate(q.excerpt) if rule and q.rule_id in by_rule else None
                if rule is None or line is None:
                    errors.append(
                        StepError(
                            step="prd",
                            code="pergunta_descartada",
                            message=f"Pergunta sem trecho verificável em {q.rule_id}; descartada.",
                            detail=f"{q.question} | trecho: {q.excerpt}",
                        )
                    )
                    continue
                sev = (
                    Severity.CRITICAL
                    if q.blocking or q.category == "contraditoria"
                    else Severity.WARNING
                )
                by_rule[rule.id].append(
                    {
                        "severity": sev.value,
                        "category": q.category,
                        "question": q.question,
                        "excerpt": q.excerpt,
                    }
                )
            for rule in to_review:
                prev = stored.get(rule.id, {})
                seq = int(str(prev.get("last_seq", 0)))
                items: list[dict[str, object]] = []
                for q_data in by_rule[rule.id]:
                    seq += 1
                    items.append({"id": f"PQ-{rule.id}-{seq:02d}", **q_data})
                stored[rule.id] = {"sha256": rule.sha256, "last_seq": seq, "questions": items}
                reviewed.add(rule.id)
            _save(questions_file, stored)
    if to_review and semantic in ("nao_executada", "falhou"):
        errors.append(
            StepError(
                step="prd",
                code="prd_nao_analisado",
                message="Regras novas ou alteradas sem análise: "
                + ", ".join(r.id for r in to_review if r.id not in reviewed),
            )
        )

    by_question: dict[str, list[PrdDecision]] = {}
    for d in decisions:
        if d.question_id:
            by_question.setdefault(d.question_id, []).append(d)
    all_q: list[PrdQuestion] = []
    rules: list[PrdRuleStatus] = []
    known_q: set[str] = set()
    for rule in prd.rules:
        entry = stored.get(rule.id, {})
        current = entry.get("sha256") == rule.sha256
        qs: list[PrdQuestion] = []
        raw = entry.get("questions", []) if current else []
        for q in raw if isinstance(raw, list) else []:
            qid = str(q["id"])
            known_q.add(qid)
            line = rule.locate(str(q["excerpt"])) or rule.line
            pq = PrdQuestion(
                id=qid,
                rule_id=rule.id,
                severity=Severity(str(q["severity"])),
                category=q["category"],
                question=str(q["question"]),
                excerpt=str(q["excerpt"]),
                version=question_version(
                    rule.id, rule.sha256, str(q["question"]), str(q["excerpt"])
                ),
                line=line,
                status="aberta",
            )
            answer: str | None = None
            for d in by_question.get(qid, []):
                problem = _binding_problem(d, pq)
                if problem is None:
                    answer = answer or d.id
                    continue
                errors.append(
                    StepError(
                        step="prd",
                        code="vinculo_nao_confere",
                        message=f"{d.id} cita {qid}, mas o vínculo não confere ({problem}); "
                        "a pergunta continua aberta.",
                    )
                )
            if answer:
                pq = pq.model_copy(update={"status": "respondida", "decision_id": answer})
            qs.append(pq)
        open_critical = [
            q.id for q in qs if q.status == "aberta" and q.severity is Severity.CRITICAL
        ]
        status: Literal["clara", "pendente", "esclarecida", "nao_analisada"]
        if not current:
            status = "nao_analisada"
        elif open_critical:
            status = "pendente"
        elif any(q.status == "respondida" for q in qs):
            status = "esclarecida"
        else:
            status = "clara"
        rules.append(
            PrdRuleStatus(
                rule_id=rule.id,
                title=rule.title,
                line=rule.line,
                sha256=rule.sha256,
                status=status,
                open_questions=[q.id for q in qs if q.status == "aberta"],
                decisions=sorted(
                    {d.id for d in decisions if d.rule_id == rule.id}
                    | {q.decision_id for q in qs if q.decision_id}
                ),
                spec_requirements=[
                    r.id for r in (spec.requirements if spec else ()) if rule.id in r.prd_rules
                ],
            )
        )
        all_q += qs
    for d in decisions:
        if d.question_id and d.question_id not in known_q:
            errors.append(
                StepError(
                    step="prd",
                    code="decisao_sem_pergunta",
                    message=f"{d.id} responde {d.question_id}, que não é pergunta da versão "
                    "atual da regra; fica só como contexto.",
                )
            )
    pending = [r.rule_id for r in rules if r.status == "pendente"]
    premature = sorted(
        {req for r in rules if r.status == "pendente" for req in r.spec_requirements}
    )
    return PrdAnalysisReport(
        prd_path=prd.path,
        prd_sha256=prd.sha256,
        decisions_path=decisions_path,
        rules=rules,
        questions=all_q,
        decisions=decisions,
        ready_rules=[r.rule_id for r in rules if r.status in ("clara", "esclarecida")],
        pending_rules=pending,
        premature_spec=premature,
        semantic_review=semantic,
        errors=errors,
    )
