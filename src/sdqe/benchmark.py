"""Benchmark de estabilidade da análise da spec (permanente, reexecutável).

Cada execução roda a análise numa cópia nova do projeto, sem cache nem estado de execução
anterior, com as mesmas entradas congeladas (hash conferido antes e depois). Execuções
independentes podem rodar em paralelo, com limite configurável. Nada é votado: o
relatório mostra cada execução e as medidas abaixo.

Medidas:

* concordância com a referência (quando existe ``.sdqe/referencia-benchmark.json``, escrita
  por uma pessoa): por critério, bloqueado ou não;
* precisão e revocação de Critical em relação aos Critical conhecidos da referência;
* falsos positivos e falsos negativos;
* oscilação por critério: bloqueio, severidade máxima, Warnings (conjunto de código+termo);
* validade do JSON (falhas de resposta da IA), erros, tempo e custo informado pelo CLI;
* reuso de aprovações (o arquivo de aprovações não muda) e alterações não autorizadas
  (hash do projeto antes e depois).

Metas sugeridas (não aprovadas, só referência de leitura): 30 execuções, concordância
≥95%, 100% dos Critical conhecidos detectados, 100% de JSON válido, zero alterações.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.agents import spec_analyzer
from sdqe.alert_normalization import AlertKey
from sdqe.contracts import AnalysisReport, Severity
from sdqe.intake.aplicacao import read_spec
from sdqe.intake.classificacao import classify
from sdqe.intake.normalizacao import normalize
from sdqe.llm.claude_cli import StructuredLLM, from_config
from sdqe.mutation.engine import temporary_copy
from sdqe.project import IGNORED_DIRS, Project, tree_hash
from sdqe.spec.parser import parse_file

REFERENCE = "referencia-benchmark.json"
INVALID_JSON = {"resposta_invalida", "cli_sem_saida_estruturada", "cli_saida_nao_json"}
TARGETS = {
    "execucoes": 30,
    "concordancia_min": 0.95,
    "revocacao_critical_min": 1.0,
    "json_valido_min": 1.0,
    "alteracoes_nao_autorizadas_max": 0,
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReferenceEntry(_Strict):
    criterion_id: str
    blocked: bool | None = Field(
        description="None quando a decisão está pendente: o critério fica fora das medidas"
    )
    severity: Literal["Critical", "Warning", "Info", "nenhum"] | None = None
    status: Literal["aprovado", "pendente"] = "aprovado"
    reason: str = Field(min_length=1)


class Reference(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    written_by: str = Field(min_length=1)
    review: str = Field(
        default="",
        description="Como a referência foi feita (ex.: revisada e aprovada por humano com "
        "assistência de IA); não é avaliação independente se a pessoa viu as execuções",
    )
    spec_sha256: str
    criteria: list[ReferenceEntry]


class RunOutcome(_Strict):
    index: int
    ok: bool
    duration_s: float
    cost_usd: float | None
    llm_calls: int
    tokens: dict[str, int] = {}
    models: list[str] = []
    isolation: str | None = None
    invalid_json: int
    errors: list[str]
    blocked: list[str]
    max_severity: dict[str, str]
    warnings: dict[str, list[str]]
    alerts: list[AlertKey] = []
    project_changed: bool
    # 0.2.0 (REQ-19): por obrigação e por causa.
    obligation_decisions: dict[str, str] = {}
    obligations_total: int = 0
    pending_review: int = 0
    raw_alerts: int = 0
    causes: dict[str, list[str]] = {}
    questions: int = 0


class CriterionStability(_Strict):
    criterion_id: str
    blocked: dict[str, int]
    max_severity: dict[str, int]
    warning_sets: int
    oscillates: list[str]


class Metric(_Strict):
    """Medida com numerador, denominador e inconclusivos (REQ-19). ``value`` None = não medida."""

    numerator: int | None = None
    denominator: int | None = None
    inconclusive: int = 0
    value: float | None = None
    note: str = ""


class BenchmarkReport(_Strict):
    kind: Literal["stability_benchmark"] = "stability_benchmark"
    spec_sha256: str
    runs_requested: int
    parallel: int
    runs: list[RunOutcome]
    criteria: list[CriterionStability]
    reference: str | None
    reference_review: str = ""
    pending_criteria: list[str] = []
    agreement: float | None
    critical_precision: float | None
    critical_recall: float | None
    confusion: dict[str, int] = {}
    false_positive_rate: float | None = None
    severity_agreement: float | None = None
    severity_divergences: dict[str, dict[str, int]] = {}
    false_positives: dict[str, int]
    false_negatives: dict[str, int]
    json_valid_rate: float
    unauthorized_changes: int
    approvals_unchanged: bool
    total_cost_usd: float | None
    tokens: dict[str, int] = {}
    models_effective: list[str] = []
    isolation: dict[str, int] = {}
    mean_duration_s: float
    targets: dict[str, float]
    notes: list[str]
    metrics_020: dict[str, Metric] = {}


def _snapshot(project: Project) -> str:
    rels = [p.name for p in sorted(project.root.iterdir()) if p.name not in IGNORED_DIRS]
    return tree_hash(project.root, rels)


def _one(project: Project, index: int, llm: StructuredLLM | None) -> RunOutcome:
    start = time.monotonic()
    errors: list[str] = []
    with temporary_copy(project.root) as copy:
        cp = Project.load(copy)
        before = _snapshot(cp)
        runner: StructuredLLM
        runner = llm if llm is not None else from_config(cp.config.llm)
        parsed = parse_file(cp.spec_path)
        try:
            report: AnalysisReport | None = spec_analyzer.analyze(parsed, runner)
        except Exception as exc:  # a execução falha; o benchmark segue
            errors.append(f"{type(exc).__name__}: {exc}"[:300])
            report = None
        changed = _snapshot(cp) != before
    # Só tentativas reais: bloqueio preventivo não é chamada (métricas da 0.1.2).
    calls = [c for c in getattr(runner, "calls", []) if not getattr(c, "preventive", False)]
    invalid = sum(1 for c in calls if not c.ok and c.error_code in INVALID_JSON)
    costs = [c.cost_usd for c in calls if c.cost_usd is not None]
    tokens = _tokens(calls)
    models = sorted({m for c in calls for m in (getattr(c, "models", None) or {})})
    isos = [getattr(c, "isolation", None) for c in calls]
    isolation = (
        None
        if not isos or all(i is None for i in isos)
        else ("isolada" if all(i == "isolada" for i in isos) else "falhou")
    )
    blocked: list[str] = []
    sev: dict[str, str] = {}
    warns: dict[str, set[str]] = {}
    keys: list[AlertKey] = []
    if report is not None:
        blocked = sorted(report.blocked_criteria)
        errors += [f"{e.code}: {e.message[:120]}" for e in report.errors]
        order = {Severity.CRITICAL: 3, Severity.WARNING: 2, Severity.INFO: 1}
        for a in report.alerts:
            cid = a.location.criterion_id
            if not cid:
                continue
            if a.severity is not Severity.INFO:
                keys.append(AlertKey(criterion_id=cid, source=a.source, code=a.code, term=a.term))
            if cid not in sev or order[a.severity] > order[Severity(sev[cid])]:
                sev[cid] = a.severity.value
            if a.severity is Severity.WARNING:
                warns.setdefault(cid, set()).add(
                    a.code + (f" [{a.term.lower()}]" if a.term else "")
                )
    extra: dict[str, object] = {}
    if report is not None:
        extra = {
            "obligation_decisions": {o.id: o.decision for o in report.obligations},
            "obligations_total": len(report.obligations),
            "pending_review": sum(o.decision == "pendente_revisao" for o in report.obligations),
            "raw_alerts": sum(a.severity is not Severity.INFO for a in report.alerts),
            "causes": {
                cid: sorted({g.key for g in report.cause_groups if cid in g.criteria})
                for cid in {c for g in report.cause_groups for c in g.criteria}
            },
            "questions": len(report.questions),
        }
    return RunOutcome(
        **extra,  # type: ignore[arg-type]
        index=index,
        ok=report is not None and report.semantic_review == "executada",
        duration_s=time.monotonic() - start,
        cost_usd=sum(costs) if costs else None,
        llm_calls=len(calls),
        tokens=tokens,
        models=models,
        isolation=isolation,
        invalid_json=invalid,
        errors=errors,
        blocked=blocked,
        max_severity=sev,
        warnings={k: sorted(v) for k, v in warns.items()},
        alerts=keys,
        project_changed=changed,
    )


TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_creation_tokens")


def _tokens(calls: list[object]) -> dict[str, int]:
    out = dict.fromkeys(TOKEN_KEYS, 0)
    seen = False
    for c in calls:
        for u in (getattr(c, "models", None) or {}).values():
            seen = True
            for k in TOKEN_KEYS:
                out[k] += int(getattr(u, k, 0) or 0)
    return out if seen else {}


def _ratio(a: int, b: int) -> float | None:
    return None if b == 0 else a / b


def _reference_metrics(
    ref: Reference | None, ok_runs: list[RunOutcome], notes: list[str]
) -> dict[str, object]:
    """Compara cada execução concluída com a referência humana (critério × execução)."""
    agreement = precision = recall = fp_rate = sev_agree = None
    fp: Counter[str] = Counter()
    fn: Counter[str] = Counter()
    conf: Counter[str] = Counter()
    sev_div: dict[str, Counter[str]] = {}
    pending: list[str] = []
    if ref is not None:
        decided = [e for e in ref.criteria if e.status == "aprovado" and e.blocked is not None]
        pending = sorted(e.criterion_id for e in ref.criteria if e not in decided)
        sev_same = sev_total = 0
        for o in ok_runs:
            for e in decided:
                got, exp = e.criterion_id in o.blocked, bool(e.blocked)
                conf[("TP" if exp else "FP") if got else ("FN" if exp else "TN")] += 1
                if got and not exp:
                    fp[e.criterion_id] += 1
                if exp and not got:
                    fn[e.criterion_id] += 1
                if e.severity is not None:
                    seen = o.max_severity.get(e.criterion_id, "nenhum")
                    sev_total += 1
                    sev_same += seen == e.severity
                    if seen != e.severity:
                        sev_div.setdefault(e.criterion_id, Counter())[seen] += 1
        tp, tn, fpn, fnn = conf["TP"], conf["TN"], conf["FP"], conf["FN"]
        agreement = _ratio(tp + tn, tp + tn + fpn + fnn)
        precision, recall = _ratio(tp, tp + fpn), _ratio(tp, tp + fnn)
        fp_rate = _ratio(fpn, fpn + tn)
        sev_agree = _ratio(sev_same, sev_total)
        if tp + fnn == 0:
            notes.append(
                "a referência não tem Critical confirmado: revocação de Critical não medida "
                "neste conjunto"
            )
        if pending:
            notes.append(
                "critérios pendentes na referência, fora das medidas: " + ", ".join(pending)
            )
    else:
        notes.append(
            "sem referência escrita por pessoa: concordância, precisão e revocação não medidas"
        )
    return {
        "reference_review": ref.review if ref else "",
        "pending_criteria": pending,
        "agreement": agreement,
        "critical_precision": precision,
        "critical_recall": recall,
        "confusion": {k: conf[k] for k in ("TP", "TN", "FP", "FN")},
        "false_positive_rate": fp_rate,
        "severity_agreement": sev_agree,
        "severity_divergences": {k: dict(v) for k, v in sorted(sev_div.items())},
        "false_positives": dict(fp),
        "false_negatives": dict(fn),
    }


NEEDS_OBLIGATION_REFERENCE = (
    "precisao_por_alerta",
    "precisao_por_causa",
    "precisao_de_severidade",
    "precisao_de_bloqueios",
    "recall",
    "f1",
    "liberacoes_indevidas",
    "bloqueios_indevidos",
    "parcial_correto",
    "parcial_declarado_integral",
)


def _conversion_issues(project: Project) -> int:
    text = project.spec_path.read_text(encoding="utf-8")
    doc_type = classify(text, project.config.document_type).effective
    return len(normalize(text, doc_type, source_id="spec").suspected_losses)


def _metrics_020(project: Project, ok_runs: list[RunOutcome]) -> dict[str, Metric]:
    """Métricas do §25 sem referência (estabilidade, pendentes, redundância) e o que falta."""
    out: dict[str, Metric] = {}
    # Concordância entre execuções por obrigação: pares com a mesma decisão / pares em que as
    # duas execuções têm a obrigação. Obrigação ausente numa delas (outra decomposição) é
    # inconclusiva.
    ids = sorted({oid for o in ok_runs for oid in o.obligation_decisions})
    same = pairs = missing = 0
    for oid in ids:
        for i, a in enumerate(ok_runs):
            for b in ok_runs[i + 1 :]:
                da, db = a.obligation_decisions.get(oid), b.obligation_decisions.get(oid)
                if da is None or db is None:
                    missing += 1
                    continue
                pairs += 1
                same += da == db
    out["concordancia_obrigacoes"] = Metric(
        numerator=same,
        denominator=pairs,
        inconclusive=missing,
        value=_ratio(same, pairs),
        note="pares de execuções com a mesma decisão por obrigação",
    )
    total = sum(o.obligations_total for o in ok_runs)
    pend = sum(o.pending_review for o in ok_runs)
    out["pendentes_revisao"] = Metric(
        numerator=pend,
        denominator=total,
        value=_ratio(pend, total),
        note="obrigações pendente_revisao / obrigações (sem meta)",
    )
    raw = sum(o.raw_alerts for o in ok_runs)
    unique = sum(len({k for ks in o.causes.values() for k in ks}) for o in ok_runs)
    out["redundancia"] = Metric(
        numerator=max(raw - unique, 0),
        denominator=raw,
        value=_ratio(max(raw - unique, 0), raw),
        note="(alertas brutos - causas únicas) / alertas brutos",
    )
    crits = sorted({c for o in ok_runs for c in o.causes})
    jac_sum = 0.0
    jac_n = 0
    for cid in crits:
        for i, a in enumerate(ok_runs):
            for b in ok_runs[i + 1 :]:
                sa, sb = set(a.causes.get(cid, [])), set(b.causes.get(cid, []))
                if sa | sb:
                    jac_sum += len(sa & sb) / len(sa | sb)
                    jac_n += 1
    out["jaccard_causas"] = Metric(
        numerator=round(jac_sum * 1000),
        denominator=jac_n * 1000,
        value=None if jac_n == 0 else jac_sum / jac_n,
        note="média por critério e par de execuções de |A∩B|/|A∪B| das causas (×1000)",
    )
    q = sum(o.questions for o in ok_runs)
    out["revisoes_humanas"] = Metric(
        numerator=q,
        denominator=len(ok_runs),
        value=_ratio(q, len(ok_runs)),
        note="perguntas abertas por execução",
    )
    conv = _conversion_issues(project)
    out["problemas_de_conversao"] = Metric(
        numerator=conv,
        denominator=None,
        value=None,
        note="sinais de perda na conversão, contados à parte: não entram como defeito real",
    )
    for name in NEEDS_OBLIGATION_REFERENCE:
        out[name] = Metric(
            note="não medida: precisa de referência por obrigação adjudicada por pessoa (HD-05)"
        )
    return out


def run_benchmark(
    project: Project,
    runs: int,
    parallel: int = 1,
    llm: StructuredLLM | None = None,
) -> BenchmarkReport:
    """Executa ``runs`` análises independentes. ``llm`` só é usado em testes (simulado)."""
    doc = read_spec(project).document
    approvals_path = (
        project.inside(project.config.approval.file) if project.config.approval else None
    )
    appr_before = (
        approvals_path.read_bytes() if approvals_path and approvals_path.is_file() else None
    )
    before = _snapshot(project)
    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        outcomes = list(pool.map(lambda i: _one(project, i, llm), range(runs)))
    after = _snapshot(project)
    appr_after = (
        approvals_path.read_bytes() if approvals_path and approvals_path.is_file() else None
    )
    criteria_ids = [c.id for _, c in doc.all_criteria()]
    ok_runs = [o for o in outcomes if o.ok]
    stab: list[CriterionStability] = []
    for cid in criteria_ids:
        b = Counter(str(cid in o.blocked) for o in ok_runs)
        s = Counter(o.max_severity.get(cid, "nenhum") for o in ok_runs)
        w = Counter(" | ".join(o.warnings.get(cid, [])) for o in ok_runs)
        osc = [n for n, c in (("bloqueio", b), ("severidade", s), ("warnings", w)) if len(c) > 1]
        stab.append(
            CriterionStability(
                criterion_id=cid,
                blocked=dict(b),
                max_severity=dict(s),
                warning_sets=len(w),
                oscillates=osc,
            )
        )
    ref_path = project.state_dir / REFERENCE
    ref: Reference | None = None
    notes: list[str] = []
    if ref_path.is_file():
        ref = Reference.model_validate(json.loads(ref_path.read_text(encoding="utf-8")))
        if ref.spec_sha256 != doc.sha256:
            notes.append("a referência foi escrita para outra versão da spec; não usada")
            ref = None
    metrics = _reference_metrics(ref, ok_runs, notes)
    calls = sum(o.llm_calls for o in outcomes)
    invalid = sum(o.invalid_json for o in outcomes)
    costs = [o.cost_usd for o in outcomes if o.cost_usd is not None]
    if runs < TARGETS["execucoes"]:
        notes.append(f"{runs} execuções, abaixo das {TARGETS['execucoes']} sugeridas")
    tokens = {k: sum(o.tokens.get(k, 0) for o in outcomes) for k in TOKEN_KEYS}
    if not any(o.tokens for o in outcomes):
        tokens = {}
        notes.append("tokens não informados pelo CLI nesta execução")
    notes.append(
        "custo estimado pelo Claude CLI a preço de tabela; com assinatura OAuth não é cobrança"
    )
    return BenchmarkReport(
        spec_sha256=doc.sha256,
        runs_requested=runs,
        parallel=parallel,
        runs=outcomes,
        criteria=stab,
        reference=ref.written_by if ref else None,
        **metrics,  # type: ignore[arg-type]
        json_valid_rate=1.0 if calls == 0 else 1 - invalid / calls,
        unauthorized_changes=sum(o.project_changed for o in outcomes) + int(before != after),
        approvals_unchanged=appr_before == appr_after,
        total_cost_usd=sum(costs) if costs else None,
        tokens=tokens,
        models_effective=sorted({m for o in outcomes for m in o.models}),
        isolation=dict(Counter(o.isolation or "nao_medido" for o in outcomes)),
        mean_duration_s=sum(o.duration_s for o in outcomes) / max(1, len(outcomes)),
        targets=dict(TARGETS),
        notes=notes,
        metrics_020=_metrics_020(project, ok_runs),
    )


def summarize(rep: BenchmarkReport) -> str:
    ok = sum(o.ok for o in rep.runs)
    osc = [c for c in rep.criteria if c.oscillates]

    def pct(v: float | None) -> str:
        return "não medido" if v is None else f"{v * 100:.1f}%"

    lines = [
        f"Benchmark de estabilidade: {ok} de {rep.runs_requested} execuções concluídas "
        f"(paralelo {rep.parallel}); tempo médio {rep.mean_duration_s:.0f}s; custo "
        f"{'não informado' if rep.total_cost_usd is None else f'US$ {rep.total_cost_usd:.2f}'}",
        f"Concordância com a referência: {pct(rep.agreement)} · precisão Critical "
        f"{pct(rep.critical_precision)} · revocação Critical {pct(rep.critical_recall)}",
        f"Matriz (critério × execução): {rep.confusion} · taxa de bloqueio falso positivo "
        f"{pct(rep.false_positive_rate)} · concordância de severidade "
        f"{pct(rep.severity_agreement)}",
        f"JSON válido: {pct(rep.json_valid_rate)} · alterações não autorizadas: "
        f"{rep.unauthorized_changes} · aprovações intactas: {rep.approvals_unchanged}",
        f"Critérios que oscilam: {len(osc)} de {len(rep.criteria)}",
    ]
    if rep.tokens:
        t = rep.tokens
        lines.append(
            f"Tokens: entrada {t.get('input_tokens', 0)} + cache lido "
            f"{t.get('cache_read_tokens', 0)} + cache criado {t.get('cache_creation_tokens', 0)}"
            f", saída {t.get('output_tokens', 0)} · modelos "
            f"{', '.join(rep.models_effective) or 'não informado'} · isolamento {rep.isolation}"
        )
    for c in osc:
        lines.append(
            f"  {c.criterion_id}: {', '.join(c.oscillates)} · bloqueio {c.blocked} · "
            f"severidade {c.max_severity} · {c.warning_sets} conjunto(s) de Warnings"
        )
    for cid, div in rep.severity_divergences.items():
        lines.append(f"  severidade divergente em {cid}: {div}")
    if rep.metrics_020:
        lines.append("Métricas 0.2.0 (numerador/denominador · inconclusivos):")
        for name, m in rep.metrics_020.items():
            if m.value is None and m.numerator is None:
                lines.append(f"  {name}: {m.note}")
                continue
            frac = (
                f"{m.numerator}/{m.denominator}"
                if m.denominator is not None
                else (f"{m.numerator}")
            )
            val = "" if m.value is None else f" = {pct(m.value)}"
            lines.append(f"  {name}: {frac}{val} · inconclusivos {m.inconclusive} · {m.note}")
    lines += [f"  nota: {n}" for n in rep.notes]
    return "\n".join(lines)
