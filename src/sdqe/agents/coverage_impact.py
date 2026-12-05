"""Agente 4 — Analisador de Cobertura e Impacto (RF04 e RF05). Lógica programada.

Escolhas de implementação:

* Um teste verifica um critério quando o ID do critério aparece no nome do teste
  (``test_ca_001_...`` ou ``"CA-001 ..."``). Isso vale para testes gerados e para testes
  escritos à mão, o que permite que a equipe de SDD participe da mesma rastreabilidade.
* Um critério conta como "avaliação humana" quando o gerador o marcou como não
  automatizável e não há teste com seu ID.
* Critérios com alerta ``Critical`` aparecem como ``bloqueado_critical`` e ficam fora do
  denominador de automatizáveis, com contagem própria.
* Cenários manuais nunca entram na cobertura automática: têm resumo próprio
  (``manual_summary``) com passou, falhou e aguardando execução humana.
* Uma classificação aprovada por pessoa manda sobre a proposta do gerador. Sem aprovação
  vigente, o critério aparece em ``pending_approval``.
* Cada falha recebe uma origem provável (código, spec ou teste) por regra fixa e explicada
  em ``basis``, com a lista do que verificar de novo. É hipótese para o time confirmar.
* Mudanças no PRD marcam para revalidação os critérios das partes da spec que vieram das
  regras alteradas.
* O impacto compara duas versões da especificação pelos IDs (RF05). Os testes a revisar
  são encontrados procurando os IDs nos arquivos de teste do projeto.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from sdqe.adapters.base import TechAdapter, criterion_ids_in
from sdqe.contracts import (
    AnalysisReport,
    ApprovalRecord,
    ChangeKind,
    CoverageReport,
    CriterionChange,
    CriterionCoverage,
    ExecutionReport,
    FailureTriage,
    GenerationReport,
    ImpactReport,
    InputVersions,
    ManualExecutionReport,
    ManualResult,
    Obligation,
    ObligationCoverage,
    RequirementChange,
    RequirementCoverage,
    ScenarioCoverage,
    Severity,
    SpecDocument,
    TestKind,
    TestOutcome,
    TestResult,
)
from sdqe.prd.parser import PrdDocument
from sdqe.project import Project, iter_files


def _triage(
    cid: str,
    kind: TestKind,
    item: str,
    *,
    not_run: str | None,
    stale: bool,
    doubts: list[str],
) -> FailureTriage:
    """Origem provável de uma falha (regra fixa, explicada em ``basis``)."""
    again = (
        f"executar de novo o roteiro {item}"
        if kind == "manual"
        else f"rodar de novo os testes de {cid}"
    )
    if not_run is not None:
        return FailureTriage(
            criterion_id=cid,
            kind=kind,
            item=item,
            origin="teste",
            basis="o teste não chegou a executar: " + (not_run.splitlines() or [""])[0][:200],
            recheck=[f"corrigir o teste ou o ambiente de {cid}", again],
        )
    if stale:
        return FailureTriage(
            criterion_id=cid,
            kind=kind,
            item=item,
            origin="teste",
            basis="o teste foi feito para uma versão anterior do critério",
            recheck=[f"regenerar o teste de {cid} a partir da spec atual", again],
        )
    if doubts:
        return FailureTriage(
            criterion_id=cid,
            kind=kind,
            item=item,
            origin="spec",
            basis="o critério tem alerta de clareza na validação (" + ", ".join(doubts) + "); "
            "a divergência pode vir da regra, e não do código",
            recheck=[
                f"confirmar {cid} com a pessoa responsável e corrigir a spec (e o PRD, se "
                "for o caso)",
                "validar a spec de novo",
                f"regenerar e {again}",
            ],
        )
    return FailureTriage(
        criterion_id=cid,
        kind=kind,
        item=item,
        origin="codigo",
        basis="o teste veio da spec validada e sem alertas; a implementação diverge do critério",
        recheck=[f"corrigir o código e {again}", "rodar os demais testes do mesmo requisito"],
    )


def coverage(  # noqa: PLR0915
    doc: SpecDocument,
    analysis: AnalysisReport,
    generation: GenerationReport | None,
    execution: ExecutionReport | None,
    *,
    manual: ManualExecutionReport | None = None,
    approvals: dict[str, ApprovalRecord] | None = None,
    proposed: dict[str, TestKind] | None = None,
    stale: set[str] | None = None,
    test_origins: dict[str, str] | None = None,
    suite: Literal["oficial", "experimental"] = "experimental",
) -> CoverageReport:
    # Sem testes executados não há cobertura medida (P-11): nenhum critério vira "sem teste".
    measured = execution is not None and bool(execution.results)
    by_crit: dict[str, list[TestResult]] = {}
    orphan: list[str] = []
    known = {c.id for _, c in doc.all_criteria()}
    for r in execution.results if execution else []:
        ids = [i for i in r.criterion_ids if i in known]
        if not ids:
            orphan.append(r.test_id)
        for cid in ids:
            by_crit.setdefault(cid, []).append(r)
    manual_reason: dict[str, str] = {}
    kinds: dict[str, TestKind] = dict(proposed or {})
    for f in generation.files if generation else []:
        for p in f.criteria:
            kinds[p.criterion_id] = "automatico" if p.automatable else "manual"
            if not p.automatable:
                manual_reason[p.criterion_id] = p.reason or ""
    manual_results = {m.criterion_id: m for m in (manual.results if manual else [])}
    blocked_reqs = set(analysis.blocked_requirements)
    blocked_crit = set(analysis.blocked_criteria)
    # 0.2.0: não aplicável sai do denominador; obrigação retida deixa o critério parcial.
    na_reason = {
        c.criterion_id: c.not_applicable_reason or ""
        for c in analysis.criterion_decisions
        if c.decision == "nao_aplicavel"
    }
    # Human Override (D-HO-06): exceção humana nunca conta como cobertura.
    exc_crit = {c.criterion_id for c in analysis.criterion_decisions if c.override_obligations}
    exc_obs = {o.id for o in analysis.obligations if o.override is not None}
    exceptions: list[str] = []
    obs_by_crit: dict[str, list[Obligation]] = {}
    for o in analysis.obligations:
        obs_by_crit.setdefault(o.criterion_id, []).append(o)
    ob_cov: list[ObligationCoverage] = []
    doubts: dict[str, list[str]] = {}
    for a in analysis.alerts:
        if a.severity is Severity.WARNING and a.location.requirement_id:
            req = doc.requirement(a.location.requirement_id)
            targets = (
                [a.location.criterion_id]
                if a.location.criterion_id
                else ([c.id for c in req.criteria] if req else [])
            )
            for cid in targets:
                if cid:
                    doubts.setdefault(cid, []).append(f"{a.id} {a.code}")
    open_parts: dict[str, list[str]] = {}
    for a in analysis.alerts:
        if a.code == "FRONTEIRA_ABERTA" and a.location.criterion_id and a.term:
            parts = open_parts.setdefault(a.location.criterion_id, [])
            if a.term not in parts:
                parts.append(a.term)
    stale = stale or set()
    origins = test_origins or {}
    rank = {"experimental": 0, "qualificada": 1, "aprovado_humano": 2, "oficial": 3}
    origin_counts = dict.fromkeys(rank, 0)
    experimental_only: list[str] = []

    reqs: list[RequirementCoverage] = []
    auto_total = auto_ok = human = n_blocked = 0
    uncovered: list[str] = []
    partial: list[str] = []
    pending_approval: list[str] = []
    failures: list[FailureTriage] = []
    counts = {"passou": 0, "falhou": 0, "pendente": 0, "invalido": 0, "desatualizado": 0}
    for req in doc.requirements:
        items: list[CriterionCoverage] = []
        for c in req.criteria:
            status: Literal[
                "coberto",
                "coberto_parcial",
                "sem_teste",
                "avaliacao_humana",
                "bloqueado_critical",
                "nao_medido",
                "nao_aplicavel",
            ]
            note: str | None
            tests = by_crit.get(c.id, [])
            if c.id in na_reason:
                items.append(
                    CriterionCoverage(
                        criterion_id=c.id,
                        text=c.text,
                        status="nao_aplicavel",
                        note=f"não aplicável (marcado na spec): {na_reason[c.id]}",
                    )
                )
                ob_cov += [
                    ObligationCoverage(
                        id=o.id, criterion_id=c.id, decision=o.decision, status="nao_aplicavel"
                    )
                    for o in obs_by_crit.get(c.id, [])
                ]
                continue
            retained = [
                o
                for o in obs_by_crit.get(c.id, [])
                if o.decision in ("bloqueado", "pendente_revisao")
            ]
            atomic = [
                o
                for o in obs_by_crit.get(c.id, [])
                if o.decision == "liberado" and "propriedade_atomica" in o.reasons
            ]
            approved = approvals.get(c.id) if approvals is not None else None
            kind: TestKind | None = approved.decided if approved else kinds.get(c.id)
            approval: Literal["aprovada", "pendente", "nao_exigida"] = (
                "nao_exigida" if approvals is None else ("aprovada" if approved else "pendente")
            )
            mres: ManualResult | None = None
            if req.id in blocked_reqs or c.id in blocked_crit:
                status, note = "bloqueado_critical", "critério afetado por alerta Critical"
                n_blocked += 1
                approval = "nao_exigida" if approvals is None else "pendente"
            elif (approved and approved.decided == "manual") or (not tests and kind == "manual"):
                status = "avaliacao_humana"
                note = (approved.reason if approved else None) or manual_reason.get(c.id)
                human += 1
                mres = manual_results.get(c.id)
                counts[mres.status if mres else "pendente"] += 1
                if mres and mres.status == "falhou":
                    failures.append(
                        _triage(
                            c.id,
                            "manual",
                            mres.path,
                            not_run=None,
                            stale=False,
                            doubts=doubts.get(c.id, []),
                        )
                    )
            elif tests and (c.id in open_parts or retained or atomic):
                # Um teste que passa só nos casos inequívocos, ou só nas obrigações liberadas,
                # não valida o critério inteiro (REQ-13.2).
                status = "coberto_parcial"
                notes = []
                if c.id in open_parts:
                    notes.append(
                        "testado só nos casos inequívocos; fronteira não escrita na spec: "
                        + ", ".join(f'"{t}"' for t in open_parts[c.id])
                    )
                if retained:
                    notes.append(
                        "obrigações sem teste por estarem bloqueadas ou pendentes: "
                        + "; ".join(f'"{o.excerpt}" ({o.decision})' for o in retained)
                    )
                if atomic:
                    notes.append(
                        "propriedade atômica sem validação demonstrada (teste aprovado não "
                        "prova que os efeitos acontecem juntos ou nenhum acontece): "
                        + "; ".join(f'"{o.excerpt}"' for o in atomic)
                    )
                note = " | ".join(notes)
                auto_total += 1
                partial.append(c.id)
            elif tests and c.id in exc_crit:
                status = "coberto"
                note = "liberado por exceção humana: não conta como cobertura (D-HO-06)"
                auto_total += 1
            elif tests:
                status, note = "coberto", None
                auto_total += 1
                auto_ok += 1
                best = max(rank[origins.get(t.test_id, "experimental")] for t in tests)
                origin_counts[list(rank)[best]] += 1
                if best < rank["aprovado_humano"]:
                    experimental_only.append(c.id)
            elif not measured:
                status, note = "nao_medido", "nenhum teste executado nesta execução"
                auto_total += 1
            else:
                status, note = "sem_teste", None
                auto_total += 1
                uncovered.append(c.id)
            if status != "bloqueado_critical" and approval == "pendente":
                pending_approval.append(c.id)
            for t in tests:
                if t.outcome is TestOutcome.PASSED:
                    continue
                failures.append(
                    _triage(
                        c.id,
                        "automatico",
                        t.test_id,
                        not_run=(t.message or "") if t.outcome is TestOutcome.ERROR else None,
                        stale=c.id in stale,
                        doubts=doubts.get(c.id, []),
                    )
                )
            origin = _best_origin(tests, origins, rank) if tests else None
            all_passed = bool(tests) and all(t.outcome is TestOutcome.PASSED for t in tests)
            ob_cov += [
                _obligation_coverage(o, measured, tests, all_passed).model_copy(
                    update={"exception": o.id in exc_obs}
                )
                for o in obs_by_crit.get(c.id, [])
            ]
            if c.id in exc_crit:
                exceptions.append(c.id)
            items.append(
                CriterionCoverage(
                    criterion_id=c.id,
                    text=c.text,
                    status=status,
                    tests=tests,
                    note=note,
                    kind=kind,
                    approval=approval,
                    manual_result=mres,
                    open_parts=open_parts.get(c.id, []),
                    origin=origin,
                    extent=_extent(status, measured, mres),
                    maturity=_MATURITY.get(origin) if origin else None,
                    exception=c.id in exc_crit,
                )
            )
        reqs.append(RequirementCoverage(requirement_id=req.id, title=req.title, criteria=items))
    if measured:
        summary = f"{auto_ok} de {auto_total} automatizáveis completamente cobertos"
        summary += _origin_clause(auto_ok, origin_counts, suite)
    else:
        summary = f"não medida: nenhum teste executado ({auto_total} automatizáveis)"
    if partial:
        summary += f"; {len(partial)} com teste parcial"
    summary += f"; {human} para avaliação humana"
    if n_blocked:
        summary += f"; {n_blocked} bloqueados por alerta Critical"
    if exceptions:
        summary += f"; {len(exceptions)} liberados por exceção humana (não contam como cobertura)"
    manual_summary = None
    if human:
        manual_summary = (
            f"{human} cenários manuais: {counts['passou']} passaram, {counts['falhou']} "
            f"falharam, {counts['pendente']} aguardando execução humana"
        )
        if counts["invalido"]:
            manual_summary += f", {counts['invalido']} sem evidência válida"
        if counts["desatualizado"]:
            manual_summary += f", {counts['desatualizado']} desatualizados"
    applicable = [o for o in ob_cov if o.status != "nao_aplicavel"]
    totals = {
        "aplicaveis": len(applicable),
        "verificadas": sum(o.status == "verificada" and not o.exception for o in applicable),
        "bloqueadas": sum(o.status == "bloqueada" for o in applicable),
        "pendentes": sum(o.status == "pendente" for o in applicable),
    }
    unproven = sum(o.status == "propriedade_nao_validada" for o in applicable)
    if unproven:
        totals["propriedade_nao_validada"] = unproven
    by_exception = sum(o.exception for o in applicable)
    if by_exception:
        totals["excecao_humana"] = by_exception
    totals["nao_testadas"] = (
        totals["aplicaveis"]
        - sum(totals[k] for k in ("verificadas", "bloqueadas", "pendentes"))
        - unproven
        - sum(o.exception and o.status == "verificada" for o in applicable)
    )
    return CoverageReport(
        schema_version="1.3",
        obligations=ob_cov,
        obligation_totals=totals if ob_cov else {},
        not_applicable=sorted(na_reason),
        exception_criteria=sorted(exceptions),
        spec_sha256=doc.sha256,
        requirements=reqs,
        automatable_total=auto_total,
        automatable_with_test=auto_ok,
        human_review=human,
        blocked=n_blocked,
        uncovered_criteria=uncovered,
        measured=measured,
        partial_criteria=partial,
        tests_without_criterion=orphan,
        summary=summary,
        manual_summary=manual_summary,
        pending_approval=pending_approval,
        failures=failures,
        suite=suite,
        origin_counts=origin_counts,
        experimental_only=experimental_only,
    )


_MATURITY: dict[str, Literal["experimental", "qualificada", "aprovada_humano", "oficial"]] = {
    "experimental": "experimental",
    "qualificada": "qualificada",
    "aprovado_humano": "aprovada_humano",
    "oficial": "oficial",
}


# DV-17: cenários da propriedade atômica (os mesmos pedidos na geração) e palavras do nome do
# teste que indicam a implementação de cada um. Associação por nome = implementado, nunca
# validado.
ATOMIC_SCENARIOS: dict[str, tuple[str, ...]] = {
    "os dois efeitos": ("dois_efeitos", "ambos", "both"),
    "falha do segundo efeito": ("falha_segundo", "segundo_efeito", "second"),
    "falha do primeiro efeito": ("falha_primeiro", "primeiro_efeito", "first"),
    "falha parcial": ("falha_parcial", "partial"),
    "desfazimento (rollback)": ("rollback", "desfaz"),
    "nenhuma alteração": ("nenhuma_alteracao", "sem_alteracao", "no_change", "nada_muda"),
}


def _slug(text: str) -> str:
    table = str.maketrans("áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ", "aaaaeeiooouc" + "aaaaeeiooouc")
    return re.sub(r"[^a-z0-9]+", "_", text.translate(table).casefold())


def _obligation_coverage(
    o: Obligation, measured: bool, tests: list[TestResult], all_passed: bool
) -> ObligationCoverage:
    status = _obligation_status(o.decision, measured, tests, all_passed)
    if o.decision != "liberado" or "propriedade_atomica" not in o.reasons:
        return ObligationCoverage(
            id=o.id, criterion_id=o.criterion_id, decision=o.decision, status=status
        )
    scenarios = []
    for name, words in ATOMIC_SCENARIOS.items():
        hits = [t.test_id for t in tests if any(w in _slug(f"{t.test_id} {t.name}") for w in words)]
        scenarios.append(
            ScenarioCoverage(name=name, state="implementado" if hits else "proposto", tests=hits)
        )
    return ObligationCoverage(
        id=o.id,
        criterion_id=o.criterion_id,
        decision=o.decision,
        status="propriedade_nao_validada" if status == "verificada" else status,
        property="atomica",
        scenarios=scenarios,
    )


def _obligation_status(
    decision: str, measured: bool, tests: list[TestResult], all_passed: bool
) -> Literal["verificada", "falhou", "nao_testada", "nao_medida", "bloqueada", "pendente"]:
    if decision == "bloqueado":
        return "bloqueada"
    if decision == "pendente_revisao":
        return "pendente"
    if not measured:
        return "nao_medida"
    if not tests:
        return "nao_testada"
    return "verificada" if all_passed else "falhou"


def _extent(
    status: str, measured: bool, manual: ManualResult | None
) -> Literal["nao_medida", "sem_cobertura", "parcial", "integral"]:
    if status == "avaliacao_humana":
        return "integral" if manual is not None and manual.status == "passou" else "sem_cobertura"
    if status == "coberto":
        return "integral"
    if status == "coberto_parcial":
        return "parcial"
    if not measured or status == "nao_medido":
        return "nao_medida"
    return "sem_cobertura"


def _best_origin(
    tests: list[TestResult], origins: dict[str, str], rank: dict[str, int]
) -> Literal["experimental", "qualificada", "aprovado_humano", "oficial"]:
    best = max(rank[origins.get(t.test_id, "experimental")] for t in tests)
    return ("experimental", "qualificada", "aprovado_humano", "oficial")[best]


def _origin_clause(covered: int, counts: dict[str, int], suite: str) -> str:
    """P-04: deixa claro se a cobertura vem de testes experimentais ou oficiais."""
    if not covered:
        return ""
    if counts["oficial"] == covered:
        return " por testes oficiais"
    if suite != "oficial" and counts["aprovado_humano"] == covered:
        return " por testes aprovados por pessoa (suíte não oficial)"
    if suite != "oficial":
        qual = (
            f"{counts['qualificada']} qualificados pelo SDQE, " if counts.get("qualificada") else ""
        )
        return (
            f" por testes experimentais ({qual}{counts['aprovado_humano']} com teste aprovado "
            "por pessoa; suíte não oficial)"
        )
    return (
        f" ({counts['oficial']} por testes oficiais, "
        f"{covered - counts['oficial']} ainda sem aprovação oficial)"
    )


def tests_by_criterion(project: Project, adapter: TechAdapter) -> dict[str, list[str]]:
    """Procura IDs de critério nos arquivos de teste do projeto."""
    found: dict[str, list[str]] = {}
    seen: set[Path] = set()
    for rel in sorted({project.config.generated_tests_dir, *project.test_paths}):
        base = project.inside(rel)
        if not base.exists():
            continue
        for f in iter_files(base, project.root):
            if f in seen or f.suffix not in adapter.source_suffixes:
                continue
            seen.add(f)
            text = f.read_text(encoding="utf-8", errors="replace")
            for cid in criterion_ids_in(text):
                found.setdefault(cid, []).append(f.relative_to(project.root).as_posix())
    return found


def prd_rules_changed(before: PrdDocument | None, after: PrdDocument | None) -> list[str]:
    """Regras do PRD adicionadas, alteradas ou removidas entre duas versões."""
    if before is None or after is None:
        return []
    old = {r.id: r.sha256 for r in before.rules}
    new = {r.id: r.sha256 for r in after.rules}
    return sorted(rid for rid in old.keys() | new.keys() if old.get(rid) != new.get(rid))


def impact(
    before: SpecDocument,
    after: SpecDocument,
    test_index: dict[str, list[str]],
    previous: InputVersions,
    current: InputVersions,
    prd_changed: list[str] | None = None,
) -> ImpactReport:
    req_changes: list[RequirementChange] = []
    crit_changes: list[CriterionChange] = []
    old_reqs = {r.id: r for r in before.requirements}
    new_reqs = {r.id: r for r in after.requirements}
    old_crit = {c.id: (r.id, c.text) for r, c in before.all_criteria()}
    new_crit = {c.id: (r.id, c.text) for r, c in after.all_criteria()}

    def tests_for(cids: list[str]) -> list[str]:
        return sorted({t for cid in cids for t in test_index.get(cid, [])})

    for rid in sorted(old_reqs.keys() | new_reqs.keys()):
        o, n = old_reqs.get(rid), new_reqs.get(rid)
        if o and not n:
            req_changes.append(
                RequirementChange(
                    requirement_id=rid,
                    change=ChangeKind.REMOVED,
                    tests_to_review=tests_for([c.id for c in o.criteria]),
                )
            )
        elif n and not o:
            req_changes.append(RequirementChange(requirement_id=rid, change=ChangeKind.ADDED))
        elif o and n:
            fields = [f for f in ("title", "description", "kind") if getattr(o, f) != getattr(n, f)]
            if fields:
                # Mudou o contexto do requisito: todos os testes dos seus critérios são revistos.
                req_changes.append(
                    RequirementChange(
                        requirement_id=rid,
                        change=ChangeKind.CHANGED,
                        fields_changed=fields,
                        tests_to_review=tests_for([c.id for c in n.criteria]),
                    )
                )
    for cid in sorted(old_crit.keys() | new_crit.keys()):
        o_c, n_c = old_crit.get(cid), new_crit.get(cid)
        if o_c and not n_c:
            crit_changes.append(
                CriterionChange(
                    criterion_id=cid,
                    requirement_id=o_c[0],
                    change=ChangeKind.REMOVED,
                    before=o_c[1],
                    tests_to_review=tests_for([cid]),
                )
            )
        elif n_c and not o_c:
            tests = tests_for([cid])
            crit_changes.append(
                CriterionChange(
                    criterion_id=cid,
                    requirement_id=n_c[0],
                    change=ChangeKind.ADDED,
                    after=n_c[1],
                    tests_to_review=tests,
                    coverage_gap=not tests,
                )
            )
        elif o_c and n_c and o_c != n_c:
            crit_changes.append(
                CriterionChange(
                    criterion_id=cid,
                    requirement_id=n_c[0],
                    change=ChangeKind.CHANGED,
                    before=o_c[1] if o_c[1] != n_c[1] else None,
                    after=n_c[1] if o_c[1] != n_c[1] else None,
                    tests_to_review=tests_for([cid]),
                )
            )
    all_tests = sorted(
        {t for c in req_changes for t in c.tests_to_review}
        | {t for c in crit_changes for t in c.tests_to_review}
    )
    prd_changed = prd_changed or []
    revalidate = {c.criterion_id for c in crit_changes if c.change is not ChangeKind.REMOVED}
    for rc in req_changes:
        if rc.change is ChangeKind.CHANGED and (req := after.requirement(rc.requirement_id)):
            revalidate |= {c.id for c in req.criteria}
    for req in after.requirements:
        if set(req.prd_rules) & set(prd_changed):
            revalidate |= {c.id for c in req.criteria}
    return ImpactReport(
        previous=previous,
        current=current,
        requirements=req_changes,
        criteria=crit_changes,
        tests_to_review=all_tests,
        unchanged=not req_changes and not crit_changes and not prd_changed,
        prd_rules_changed=prd_changed,
        criteria_to_revalidate=sorted(revalidate),
    )
