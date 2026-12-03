"""Agente 4 — Analisador de Cobertura e Impacto (RF04 e RF05). Lógica programada.

Escolhas de implementação:

* Um teste verifica um critério quando o ID do critério aparece no nome do teste
  (``test_ca_001_...`` ou ``"CA-001 ..."``). Isso vale para testes gerados e para testes
  escritos à mão, o que permite que a equipe de SDD participe da mesma rastreabilidade.
* Um critério conta como "avaliação humana" quando o gerador o marcou como não
  automatizável e não há teste com seu ID.
* Critérios de requisitos com alerta ``Critical`` aparecem como ``bloqueado_critical`` e
  ficam fora do denominador de automatizáveis, com contagem própria.
* O impacto compara duas versões da especificação pelos IDs (RF05). Os testes a revisar
  são encontrados procurando os IDs nos arquivos de teste do projeto.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from sdqe.adapters.base import TechAdapter, criterion_ids_in
from sdqe.contracts import (
    AnalysisReport,
    ChangeKind,
    CoverageReport,
    CriterionChange,
    CriterionCoverage,
    ExecutionReport,
    GenerationReport,
    ImpactReport,
    InputVersions,
    RequirementChange,
    RequirementCoverage,
    SpecDocument,
    TestResult,
)
from sdqe.project import Project, iter_files


def coverage(
    doc: SpecDocument,
    analysis: AnalysisReport,
    generation: GenerationReport | None,
    execution: ExecutionReport | None,
) -> CoverageReport:
    by_crit: dict[str, list[TestResult]] = {}
    orphan: list[str] = []
    known = {c.id for _, c in doc.all_criteria()}
    for r in execution.results if execution else []:
        ids = [i for i in r.criterion_ids if i in known]
        if not ids:
            orphan.append(r.test_id)
        for cid in ids:
            by_crit.setdefault(cid, []).append(r)
    manual: dict[str, str] = {}
    for f in generation.files if generation else []:
        for p in f.criteria:
            if not p.automatable:
                manual[p.criterion_id] = p.reason or ""
    blocked = set(analysis.blocked_requirements)

    reqs: list[RequirementCoverage] = []
    auto_total = auto_ok = human = n_blocked = 0
    uncovered: list[str] = []
    for req in doc.requirements:
        items: list[CriterionCoverage] = []
        for c in req.criteria:
            status: Literal["coberto", "sem_teste", "avaliacao_humana", "bloqueado_critical"]
            note: str | None
            tests = by_crit.get(c.id, [])
            if req.id in blocked:
                status, note = "bloqueado_critical", "requisito com alerta Critical"
                n_blocked += 1
            elif tests:
                status, note = "coberto", None
                auto_total += 1
                auto_ok += 1
            elif c.id in manual:
                status, note = "avaliacao_humana", manual[c.id]
                human += 1
            else:
                status, note = "sem_teste", None
                auto_total += 1
                uncovered.append(c.id)
            items.append(
                CriterionCoverage(
                    criterion_id=c.id, text=c.text, status=status, tests=tests, note=note
                )
            )
        reqs.append(RequirementCoverage(requirement_id=req.id, title=req.title, criteria=items))
    summary = f"{auto_ok} de {auto_total} automatizáveis; {human} para avaliação humana"
    if n_blocked:
        summary += f"; {n_blocked} bloqueados por alerta Critical"
    return CoverageReport(
        spec_sha256=doc.sha256,
        requirements=reqs,
        automatable_total=auto_total,
        automatable_with_test=auto_ok,
        human_review=human,
        blocked=n_blocked,
        uncovered_criteria=uncovered,
        tests_without_criterion=orphan,
        summary=summary,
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


def impact(
    before: SpecDocument,
    after: SpecDocument,
    test_index: dict[str, list[str]],
    previous: InputVersions,
    current: InputVersions,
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
    return ImpactReport(
        previous=previous,
        current=current,
        requirements=req_changes,
        criteria=crit_changes,
        tests_to_review=all_tests,
        unchanged=not req_changes and not crit_changes,
    )
