"""Cálculo de cada indicador a partir de uma execução (RF-001 a RF-006 da spec do M1).

Cada função recebe a execução (fonte primária) e devolve uma ``Measurement``. Todos os
artefatos usados vêm dessa execução; a única fonte complementar é o ``test_quality.json`` de
``sdqe qualificar`` no Test Pass Rate, e só quando os hashes conferem (RF-004).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from sdqe.contracts import (
    AnalysisReport,
    CoverageReport,
    CriterionCoverage,
    ExecutionReport,
    ManualExecutionReport,
    ManualResult,
    MutationReport,
    PrdAnalysisReport,
)
from sdqe.contracts.indicators import (
    Bounds,
    Breakdown,
    Complementary,
    Detail,
    Item,
    Metric,
    Reason,
)
from sdqe.contracts.reviews import HumanRecordsReport
from sdqe.contracts.spec_mutation import SpecMutationReport
from sdqe.contracts.test_quality import TestQualityReport
from sdqe.indicadores import detalhe
from sdqe.indicadores.documento import Registry
from sdqe.indicadores.leitura import NOT_DONE, Run

REVISED = ("aprovado_humano", "oficial")


@dataclass
class Measurement:
    run: Run
    availability: str = "disponivel"
    availability_reason: Reason | None = None
    classification: str | None = None
    metric: Metric | None = None
    secondary: list[Metric] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)
    items: list[Item] = field(default_factory=list)
    reasons: list[Reason] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    critical_items: list[str] = field(default_factory=list)
    observed: set[str] | None = field(default_factory=set)  # None: todo código é observado
    item_evidence: dict[str, str] = field(default_factory=dict)
    artifacts: list[str] = field(default_factory=list)
    complementary: list[Complementary] = field(default_factory=list)
    gate: Any = None
    breakdown: Breakdown | None = None
    gate_context: Detail | None = None


def detail(
    reg: Registry,
    dtype: str,
    roles: dict[str, tuple[str, str] | None],
    **entries: list[dict[str, Any]] | None,
) -> Detail:
    """Detalhe 1.1: ``roles`` dá, por papel, (artefato, ponteiro) do objeto de origem."""
    sources: dict[str, tuple[str, Any] | None] = {}
    for role, where in roles.items():
        if where is None:
            sources[role] = None
            continue
        aid, ptr = where
        sources[role] = (reg.evidence(aid, ptr), reg.pointed(aid, ptr))
    return Detail.model_validate(detalhe.build(dtype, sources, **entries))


def pct(num: int, den: int) -> float | None:
    if den <= 0:
        return None
    value = (Decimal(num) * 100 / Decimal(den)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return float(value)


def metric(
    name: str,
    label: str,
    num: int | None,
    den: int | None,
    evidence: list[str],
    *,
    inferred: bool = False,
    bounds: Bounds | None = None,
) -> Metric:
    value = pct(num, den) if num is not None and den is not None else None
    display = "N/A" if value is None else f"{value:.1f}".replace(".", ",") + "%"
    return Metric(
        name=name,
        label=label,
        value=value,
        numerator=num if value is not None else None,
        denominator=den,
        display=display,
        inferred=inferred,
        bounds=bounds,
        evidence=evidence if value is not None else [],
    )


def empty_metric(name: str, label: str) -> Metric:
    return metric(name, label, None, None, [])


def reason(
    code: str, message: str, items: list[str] | None = None, ev: list[str] | None = None
) -> Reason:
    return Reason(code=code, message=message, items=sorted(set(items or [])), evidence=ev or [])


def unavailable(m: Measurement, availability: str, code: str, message: str) -> Measurement:
    m.availability = availability
    m.availability_reason = reason(code, message)
    m.classification = None
    return m


# ------------------------------------------------------------------ Specification Quality


def specification_quality(run: Run, reg: Registry) -> Measurement:  # noqa: PLR0915
    m = Measurement(run, metric=empty_metric("validation_readiness", "Validation Readiness"))
    rep: AnalysisReport = run.load("analysis").model
    aid = reg.artifact(run, "analysis")
    m.artifacts.append(aid)
    # 0.2.0: critério marcado como não aplicável na spec sai do denominador (REQ-14).
    found = [c for c in rep.criteria_found if c not in set(rep.not_applicable_criteria)]
    blocked = sorted(set(rep.blocked_criteria) & set(found))
    criticals: list[str] = []
    critical_ev: list[str] = []
    global_ev: list[str] = []
    warnings: list[str] = []
    warning_ev: list[str] = []
    severity = {"Critical": 0, "Warning": 0, "Info": 0}
    for i, al in enumerate(rep.alerts):
        eid = reg.evidence(aid, f"/alerts/{i}", line=al.location.line)
        severity[al.severity.value] += 1
        m.items.append(
            Item(
                id=al.id,
                kind="alerta",
                state=al.severity.value,
                evidence=[eid],
                detail=detail(reg, "alerta", {"alerta": (aid, f"/alerts/{i}")}),
            )
        )
        target = al.location.criterion_id or al.location.requirement_id
        if al.severity.value == "Critical":
            if target:
                criticals.append(target)
                critical_ev.append(eid)
            else:
                global_ev.append(eid)
        elif al.severity.value == "Warning":
            warnings.append(al.id)
            warning_ev.append(eid)
    problems = 0
    for f in rep.findings:
        # Problema Critical do motor (conflito entre fontes, trecho fabricado) pesa como o
        # alerta Critical: o canal não esconde o achado (DEF-ACH-001).
        if f.origin == "problema" and f.severity == "Critical" and f.criterion_id:
            eid = reg.evidence(aid, f"/{f.ref}")
            problems += 1
            m.items.append(
                Item(
                    id=f.id,
                    kind="alerta",
                    state=f.severity,
                    evidence=[eid],
                    detail=detail(reg, "problema", {"problema": (aid, f"/{f.ref}")}),
                )
            )
            criticals.append(f.criterion_id)
            critical_ev.append(eid)
    if criticals:
        m.reasons.append(reason("critical", "alerta Critical na spec", criticals, critical_ev))
    if global_ev:
        m.reasons.append(
            reason("critical_global", "alerta Critical sem requisito nem critério", [], global_ev)
        )
    if warnings:
        m.reasons.append(reason("warning", "alertas Warning na spec", warnings, warning_ev))
    premature: list[str] = []
    prd = run.load("prd_analysis")
    if prd.status == "ok":
        pr: PrdAnalysisReport = prd.model
        pid = reg.artifact(run, "prd_analysis")
        m.artifacts.append(pid)
        if pr.pending_rules:
            m.reasons.append(
                reason(
                    "prd_regra_pendente",
                    "regra do PRD com dúvida aberta",
                    pr.pending_rules,
                    [reg.evidence(pid, "/pending_rules")],
                )
            )
        if pr.premature_spec:
            premature = list(pr.premature_spec)
            m.reasons.append(
                reason(
                    "spec_prematura",
                    "spec escrita a partir de regra pendente",
                    premature,
                    [reg.evidence(pid, "/premature_spec")],
                )
            )
    if rep.semantic_review != "executada":
        m.reasons.append(
            reason(
                "somente_estrutural",
                f"revisão semântica {rep.semantic_review}",
                [],
                [reg.evidence(aid, "/semantic_review")],
            )
        )
    seen: set[str] = set()
    for i, cid in enumerate(rep.blocked_criteria):
        # 1.1 (RF-013 do M4.0): o critério bloqueado vira item; não muda classificação nem métrica.
        if cid in blocked and cid not in seen:
            seen.add(cid)
            ev = reg.evidence(aid, f"/blocked_criteria/{i}")
            m.items.append(Item(id=cid, kind="criterio", state="bloqueado", evidence=[ev]))
    m.counts = {
        "criteria": len(found),
        "blocked": len(blocked),
        "alerts": len(rep.alerts),
        "critical": severity["Critical"],
        "warning": severity["Warning"],
        "info": severity["Info"],
        "critical_problems": problems,
    }
    m.critical_items = sorted(
        set(criticals + premature + (["critical_global"] if global_ev else []))
    )
    m.observed = set(found) | set(rep.requirements_found) | {"critical_global"}
    if criticals or global_ev or premature:
        m.classification = "critico"
    elif warnings or any(r.code in ("prd_regra_pendente", "somente_estrutural") for r in m.reasons):
        m.classification = "atencao"
    else:
        m.classification = "adequado"
    if not found:
        return unavailable(m, "disponivel", "sem_criterios", "a spec não tem critérios")
    m.metric = metric(
        "validation_readiness",
        "Validation Readiness",
        len(found) - len(blocked),
        len(found),
        [reg.evidence(aid, "/criteria_found"), reg.evidence(aid, "/blocked_criteria")],
    )
    return m


# ------------------------------------------------------------------ cobertura (comum)


def _criteria(cov: CoverageReport) -> list[tuple[str, CriterionCoverage]]:
    return [
        (f"/requirements/{i}/criteria/{j}", cc)
        for i, rc in enumerate(cov.requirements)
        for j, cc in enumerate(rc.criteria)
        if cc.status != "nao_aplicavel"  # 0.2.0: fora do denominador (REQ-14)
    ]


def _criterion_roles(aid: str, ptr: str) -> dict[str, tuple[str, str] | None]:
    return {"requisito": (aid, ptr.rsplit("/criteria/", 1)[0]), "criterio": (aid, ptr)}


def _measured(run: Run, m: Measurement) -> tuple[bool | None, bool]:
    """(measured, inferido). None = não dá para saber (CA-014)."""
    cov = run.load("coverage")
    if isinstance(cov.raw, dict) and "measured" in cov.raw:
        return bool(cov.model.measured), False
    ex = run.load("execution")
    if ex.status != "ok":
        return None, False
    return bool(ex.model.results), True


def _evidence_level(cc: CriterionCoverage) -> Literal["experimental", "revisada"] | None:
    if not cc.tests:
        return None
    return "revisada" if cc.origin in REVISED else "experimental"


def requirement_coverage(run: Run, reg: Registry) -> Measurement:  # noqa: PLR0915
    m = Measurement(run, metric=empty_metric("requirement_coverage", "Requirement Coverage"))
    m.secondary = [empty_metric("reviewed_coverage", "Reviewed Coverage")]
    cov: CoverageReport = run.load("coverage").model
    aid = reg.artifact(run, "coverage")
    m.artifacts.append(aid)
    measured, inferred = _measured(run, m)
    if measured is None:
        return unavailable(
            m,
            "invalido",
            "measured_desconhecido",
            "coverage.json sem measured e sem execution.json válido",
        )
    if inferred:
        m.artifacts.append(reg.artifact(run, "execution"))
    if not measured:
        return unavailable(m, "ausente", "cobertura_nao_medida", "nenhum teste foi executado")
    counts = dict.fromkeys(
        [
            "covered",
            "partial",
            "without_test",
            "blocked",
            "manual",
            "not_measured",
            "reviewed",
            "exception",
        ],
        0,
    )
    key = {
        "coberto": "covered",
        "coberto_parcial": "partial",
        "sem_teste": "without_test",
        "bloqueado_critical": "blocked",
        "avaliacao_humana": "manual",
        "nao_medido": "not_measured",
    }
    experimental = []
    exceptions: list[str] = []
    covered_by_exception = 0
    for ptr, cc in _criteria(cov):
        # Human Override (D-HO-06): critério com exceção fica elegível e nunca no numerador.
        excepted = cc.exception and cc.status == "coberto"
        if excepted:
            covered_by_exception += 1
        else:
            counts[key[cc.status]] += 1
        if cc.exception:
            exceptions.append(cc.criterion_id)
        level = _evidence_level(cc) if cc.status in ("coberto", "coberto_parcial") else None
        if cc.status == "coberto" and level == "revisada" and not excepted:
            counts["reviewed"] += 1
        if cc.status == "coberto" and level == "experimental" and not excepted:
            experimental.append(cc.criterion_id)
        eid = reg.evidence(aid, ptr)
        m.item_evidence[cc.criterion_id] = eid
        m.items.append(
            Item(
                id=cc.criterion_id,
                kind="criterio",
                state=cc.status,
                origin=cc.origin,
                evidence_level=level,
                evidence=[eid],
                detail=detail(reg, "criterio", _criterion_roles(aid, ptr)),
            )
        )
    counts["exception"] = len(exceptions)
    eligible = counts["covered"] + counts["partial"] + counts["without_test"] + covered_by_exception
    counts["eligible"] = eligible
    m.counts = counts
    m.observed = {cc.criterion_id for _, cc in _criteria(cov)}
    without = [i.id for i in m.items if i.state == "sem_teste"]
    partial = [i.id for i in m.items if i.state == "coberto_parcial"]
    if without:
        m.reasons.append(reason("criterio_sem_teste", "critério automatizável sem teste", without))
    if partial:
        m.reasons.append(reason("coberto_parcial", "teste só cobre os casos inequívocos", partial))
    if experimental:
        m.reasons.append(
            reason("evidencia_experimental", "coberto só com evidência experimental", experimental)
        )
    if exceptions:
        m.reasons.append(
            reason(
                "excecao_humana",
                "liberado por exceção humana: não conta como cobertura",
                exceptions,
            )
        )
        m.reasons.sort(key=lambda r: (r.code, r.items))
    m.critical_items = without
    m.classification = (
        "critico" if without else "atencao" if partial or experimental or exceptions else "adequado"
    )
    if eligible == 0:
        return unavailable(m, "disponivel", "sem_criterios_elegiveis", "nenhum critério elegível")
    ev = [reg.evidence(aid, "/requirements")]
    m.metric = metric(
        "requirement_coverage",
        "Requirement Coverage",
        counts["covered"],
        eligible,
        ev,
        inferred=inferred,
    )
    m.secondary = [
        metric(
            "reviewed_coverage",
            "Reviewed Coverage",
            counts["reviewed"],
            eligible,
            ev,
            inferred=inferred,
        )
    ]
    return m


# ------------------------------------------------------------------ Specification Compliance


def _manual_state(mr: ManualResult | None) -> tuple[str, list[str]]:
    if mr is None:
        return "nao_verificado", ["roteiro_ausente"]
    if mr.status == "passou":
        if (mr.evidence or "").strip() and (mr.executed_by or "").strip():
            return "conforme", []
        return "nao_verificado", ["roteiro_sem_evidencia"]
    return "nao_verificado", [f"roteiro_{mr.status}"]


def specification_compliance(run: Run, reg: Registry) -> Measurement:  # noqa: PLR0915
    m = Measurement(run, metric=empty_metric("proven_compliance", "Conformidade comprovada"))
    cov: CoverageReport = run.load("coverage").model
    aid = reg.artifact(run, "coverage")
    m.artifacts.append(aid)
    measured, _ = _measured(run, m)
    if measured is None:
        return unavailable(
            m,
            "invalido",
            "measured_desconhecido",
            "coverage.json sem measured e sem execution.json válido",
        )
    if not measured:
        return unavailable(m, "ausente", "cobertura_nao_medida", "nenhum teste foi executado")
    hr = run.load("registros_humanos")
    reviews: list[Any] = []
    links: list[Any] = []
    hid: str | None = None
    trace_ok = False
    verifiable = run.hashed("coverage", "registros_humanos") and hr.status == "ok"
    files = run.test_files
    if hr.status == "ok":
        rec: HumanRecordsReport = hr.model
        hid = reg.artifact(run, "registros_humanos")
        m.artifacts.append(hid)
        reviews = list(enumerate(rec.failure_reviews))
        links = list(enumerate(rec.traceability))
        trace_ok = rec.traceability_sha256 == run.inputs.get("traceability_sha256")
    else:
        m.limitations.append("registros_humanos_ausentes")
    probable: dict[str, tuple[str, str]] = {}
    for k, f in enumerate(cov.failures):
        probable.setdefault(f.criterion_id, (f.origin, reg.evidence(aid, f"/failures/{k}")))
    states: dict[str, int] = {}
    for ptr, cc in _criteria(cov):
        cid = cc.criterion_id
        ev = [reg.evidence(aid, ptr)]
        reasons: list[str] = []
        limitations: list[str] = []
        confirmed: str | None = None
        used_review, used_trace = -1, -1
        manual = cc.status == "avaliacao_humana" or cc.kind == "manual"
        failing: list[str] = []
        if manual:
            if cc.manual_result is not None and cc.manual_result.status == "falhou":
                failing = [cc.manual_result.path]
        else:
            failing = [t.test_id for t in cc.tests if t.outcome.value == "falhou"]
        if failing:
            valid = {}
            for k, r in reviews:
                if r.valid and r.criterion_id == cid and r.item in failing:
                    valid[r.item] = (r, k)
            codigo = [x for x in valid.values() if x[0].confirmed_origin == "codigo"]
            if codigo:
                state, (r, k) = "nao_conforme_confirmado", codigo[0]
            elif len(valid) < len(failing):
                state, r, k = "falha_em_investigacao", None, -1
            else:
                r, k = next(iter(valid.values()))
                state = "nao_verificado"
                reasons.append(
                    "teste_com_defeito" if r.confirmed_origin == "teste" else "spec_em_revisao"
                )
            if r is not None and hid is not None:
                confirmed = r.confirmed_origin
                used_review = k
                ev.append(reg.evidence(hid, f"/failure_reviews/{k}"))
        elif manual:
            state, reasons = _manual_state(cc.manual_result)
        elif cc.status in ("sem_teste", "nao_medido", "bloqueado_critical"):
            state, reasons = "nao_verificado", [cc.status]
        elif any(t.outcome.value == "nao_executou" for t in cc.tests):
            state, reasons = "nao_verificado", ["teste_nao_executou"]
        elif cc.status == "coberto_parcial":
            state = "conforme_parcial"
        elif _evidence_level(cc) != "revisada":
            state, reasons = "indicio_conformidade", ["evidencia_experimental"]
        else:
            match = [
                (k, ln)
                for k, ln in links
                if ln.origin == "pessoa"
                and cid in ln.criteria
                and ln.coverage.get(cid) == "completa"
                and any(ln.test in t.test_id for t in cc.tests)
            ]
            if not verifiable:
                state, reasons = "indicio_conformidade", ["evidencia_nao_verificavel"]
            elif not match:
                state, reasons = "indicio_conformidade", ["assercoes_nao_revisadas"]
            else:
                checks = [(k, _link_problem(ln, files, trace_ok)) for k, ln in match]
                good = [k for k, problem in checks if problem is None]
                if good and hid is not None:
                    state = "conforme"
                    used_trace = good[0]
                    ev.append(reg.evidence(hid, f"/traceability/{good[0]}"))
                else:
                    state, reasons = "indicio_conformidade", [str(checks[0][1])]
        if state == "conforme" and cc.exception:
            # Human Override (D-HO-06): exceção autorizada não é comprovação (Art. V).
            state, reasons = "indicio_conformidade", ["excecao_humana"]
            used_trace = -1
        prob = probable.get(cid) if failing else None
        if prob:
            ev.append(prob[1])
        states[state] = states.get(state, 0) + 1
        m.item_evidence[cid] = ev[0]
        m.items.append(
            Item(
                id=cid,
                kind="criterio",
                state=state,
                origin=cc.origin,
                evidence_level=_evidence_level(cc),
                probable_origin=prob[0] if prob else None,
                confirmed_origin=confirmed,
                inferred_fields=["probable_origin"] if prob else [],
                reasons=reasons,
                limitations=limitations,
                evidence=ev,
                detail=detail(
                    reg,
                    "criterio_conformidade",
                    _criterion_roles(aid, ptr),
                    traceability=_entries(reg, hid, "traceability", links, cid, used_trace),
                    failure_reviews=_entries(
                        reg, hid, "failure_reviews", reviews, cid, used_review
                    ),
                ),
            )
        )
    m.counts = {
        s: states.get(s, 0)
        for s in (
            "nao_conforme_confirmado",
            "falha_em_investigacao",
            "nao_verificado",
            "conforme_parcial",
            "indicio_conformidade",
            "conforme",
        )
    }
    m.counts["total"] = len(m.items)
    m.observed = {i.id for i in m.items}
    confirmed_ids = [i.id for i in m.items if i.state == "nao_conforme_confirmado"]
    investig = [i.id for i in m.items if i.state == "falha_em_investigacao"]
    if confirmed_ids:
        m.reasons.append(
            reason(
                "nao_conforme_confirmado", "não conformidade confirmada por pessoa", confirmed_ids
            )
        )
    if investig:
        m.reasons.append(
            reason("falha_em_investigacao", "falha sem revisão humana válida", investig)
        )
    pending = [
        i.id
        for i in m.items
        if i.state not in ("conforme", "nao_conforme_confirmado", "falha_em_investigacao")
    ]
    if pending:
        m.reasons.append(
            reason("conformidade_nao_comprovada", "critério sem conformidade comprovada", pending)
        )
    m.critical_items = confirmed_ids
    if confirmed_ids:
        m.classification = "critico"
    elif any(i.state != "conforme" for i in m.items):
        m.classification = "atencao"
    else:
        m.classification = "adequado"
    if not m.items:
        return unavailable(m, "disponivel", "sem_criterios", "a spec não tem critérios")
    m.metric = metric(
        "proven_compliance",
        "Conformidade comprovada",
        m.counts["conforme"],
        len(m.items),
        [reg.evidence(aid, "/requirements")],
    )
    return m


def _entries(
    reg: Registry, hid: str | None, name: str, rows: list[Any], cid: str, used: int
) -> list[dict[str, Any]] | None:
    """Registros humanos do critério (RF-013 do M4.0): todos aparecem, válidos ou não; só o
    usado no state tem used_for_state true. None quando não há registros_humanos.json."""
    if hid is None:
        return None
    out = []
    for k, rec in rows:
        mine = cid in rec.criteria if name == "traceability" else rec.criterion_id == cid
        if mine:
            ptr = f"/{name}/{k}"
            raw = reg.pointed(hid, ptr)
            out.append(
                detalhe.entry(reg.evidence(hid, ptr), raw, "criterio_conformidade", name, k == used)
            )
    return out


def _link_problem(ln: Any, files: dict[str, str] | None, trace_ok: bool) -> str | None:
    """Motivo pelo qual a revisão das asserções não sustenta "conforme" (RF-009), ou None."""
    if "sem_hash" in ln.invalid_reasons:
        return "rastreabilidade_nao_verificavel"
    if not ln.valid:
        return "rastreabilidade_desatualizada"
    executed = files.get(ln.test_file) if files is not None and ln.test_file else None
    if executed is None or executed != ln.test_sha256 or not trace_ok:
        return "rastreabilidade_incompativel"
    return None


# ------------------------------------------------------------------ Test Pass Rate


def _complement_check(
    q: Run, run: Run, ids: list[str], files: dict[str, str] | None
) -> tuple[str, list[str]]:
    """("ok" | "incompativel" | "nao_verificavel", testes com file_sha256 divergente)."""
    keys = ("app_sha256", "tests_sha256", "config_sha256")
    if any(q.inputs[k] != run.inputs[k] for k in keys):
        return "incompativel", []
    rep: TestQualityReport = q.load("test_quality").model
    used = [t for t in rep.tests if t.test_id in ids]
    if files is None or any(
        t.file is None or t.file_sha256 is None or t.file not in files for t in used
    ):
        return "nao_verificavel", []
    diverge = [t.test_id for t in used if files[t.file or ""] != t.file_sha256]
    return ("incompativel", diverge) if diverge else ("ok", [])


def _complement(
    run: Run, ids: list[str], qual_runs: list[Run], reg: Registry, m: Measurement
) -> TestQualityReport | None:
    keys = ("app_sha256", "tests_sha256", "config_sha256")
    valid = [q for q in qual_runs if q.load("test_quality").status == "ok"]
    files = run.test_files
    match = None
    outcomes: list[tuple[str, list[str]]] = []
    for q in reversed(valid):
        outcome = _complement_check(q, run, ids, files)
        if outcome[0] == "ok":
            match = q
            break
        outcomes.append(outcome)
    if match is None:
        if any(kind == "nao_verificavel" for kind, _ in outcomes):
            m.reasons.append(
                reason(
                    "complemento_nao_verificavel",
                    "o file_sha256 da execução de qualificar não pode ser conferido com a "
                    "fonte primária",
                )
            )
        elif outcomes:
            m.reasons.append(
                reason(
                    "complemento_incompativel",
                    "nenhuma execução de qualificar confere com a fonte primária",
                    [t for _, tests in outcomes for t in tests],
                )
            )
        return None
    qid = reg.artifact(match, "test_quality")
    rep: TestQualityReport = match.load("test_quality").model
    unstable = [
        (k, t.test_id)
        for k, t in enumerate(rep.tests)
        if t.test_id in ids and any(d.code == "instavel" for d in t.defects)
    ]
    ev = [reg.evidence(qid, f"/tests/{k}") for k, _ in unstable] or [reg.evidence(qid, "/tests")]
    m.complementary.append(
        Complementary(
            run_id=match.run_id,
            artifact=qid,
            purpose="instabilidade",
            hashes_checked=[*keys, "file_sha256"],
            evidence=ev,
        )
    )
    if unstable:
        m.reasons.append(
            reason(
                "testes_instaveis", "teste instável na qualificação", [t for _, t in unstable], ev
            )
        )
    return rep


def test_pass_rate(run: Run, reg: Registry, qual_runs: list[Run]) -> Measurement:  # noqa: PLR0915
    m = Measurement(run, metric=empty_metric("test_pass_rate", "Test Pass Rate"))
    m.secondary = [empty_metric("manual_pass_rate", "Manual Pass Rate")]
    ex: ExecutionReport = run.load("execution").model
    eid = reg.artifact(run, "execution")
    m.artifacts.append(eid)
    ids = [r.test_id for r in ex.results]
    if len(set(ids)) != len(ids):
        return unavailable(
            m, "invalido", "test_id_repetido", "o mesmo test_id aparece mais de uma vez"
        )
    manual: list[ManualResult] = []
    me = run.load("manual_execution")
    if me.status == "ok":
        mrep: ManualExecutionReport = me.model
        manual = list(mrep.results)
        m.artifacts.append(reg.artifact(run, "manual_execution"))
    elif run.load("coverage").status == "ok":
        cov: CoverageReport = run.load("coverage").model
        manual = [cc.manual_result for _, cc in _criteria(cov) if cc.manual_result is not None]
    mp = sum(1 for r in manual if r.status == "passou")
    mf = sum(1 for r in manual if r.status == "falhou")
    counts = {"passou": 0, "falhou": 0, "nao_executou": 0}
    for k, r in enumerate(ex.results):
        counts[r.outcome.value] += 1
        m.items.append(
            Item(
                id=r.test_id,
                kind="teste",
                state=r.outcome.value,
                evidence=[reg.evidence(eid, f"/results/{k}")],
            )
        )
    without = [r.test_id for r in ex.results if not r.criterion_ids]
    counts.update(
        total=len(ids),
        without_criterion=len(without),
        manual_passou=mp,
        manual_falhou=mf,
        manual_pendente=sum(1 for r in manual if r.status not in ("passou", "falhou")),
    )
    m.counts = counts
    m.observed = set(ids)
    failed = [r.test_id for r in ex.results if r.outcome.value == "falhou"]
    not_run = [r.test_id for r in ex.results if r.outcome.value == "nao_executou"]
    if failed:
        m.reasons.append(reason("testes_falharam", "teste automático falhou", failed))
    if not_run:
        m.reasons.append(reason("testes_nao_executaram", "teste automático não executou", not_run))
    if without:
        m.reasons.append(reason("testes_sem_criterio", "teste sem critério ligado", without))
    if mp + mf == 0:
        m.reasons.append(
            reason("sem_roteiros_executados", "nenhum roteiro manual passou ou falhou")
        )
    _complement(run, ids, qual_runs, reg, m)
    quality: dict[str, int] = {}
    qid = m.complementary[0].artifact if m.complementary else None
    if qid is not None:
        for k, t in enumerate(reg.pointed(qid, "/tests") or []):
            if isinstance(t, dict) and isinstance(t.get("test_id"), str):
                quality.setdefault(t["test_id"], k)
    for k, it in enumerate(m.items):
        q = quality.get(it.id)
        it.detail = detail(
            reg,
            "teste",
            {
                "resultado": (eid, f"/results/{k}"),
                "qualidade": (qid, f"/tests/{q}") if qid is not None and q is not None else None,
            },
        )
    m.critical_items = failed + not_run
    if failed or not_run:
        m.classification = "critico"
    elif without or any(r.code == "testes_instaveis" for r in m.reasons):
        m.classification = "atencao"
    else:
        m.classification = "adequado"
    m.limitations.append("tpr_nao_mede_cobertura")
    mev: list[str] = []
    if mp + mf:
        src = "manual_execution" if me.status == "ok" else "coverage"
        mev = [
            reg.evidence(
                reg.artifact(run, src), "/results" if src == "manual_execution" else "/requirements"
            )
        ]
    m.secondary = [metric("manual_pass_rate", "Manual Pass Rate", mp, mp + mf, mev)]
    if not ids:
        avail = "incompleto" if run.steps.get("execution") in NOT_DONE else "ausente"
        return unavailable(m, avail, "sem_resultados", "execution.json sem resultados")
    m.metric = metric(
        "test_pass_rate",
        "Test Pass Rate",
        counts["passou"],
        len(ids),
        [reg.evidence(eid, "/results")],
    )
    return m


# ------------------------------------------------------------------ Mutation Score

STATUS_KEYS = detalhe.STATUS_KEYS


def mutation_score(run: Run, reg: Registry, kind: str) -> Measurement:  # noqa: PLR0915
    name = "code_mutation_score" if kind == "mutation" else "specification_mutation_score"
    label = "Code Mutation Score" if kind == "mutation" else "Specification Mutation Score"
    m = Measurement(run, metric=empty_metric(name, label))
    m.secondary = [
        empty_metric("classified_ratio", "Proporção classificada"),
        empty_metric("scorable_ratio", "Proporção pontuável"),
    ]
    rep: MutationReport | SpecMutationReport = run.load(kind).model
    aid = reg.artifact(run, kind)
    m.artifacts.append(aid)
    counts = dict.fromkeys([*STATUS_KEYS.values(), "total"], 0)
    rows: list[tuple[str, Any, str | None, str]] = (
        [(x.mutant.id, x.status, x.ai_equivalence_claim, x.mutant.operator) for x in rep.mutants]
        if isinstance(rep, SpecMutationReport)
        else [(x.id, x.status, None, x.family) for x in rep.mutants]
    )
    by_operator: dict[str, dict[str, int]] = {}
    dtype = "mutante_spec" if kind == "spec_mutation" else "mutante_codigo"
    for k, (mid, status, claim, operator) in enumerate(rows):
        st = status.value if status is not None else None
        counts[STATUS_KEYS[st]] += 1
        counts["total"] += 1
        op = by_operator.setdefault(operator, dict.fromkeys([*STATUS_KEYS.values(), "total"], 0))
        op[STATUS_KEYS[st]] += 1
        op["total"] += 1
        m.items.append(
            Item(
                id=mid,
                kind="mutante",
                state=st or "sem_classificacao",
                equivalence_claim_pending=(st == "Survived" and bool(claim))
                if kind == "spec_mutation"
                else None,
                evidence=[reg.evidence(aid, f"/mutants/{k}")],
                detail=detail(reg, dtype, {"mutante": (aid, f"/mutants/{k}")}),
            )
        )
    m.counts = counts
    m.breakdown = Breakdown(by_operator=dict(sorted(by_operator.items())))
    m.observed = {"originals_intact"}
    k_, s_, u_, total = (
        counts["killed"],
        counts["survived"],
        counts["unclassified"],
        counts["total"],
    )
    recomputed = pct(rep.killed, rep.killed + rep.survived)
    if (rep.score is None) != (recomputed is None) or (
        rep.score is not None and recomputed is not None and abs(rep.score - recomputed) > 0.05
    ):
        return unavailable(
            m, "invalido", "score_inconsistente", "score gravado difere do recalculado"
        )
    ev = [reg.evidence(aid, "/mutants")]
    m.secondary = [
        metric("classified_ratio", "Proporção classificada", total - u_, total, ev),
        metric("scorable_ratio", "Proporção pontuável", k_ + s_, total, ev),
    ]
    incomplete = u_ > 0 or not run.complete
    suite = rep.suite
    if suite is None:
        m.reasons.append(reason("suite_nao_registrada", "relatório 1.0 sem o estado da suíte"))
    elif suite == "experimental":
        m.reasons.append(reason("suite_experimental", "mutação medida com suíte experimental"))
    if s_:
        survivors = [i.id for i in m.items if i.state == "Survived"]
        m.reasons.append(reason("sobreviventes", "mutante sobrevivente", survivors))
    if rep.originals_intact is False:
        m.reasons.append(
            reason(
                "originals_intact",
                "arquivos originais alterados pela mutação",
                ["originals_intact"],
                [reg.evidence(aid, "/originals_intact")],
            )
        )
    if isinstance(rep, MutationReport) and not rep.reference_passed:
        m.reasons.append(reason("referencia_mutacao_falhou", "testes de referência não passaram"))
        m.availability = "incompleto" if incomplete else "disponivel"
        m.availability_reason = reason("referencia_mutacao_falhou", "sem score: referência falhou")
        return m
    if k_ + s_ == 0:
        return unavailable(
            m,
            "incompleto" if incomplete else "disponivel",
            "sem_mutantes_pontuaveis",
            "nenhum mutante Killed ou Survived",
        )
    bounds = None
    if u_:
        bounds = Bounds(low=pct(k_, k_ + s_ + u_) or 0.0, high=pct(k_ + u_, k_ + s_ + u_) or 0.0)
    m.metric = metric(name, label, k_, k_ + s_, ev, bounds=bounds)
    if incomplete:
        m.availability = "incompleto"
        m.availability_reason = reason(
            "mutantes_sem_classificacao" if u_ else "execucao_incompleta",
            f"{u_} mutante(s) sem classificação" if u_ else "execução incompleta",
        )
    if rep.originals_intact is False:
        m.classification = "critico"
        m.critical_items = ["originals_intact"]
    elif s_ or suite != "oficial" or incomplete:
        m.classification = "atencao"
    else:
        m.classification = "adequado"
    return m


# ------------------------------------------------------------------ Quality Gate


def quality_gate(run: Run, reg: Registry) -> Measurement:
    m = Measurement(run, metric=empty_metric("quality_gate", "Quality Gate"))
    gate = run.manifest.quality_gate
    if gate is None:
        return unavailable(
            m, "ausente", "gate_nao_gravado", "manifest anterior à 0.1.3, sem quality_gate"
        )
    aid = reg.artifact(run, "manifest")
    m.artifacts.append(aid)
    m.gate = gate
    cov = run.load("coverage")
    m.gate_context = detail(
        reg,
        "contexto_gate",
        {
            "manifest": (aid, ""),
            "cobertura": (reg.artifact(run, "coverage"), "") if cov.status == "ok" else None,
        },
    )
    ev = [reg.evidence(aid, "/quality_gate")]
    m.metric = Metric(
        name="quality_gate",
        label="Quality Gate",
        value=None,
        numerator=None,
        denominator=None,
        display=gate.status,
        evidence=ev,
    )
    for k, r in enumerate(gate.reasons):
        m.reasons.append(
            reason(
                r.code,
                f"motivo do gate ({r.artifact})",
                r.items,
                [reg.evidence(aid, f"/quality_gate/reasons/{k}")],
            )
        )
    quality = [r.code for r in gate.reasons if r.code != "etapa_incompleta"]
    m.observed = None
    if gate.status == "aprovado":
        m.classification = "adequado"
    elif gate.status == "aprovado_com_excecoes":
        # D-HO-07: aprovado com exceções humanas nunca é "adequado" (aprovação integral).
        m.classification = "atencao"
    elif gate.status == "reprovado" or quality:
        m.classification = "critico"
        m.critical_items = sorted(set(quality))
    else:
        m.classification = "atencao"
    if gate.status == "incompleto":
        m.availability = "incompleto"
        m.availability_reason = reason("execucao_incompleta", "gate de execução incompleta")
    return m
