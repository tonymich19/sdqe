"""Seleção da execução de cada indicador, tentativa mais recente e histórico de Critical (RF-007).

* Produtora: execução cujo comando produz o indicador. Candidata: produtora com o artefato
  do indicador válido. Execução com artefato ausente ou inválido nunca é selecionada; ela
  só aparece em ``latest_attempt`` (e, se for posterior, em ``newer_failed_attempts``).
* Seleção: a candidata mais recente cujos hashes exigidos conferem com a referência,
  preferindo completa a incompleta (freshness ``atual``). Sem nenhuma que confira, a
  candidata mais recente com a mesma preferência (``desatualizado``).
* Histórico: cada medição ``critico`` vira um registro com os itens que levaram a
  ``critico``. Um item só fica resolvido por revalidação (medição posterior disponível e
  atual que contém o item e não o conta como crítico) ou por alteração da spec (impact.json
  posterior com o item ``removido`` e item ausente da spec de referência).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from sdqe.contracts import ImpactReport
from sdqe.contracts.indicators import CriticalRecord, LatestAttempt, Resolution
from sdqe.indicadores.calculos import Measurement
from sdqe.indicadores.documento import Registry
from sdqe.indicadores.leitura import Run

BASE = ["spec_sha256", "app_sha256", "tests_sha256", "config_sha256"]
APPROVALS = ["approvals_sha256", "test_approvals_sha256", "suite_approval_sha256"]
PRD = ["prd_sha256", "prd_decisions_sha256"]


def required_inputs(indicator: str, reference: dict[str, str | None]) -> list[str]:
    prd = PRD if reference.get("prd_sha256") else []
    table = {
        "specification_quality": ["spec_sha256", "config_sha256", *prd],
        "requirement_coverage": ["spec_sha256", "tests_sha256", "config_sha256", *APPROVALS],
        "specification_compliance": [
            *BASE,
            *APPROVALS,
            "manual_results_sha256",
            "failure_reviews_sha256",
            "traceability_sha256",
        ],
        "test_pass_rate": ["app_sha256", "tests_sha256", "config_sha256"],
        "code_mutation_score": [
            "app_sha256",
            "tests_sha256",
            "config_sha256",
            "equivalences_sha256",
        ],
        "specification_mutation_score": [
            *BASE,
            "spec_equivalences_sha256",
            "traceability_sha256",
            "spec_mutants_sha256",
        ],
        "quality_gate": [*BASE, *APPROVALS, "manual_results_sha256", *prd],
        # 1.1 (RF-016 do M4.0): não é indicador; segue as mesmas regras de seleção.
        "change_impact": ["spec_sha256", "config_sha256", *prd],
    }
    return table[indicator]


ARTIFACT = {
    "specification_quality": "analysis",
    "requirement_coverage": "coverage",
    "specification_compliance": "coverage",
    "test_pass_rate": "execution",
    "code_mutation_score": "mutation",
    "specification_mutation_score": "spec_mutation",
    "quality_gate": "manifest",
    "change_impact": "impact",
}


def is_producer(indicator: str, run: Run) -> bool:
    produced = set(run.manifest.artifacts) | set(run.steps)
    if indicator == "specification_quality":
        return "analysis" in produced or run.command in ("ciclo", "analisar")
    if indicator in ("requirement_coverage", "specification_compliance", "test_pass_rate"):
        return run.command == "ciclo" and run.steps.get("execution") != "pulado"
    if indicator == "code_mutation_score":
        return "mutation" in produced or run.command == "mutar"
    if indicator == "specification_mutation_score":
        return "spec_mutation" in produced or run.command == "mutar-spec"
    if indicator == "change_impact":
        return "impact" in run.manifest.artifacts
    return run.command == "ciclo"


def mismatched(run: Run, keys: list[str], reference: dict[str, str | None]) -> list[str]:
    return [k for k in keys if run.inputs.get(k) != reference.get(k)]


def artifact_availability(indicator: str, run: Run) -> str:
    status = run.load(ARTIFACT[indicator]).status
    if status != "ok":
        return status
    return "disponivel" if run.complete else "incompleto"


@dataclass
class Selection:
    selected: Run | None
    freshness: str | None
    mismatched: list[str]
    producers: list[Run]
    candidates: list[Run]
    latest_attempt: LatestAttempt | None
    newer_failed: list[str] = field(default_factory=list)
    any_invalid: bool = False


def select(indicator: str, runs: list[Run], reference: dict[str, str | None]) -> Selection:
    keys = required_inputs(indicator, reference)
    producers = [r for r in runs if is_producer(indicator, r)]
    candidates = [r for r in producers if r.load(ARTIFACT[indicator]).status == "ok"]
    matching = [r for r in candidates if not mismatched(r, keys, reference)]

    def pick(pool: list[Run]) -> Run | None:
        complete = [r for r in pool if r.complete]
        return (complete or pool)[-1] if pool else None

    chosen = pick(matching)
    freshness = "atual" if chosen else None
    if chosen is None:
        chosen = pick(candidates)
        freshness = "desatualizado" if chosen else None
    after = [r for r in producers if chosen is None or r.order > chosen.order]
    latest = None
    if after:
        last = after[-1]
        latest = LatestAttempt(
            run_id=last.run_id,
            finished_at=last.finished_at,
            run_status="completa" if last.complete else "incompleta",
            artifact_availability=artifact_availability(indicator, last),  # type: ignore[arg-type]
            mismatched_inputs=mismatched(last, keys, reference),
        )
    failed = [
        r.run_id for r in after if not r.complete or r.load(ARTIFACT[indicator]).status != "ok"
    ]
    return Selection(
        selected=chosen,
        freshness=freshness,
        mismatched=mismatched(chosen, keys, reference) if chosen else [],
        producers=producers,
        candidates=candidates,
        latest_attempt=latest,
        newer_failed=failed if chosen is not None else [],
        any_invalid=any(r.load(ARTIFACT[indicator]).status == "invalido" for r in producers),
    )


def _impact_removals(runs: list[Run], after: Run, reg: Registry) -> dict[str, tuple[Run, str]]:
    """item removido -> (execução, evidência), do impact.json posterior mais antigo."""
    out: dict[str, tuple[Run, str]] = {}
    for r in runs:
        if r.order <= after.order or r.load("impact").status != "ok":
            continue
        rep: ImpactReport = r.load("impact").model
        aid = None
        for k, c in enumerate(rep.criteria):
            if c.change.value == "removido" and c.criterion_id not in out:
                aid = aid or reg.artifact(r, "impact")
                out[c.criterion_id] = (r, reg.evidence(aid, f"/criteria/{k}"))
        for k, q in enumerate(rep.requirements):
            if q.change.value == "removido" and q.requirement_id not in out:
                aid = aid or reg.artifact(r, "impact")
                out[q.requirement_id] = (r, reg.evidence(aid, f"/requirements/{k}"))
    return out


def history(
    indicator: str,
    sel: Selection,
    measure: Callable[[Run], Measurement],
    runs: list[Run],
    reference: dict[str, str | None],
    spec_ids: set[str] | None,
    reg: Registry,
) -> list[CriticalRecord]:
    keys = required_inputs(indicator, reference)
    measured = [(r, measure(r)) for r in sel.candidates]
    out: list[CriticalRecord] = []
    for i, (run, m) in enumerate(measured):
        if m.classification != "critico":
            continue
        items = sorted(set(m.critical_items))
        resolved: dict[str, tuple[str, Run, str | None]] = {}
        for later_run, later in measured[i + 1 :]:
            if later.availability != "disponivel" or mismatched(later_run, keys, reference):
                continue
            for item in items:
                if item in resolved:
                    continue
                seen = later.observed is None or item in later.observed
                if seen and item not in later.critical_items:
                    resolved[item] = ("revalidado", later_run, later.item_evidence.get(item))
        removals = _impact_removals(runs, run, reg) if spec_ids is not None else {}
        for item in items:
            if item not in resolved and item in removals and item not in (spec_ids or set()):
                r, eid = removals[item]
                resolved[item] = ("especificacao_alterada", r, eid)
        resolution = None
        if items and all(it in resolved for it in items):
            kinds = {resolved[it][0] for it in items}
            last = max((resolved[it][1] for it in items), key=lambda r: r.order)
            resolution = Resolution(
                kind=kinds.pop() if len(kinds) == 1 else "misto",  # type: ignore[arg-type]
                run_id=last.run_id,
                items=items,
                evidence=sorted({e for it in items if (e := resolved[it][2])}),
            )
        out.append(
            CriticalRecord(
                run_id=run.run_id,
                finished_at=run.finished_at,
                items=items,
                resolved=resolution is not None,
                resolution=resolution,
            )
        )
    return out
