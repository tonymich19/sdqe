"""Revisor independente das decisões sensíveis (REQ-10, HUM-013).

* Seleção determinística: bloqueio total por achado semântico, liberação parcial,
  contradição, dependência obrigatória, resultado esperado mal fundamentado e critérios
  instáveis no histórico.
* O revisor é o mesmo modelo numa sessão nova e isolada (uma chamada ``ask``), com o mesmo
  prompt da análise e a spec, sem a decisão inicial, as obrigações nem os alertas.
* Comparação por obrigação: o que as duas avaliações liberam segue; o que as duas bloqueiam
  continua bloqueado; o resto fica ``pendente_revisao`` para pessoa. Nada vira aprovação.
* No máximo uma revisão por decisão e ``llm.revisao.max_chamadas`` por execução; sem laço.
"""

from __future__ import annotations

import json
import time
from collections.abc import Iterable

from sdqe.agents import spec_analyzer as sa
from sdqe.contracts import (
    AnalysisReport,
    CriterionDecision,
    Obligation,
    ReviewedObligation,
    ReviewEvaluation,
    ReviewRecord,
    SemanticProblem,
    SpecDocument,
)
from sdqe.contracts.models import BLOCKING_DEPENDENCIES
from sdqe.intake.fontes import SourceRegistry
from sdqe.llm.claude_cli import ISOLATION_CODES, LLMError, StructuredLLM
from sdqe.semantica import Decisions, decide, reaggregate
from sdqe.semantica.perguntas import build_questions

REVIEW_BLOCK = """
REVISÃO INDEPENDENTE: avalie SOMENTE o critério {cid}, do zero, pelas mesmas regras acima.
Devolva em "criteria" uma única avaliação, a do {cid}, e "findings" vazio.
"""


def select_sensitive(
    analysis: AnalysisReport, unstable: Iterable[str] = ()
) -> list[tuple[str, list[str]]]:
    """Critérios cuja decisão é sensível, com os gatilhos, em ordem de ID."""
    unstable = set(unstable)
    semantic = {
        a.location.criterion_id
        for a in analysis.alerts
        if a.source == "semantica" and a.location.criterion_id
    }
    contradiction = {a.location.criterion_id for a in analysis.alerts if a.code == "CONTRADICAO"}
    invented = {
        p.criterion_id for p in analysis.semantic_problems if p.code == "resultado_inventado"
    }
    mandatory = {
        o.criterion_id
        for o in analysis.obligations
        if any(d.kind in BLOCKING_DEPENDENCIES for d in o.depends_on)
    }
    out: list[tuple[str, list[str]]] = []
    for c in sorted(analysis.criterion_decisions, key=lambda c: c.criterion_id):
        cid = c.criterion_id
        if c.decision_origin == "reaproveitada":
            continue  # decisão de pessoa: não volta para a IA
        triggers = []
        if c.decision == "bloqueado" and cid in semantic:
            triggers.append("bloqueio_total")
        if c.decision == "liberado_parcialmente":
            triggers.append("liberacao_parcial")
        if cid in contradiction:
            triggers.append("contradicao")
        if cid in mandatory:
            triggers.append("dependencia_obrigatoria")
        if cid in invented:
            triggers.append("resultado_mal_fundamentado")
        if cid in unstable:
            triggers.append("instavel_no_historico")
        if triggers:
            out.append((cid, triggers))
    return out


def _evaluation(crit: CriterionDecision, obs: list[Obligation]) -> ReviewEvaluation:
    return ReviewEvaluation(
        decision=crit.decision,
        testability=crit.testability,
        obligations=[
            ReviewedObligation(
                id=o.id, excerpt=o.excerpt, decision=o.decision, testability=o.testability
            )
            for o in obs
        ],
    )


def _usage(llm: StructuredLLM) -> dict[str, object]:
    """Custo, tokens e modelo da última chamada, quando o cliente registra (ClaudeCLI)."""
    calls = getattr(llm, "calls", None)
    if not calls:
        return {}
    last = calls[-1]
    models = getattr(last, "models", {}) or {}
    return {
        "model_effective": getattr(last, "model_init", None) or next(iter(models), None),
        "cost_usd": getattr(last, "cost_usd", None),
        "input_tokens": sum(m.input_tokens for m in models.values()) if models else None,
        "output_tokens": sum(m.output_tokens for m in models.values()) if models else None,
    }


def _ask(
    doc: SpecDocument, cid: str, llm: StructuredLLM, registry: SourceRegistry | None
) -> sa.CriterionCheck | None:
    sources, _ = sa._sources_block(registry)
    prompt = sa.PROMPT.format(
        spec=json.dumps(sa._spec_payload(doc), ensure_ascii=False, indent=1),
        sources=sources + REVIEW_BLOCK.format(cid=cid),
    )
    review = llm.ask(prompt, sa.SemanticReview, task=f"revisao_semantica:{cid}")
    return next((c for c in review.criteria if c.criterion_id == cid), None)


def _reviewer_decision(
    doc: SpecDocument, cid: str, chk: sa.CriterionCheck, registry: SourceRegistry | None
) -> tuple[CriterionDecision, list[Obligation]]:
    alerts, _ = sa.review_to_alerts(sa.SemanticReview(criteria=[chk]), doc, registry)
    mine = [a for a in alerts if a.location.criterion_id == cid]
    d = decide(
        doc, sa._decompositions(doc, sa.SemanticReview(criteria=[chk])), mine, registry=registry
    )
    return d.criterion(cid), d.obligations_of(cid)


def _compare(
    initial: list[Obligation],
    reviewer: list[Obligation],
    crit_i: CriterionDecision,
    crit_r: CriterionDecision,
) -> str | None:
    by_id = {o.id: o for o in reviewer}
    reasons: list[str] = []
    if crit_i.decision != crit_r.decision:
        reasons.append(f"decisão do critério {crit_i.decision} x {crit_r.decision}")
    if set(by_id) != {o.id for o in initial}:
        reasons.append("obrigações diferentes entre as duas avaliações")
    for o in initial:
        r = by_id.get(o.id)
        if r is not None and (r.decision, r.testability) != (o.decision, o.testability):
            reasons.append(f"{o.id}: {o.decision}/{o.testability} x {r.decision}/{r.testability}")
    return "; ".join(reasons) or None


def review_sensitive(
    doc: SpecDocument,
    analysis: AnalysisReport,
    llm: StructuredLLM,
    *,
    max_calls: int = 20,
    unstable: Iterable[str] = (),
    registry: SourceRegistry | None = None,
) -> AnalysisReport:
    selected = select_sensitive(analysis, unstable)
    if not selected:
        return analysis
    obligations = [o.model_copy(deep=True) for o in analysis.obligations]
    decisions = Decisions(
        obligations=obligations,
        criteria=list(analysis.criterion_decisions),
        problems=list(analysis.semantic_problems),
        rules_version=analysis.decision_rules_version or "",
    )
    records: list[ReviewRecord] = []
    calls = 0
    stopped: str | None = None
    for cid, triggers in selected:
        crit_i = decisions.criterion(cid)
        obs_i = decisions.obligations_of(cid)
        initial = _evaluation(crit_i, obs_i)
        base = {"criterion_id": cid, "triggers": triggers, "initial": initial}
        if calls >= max_calls or stopped:
            records.append(ReviewRecord(outcome="nao_revisada_teto", **base))  # type: ignore[arg-type]
            decisions.problems.append(
                SemanticProblem(
                    code="revisao_pulada_teto",
                    criterion_id=cid,
                    message=stopped
                    or f"Decisão sensível sem revisão: teto de {max_calls} revisões atingido.",
                )
            )
            continue
        calls += 1
        start = time.monotonic()
        try:
            chk = _ask(doc, cid, llm, registry)
        except LLMError as exc:
            if exc.code in ISOLATION_CODES:
                stopped = f"Revisão interrompida: {exc.message}"
            records.append(
                ReviewRecord(
                    outcome="falhou",
                    reason=exc.message,
                    latency_s=time.monotonic() - start,
                    **base,  # type: ignore[arg-type]
                )
            )
            continue
        latency = time.monotonic() - start
        usage = _usage(llm)
        if chk is None:
            records.append(
                ReviewRecord(
                    outcome="falhou",
                    reason="o revisor não avaliou o critério pedido",
                    latency_s=latency,
                    **usage,  # type: ignore[arg-type]
                    **base,  # type: ignore[arg-type]
                )
            )
            continue
        crit_r, obs_r = _reviewer_decision(doc, cid, chk, registry)
        reason = _compare(obs_i, obs_r, crit_i, crit_r)
        if reason:
            by_id = {o.id: o for o in obs_r}
            for o in obs_i:
                r = by_id.get(o.id)
                agree = r is not None and r.decision == o.decision
                if agree and o.decision in {"liberado", "bloqueado"}:
                    continue
                o.decision = "pendente_revisao"
                if "divergencia_revisor" not in o.reasons:
                    o.reasons.append("divergencia_revisor")
            decisions.problems.append(
                SemanticProblem(
                    code="divergencia_revisor",
                    criterion_id=cid,
                    message="A revisão independente divergiu: " + reason,
                )
            )
        records.append(
            ReviewRecord(
                outcome="pendente_revisao" if reason else "mantida",
                divergent=reason is not None,
                reason=reason,
                reviewer=_evaluation(crit_r, obs_r),
                latency_s=latency,
                **usage,  # type: ignore[arg-type]
                **base,  # type: ignore[arg-type]
            )
        )
    decisions = reaggregate(doc, decisions)
    blocked_reqs, blocked = sa._apply_decisions(doc, analysis.alerts, decisions)
    causes, questions, summary = build_questions(doc, analysis.alerts, decisions)
    return analysis.model_copy(
        update={
            "obligations": decisions.obligations,
            "criterion_decisions": decisions.criteria,
            "partially_released_criteria": decisions.partially_released,
            "pending_review_criteria": decisions.pending,
            "semantic_problems": decisions.problems,
            "blocked_criteria": blocked,
            "blocked_requirements": blocked_reqs,
            "questions": questions,
            "cause_groups": causes,
            "semantic_summary": summary,
            "reviews": records,
        }
    ).with_findings()
