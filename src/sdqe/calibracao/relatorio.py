"""Relatório de calibração (``sdqe calibrar``; P2, RF-P2-02, D-P2-04/05).

Só leitura e sem IA: não altera análises, logs nem o Golden, e não grava aprovação. Só mede:
nenhuma meta nem limite. Falso positivo só conta por ato humano efetivo (reclassificação para
baixo de um Critical ou exceção que liberou uma obrigação Critical); o SDQE nunca rotula falso
positivo sozinho.
"""

from __future__ import annotations

import json
import secrets
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from sdqe.contracts import AnalysisReport
from sdqe.project import ConfigError, Project

ORDER = {"Critical": 2, "Warning": 1, "Info": 0}


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DimensionRow(_M):
    severity: str
    testability: str
    decision: str
    count: int


class Dimensions(_M):
    run_id: str
    rows: list[DimensionRow]
    critical_sem_bloqueio: list[str]
    bloqueio_sem_critical: list[str]


class ConsistencyGroup(_M):
    spec_sha256: str
    rules_version: str
    model: str
    runs: int
    criteria_compared: int
    agreed: int
    divergent: list[str]


class Consistency(_M):
    note: str = (
        "grupo = mesma spec, mesma versão de regras e mesmo modelo; critério concordante = mesma "
        "decisão e mesma severidade em todas as execuções do grupo"
    )
    groups: list[ConsistencyGroup]


class HumanConfirmed(_M):
    critical_total: int
    critical_rebaixado: list[str]
    critical_liberado_por_excecao: list[str]
    note: str = (
        "só atos humanos efetivos; zero significa nenhum confirmado por pessoa, não ausência de "
        "falso positivo"
    )


class CalibrationReport(_M):
    kind: Literal["calibration"] = "calibration"
    generated_at: datetime
    dimensions: Dimensions
    consistency: Consistency
    human_confirmed: HumanConfirmed
    golden: dict[str, Any]


def _analyses(project: Project) -> list[tuple[str, int, AnalysisReport]]:
    runs = project.state_dir / "runs"
    out: list[tuple[str, int, AnalysisReport]] = []
    if runs.is_dir():
        for d in runs.iterdir():
            p = d / "analysis.json"
            if p.is_file():
                a = AnalysisReport.model_validate_json(p.read_text("utf-8"))
                out.append((d.name, p.stat().st_mtime_ns, a))
    out.sort(key=lambda x: (x[0][:16], x[1]))
    return out


def _sev(value: object) -> str:
    return str(value) if value else "sem_severidade"


def dimensions(run_id: str, a: AnalysisReport) -> Dimensions:
    c = Counter((_sev(o.severity), str(o.testability), str(o.decision)) for o in a.obligations)
    return Dimensions(
        run_id=run_id,
        rows=[
            DimensionRow(severity=s, testability=t, decision=d, count=n)
            for (s, t, d), n in sorted(c.items())
        ],
        critical_sem_bloqueio=sorted(
            o.id for o in a.obligations if o.severity == "Critical" and o.decision != "bloqueado"
        ),
        bloqueio_sem_critical=sorted(
            o.id for o in a.obligations if o.decision == "bloqueado" and o.severity != "Critical"
        ),
    )


def _crit_severity(a: AnalysisReport, cid: str) -> str:
    sevs = [o.severity for o in a.obligations if o.criterion_id == cid and o.severity]
    sevs += [x.severity for x in a.alerts if x.location.criterion_id == cid]
    return max((str(s) for s in sevs), key=lambda s: ORDER.get(s, -1), default="sem_severidade")


def consistency(items: list[tuple[str, int, AnalysisReport]]) -> Consistency:
    groups: dict[tuple[str, str, str], list[AnalysisReport]] = {}
    for _, _, a in items:
        model = a.reuse_context.model if a.reuse_context else "nao_registrado"
        key = (a.spec_sha256, a.decision_rules_version or "", f"{model}|{a.semantic_review}")
        groups.setdefault(key, []).append(a)
    out = []
    for (spec, rules, model), runs in sorted(groups.items()):
        if len(runs) < 2:
            continue
        per: dict[str, set[tuple[str, str]]] = {}
        seen: Counter[str] = Counter()
        for a in runs:
            for cd in a.criterion_decisions:
                seen[cd.criterion_id] += 1
                per.setdefault(cd.criterion_id, set()).add(
                    (str(cd.decision), _crit_severity(a, cd.criterion_id))
                )
        compared = sorted(c for c, n in seen.items() if n >= 2)
        divergent = sorted(c for c in compared if len(per[c]) > 1)
        out.append(
            ConsistencyGroup(
                spec_sha256=spec,
                rules_version=rules,
                model=model,
                runs=len(runs),
                criteria_compared=len(compared),
                agreed=len(compared) - len(divergent),
                divergent=divergent,
            )
        )
    return Consistency(groups=out)


def human_confirmed(a: AnalysisReport) -> HumanConfirmed:
    down = sorted(
        o.id
        for o in a.obligations
        if (r := o.severity_reclassification) is not None
        and r.original == "Critical"
        and r.to != "Critical"
    )
    down += sorted(
        x.id
        for x in a.alerts
        if (r := x.severity_reclassification) is not None
        and r.original == "Critical"
        and r.to != "Critical"
    )
    released = sorted(
        o.id
        for o in a.obligations
        if o.override is not None
        and (o.override.original_severity == "Critical" or o.severity == "Critical")
    )
    return HumanConfirmed(
        critical_total=sum(o.severity == "Critical" for o in a.obligations),
        critical_rebaixado=down,
        critical_liberado_por_excecao=released,
    )


def golden_summary(path: Path | None, report: Path | None) -> dict[str, Any]:
    if path is None and report is None:
        return {"informado": False}
    from sdqe import golden_v2  # noqa: PLC0415

    out: dict[str, Any] = {"informado": True}
    if path is not None:
        try:
            g = golden_v2.load(path)
        except (OSError, ValueError) as exc:
            raise ConfigError(f"Golden inválido em {path}: {exc}") from exc
        appr = Counter(c.effective_approval() for c in g.cases)
        out.update(
            arquivo=path.as_posix(),
            dataset_version=g.dataset_version,
            casos=len(g.cases),
            aprovados_por_pessoa=appr.get("aprovado", 0),
            pendentes_revisao_humana=appr.get("pendente_revisao_humana", 0),
            por_divisao={
                s: {
                    "casos": sum(c.split == s for c in g.cases),
                    "aprovados_por_pessoa": sum(
                        c.split == s and c.effective_approval() == "aprovado" for c in g.cases
                    ),
                }
                for s in sorted({c.split for c in g.cases})
            },
        )
    if report is not None:
        try:
            data = json.loads(report.read_text("utf-8"))
            if data.get("kind") != "golden_v2":
                raise ValueError("não é saída de 'sdqe golden --saida'")
            out["placar_oficial"] = f"{int(data['scored_passed'])}/{int(data['scored_total'])}"
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ConfigError(f"relatório do Golden inválido em {report}: {exc}") from exc
    return out


def build(
    project: Project, *, golden: Path | None = None, golden_report: Path | None = None
) -> CalibrationReport:
    items = _analyses(project)
    if not items:
        raise ConfigError("nenhuma análise registrada; rode 'sdqe analisar' antes")
    run_id, _, last = items[-1]
    return CalibrationReport(
        generated_at=datetime.now(UTC),
        dimensions=dimensions(run_id, last),
        consistency=consistency(items),
        human_confirmed=human_confirmed(last),
        golden=golden_summary(golden, golden_report),
    )


def write(
    project: Project, *, golden: Path | None = None, golden_report: Path | None = None
) -> tuple[CalibrationReport, Path]:
    rep = build(project, golden=golden, golden_report=golden_report)
    d = project.state_dir / "calibracao"
    d.mkdir(parents=True, exist_ok=True)
    path = d / (
        f"calibration-{rep.generated_at.strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}.json"
    )
    path.write_text(rep.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return rep, path


def text(rep: CalibrationReport) -> str:
    d, h = rep.dimensions, rep.human_confirmed
    lines = [
        f"Calibração (só medida, sem IA; última análise {d.run_id})",
        "Severidade × testabilidade × decisão (obrigações):",
    ]
    lines += [f"  {r.severity} | {r.testability} | {r.decision}: {r.count}" for r in d.rows]
    lines.append(
        f"  Critical que não bloqueia: {len(d.critical_sem_bloqueio)}; bloqueio sem Critical: "
        f"{len(d.bloqueio_sem_critical)}"
    )
    if not rep.consistency.groups:
        lines.append("Consistência: nenhum grupo com 2+ execuções comparáveis")
    for cg in rep.consistency.groups:
        div = f"; divergentes: {', '.join(cg.divergent)}" if cg.divergent else ""
        lines.append(
            f"Consistência ({cg.runs} execuções, modelo {cg.model}): {cg.agreed}/"
            f"{cg.criteria_compared} critérios iguais{div}"
        )
    n = len(h.critical_rebaixado) + len(h.critical_liberado_por_excecao)
    if n:
        lines.append(
            f"Critical contestados por pessoa: {n} de {h.critical_total} (rebaixados: "
            f"{', '.join(h.critical_rebaixado) or 'nenhum'}; liberados por exceção: "
            f"{', '.join(h.critical_liberado_por_excecao) or 'nenhum'})"
        )
    else:
        lines.append(
            f"Falsos positivos: nenhum confirmado por pessoa ({h.critical_total} Critical na "
            "última análise)"
        )
    g = rep.golden
    if not g.get("informado"):
        lines.append("Golden Dataset: não informado (use --golden e --golden-relatorio)")
    else:
        if "casos" in g:
            lines.append(
                f"Golden Dataset: {g['casos']} casos; aprovados por pessoa: "
                f"{g['aprovados_por_pessoa']}; pendentes de revisão humana: "
                f"{g['pendentes_revisao_humana']}"
            )
        if "placar_oficial" in g:
            lines.append(f"Placar oficial (só aprovados por pessoa): {g['placar_oficial']}")
    return "\n".join(lines)
