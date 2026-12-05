"""Reclassificação humana de severidade (P2, RF-P2-01; D-P2-01..03).

* Só informa. ``severity`` continua o da análise automática; a obrigação ou o alerta ganha
  ``severity_reclassification``. Bloqueio, geração, cobertura e gate não mudam (Art. VI,
  CONST-002): liberar continua sendo ``sdqe decidir``.
* Mesmas barreiras do Human Override (D-HO-03): ``terminal_interativo`` só quando a pessoa digita
  o ID do alvo num terminal; fora disso a linha fica ``nao_confirmada`` e não muda nada até
  ``--confirmar``. Isso NÃO autentica a pessoa; ``--por`` é texto declarado.
* Chave por conteúdo do critério (a mesma de ``sdqe decidir``): se ela muda, a reclassificação
  expira e aparece em ``expired_reclassifications``.
* Log próprio (``.sdqe/reclassificacoes.jsonl``), só recebe linhas no fim. Vale, por alvo, a
  linha efetiva mais abaixo; reclassificar de volta para o original revoga.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.contracts import AnalysisReport, Severity, SeverityReclassification, SpecDocument
from sdqe.contracts.models import HumanOrigin
from sdqe.redaction import redact
from sdqe.semantica.reuso import KeyContext, ReuseKey, reuse_key

LOG_NAME = "reclassificacoes.jsonl"
TargetKind = Literal["obrigacao", "alerta"]


def _sha(obj: object) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class Reclassification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    target_id: str
    target_kind: TargetKind
    criterion_id: str
    original: Severity
    to: Severity
    by: str = Field(min_length=1, description="Como declarado (não autenticado)")
    on: date
    justification: str = Field(min_length=1)
    origin: HumanOrigin
    status: Literal["confirmada", "nao_confirmada"]
    key: ReuseKey


class ReclassConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    confirms: str
    origin: Literal["terminal_interativo"] = "terminal_interativo"
    on: date


Entry = Reclassification | ReclassConfirmation


def load_entries(path: Path) -> list[Entry]:
    if not path.is_file():
        return []
    out: list[Entry] = []
    for line in path.read_text("utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        out.append(
            ReclassConfirmation.model_validate(raw)
            if "confirms" in raw
            else Reclassification.model_validate(raw)
        )
    return out


def _append(path: Path, entry: Entry) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(entry.model_dump_json() + "\n")


def _target(analysis: AnalysisReport, target_id: str) -> tuple[TargetKind, str, Severity, Severity]:
    """(tipo, critério, severidade original, severidade efetiva) do alvo; ValueError se não dá."""
    ob = next((o for o in analysis.obligations if o.id == target_id), None)
    if ob is not None:
        if ob.severity is None:
            raise ValueError(f"{target_id} não tem severidade; não há o que reclassificar")
        r = ob.severity_reclassification
        return "obrigacao", ob.criterion_id, ob.severity, r.to if r else ob.severity
    al = next((a for a in analysis.alerts if a.id == target_id), None)
    if al is None:
        raise ValueError(f"{target_id} não é obrigação nem alerta da última análise")
    if not al.location.criterion_id:
        raise ValueError(f"o alerta {target_id} não está ligado a um critério")
    r = al.severity_reclassification
    return "alerta", al.location.criterion_id, al.severity, r.to if r else al.severity


def target_criterion(analysis: AnalysisReport, target_id: str) -> str:
    return _target(analysis, target_id)[1]


def record(
    path: Path,
    doc: SpecDocument,
    analysis: AnalysisReport,
    ctx: KeyContext,
    *,
    target_id: str,
    to: Severity,
    by: str,
    on: date,
    justification: str | None,
    origin: HumanOrigin = "nao_interativo",
) -> Reclassification:
    """Valida e grava. ``origin`` vem do CLI; nada aqui lê variável de ambiente."""
    if not (justification or "").strip():
        raise ValueError(
            "toda reclassificação exige --justificativa (texto com algo além de espaços)"
        )
    if not by.strip():
        raise ValueError("informe --por")
    kind, cid, original, effective = _target(analysis, target_id)
    if to == effective:
        raise ValueError(f"{target_id} já está com severidade {to}; nada muda")
    seq = len(load_entries(path))
    rec = Reclassification(
        id="RS-" + _sha([target_id, str(to), by, on.isoformat(), justification, seq])[:8],
        target_id=target_id,
        target_kind=kind,
        criterion_id=cid,
        original=original,
        to=to,
        by=redact(by),
        on=on,
        justification=redact((justification or "").strip()),
        origin=origin,
        status="confirmada" if origin == "terminal_interativo" else "nao_confirmada",
        key=reuse_key(doc, analysis, cid, ctx),
    )
    _append(path, rec)
    return rec


def _effective(
    entries: Sequence[Entry],
) -> tuple[list[tuple[Reclassification, str | None]], list[str]]:
    confirmations = {
        e.confirms: (i, e.id) for i, e in enumerate(entries) if isinstance(e, ReclassConfirmation)
    }
    eff: list[tuple[int, Reclassification, str | None]] = []
    unconfirmed: list[str] = []
    for i, e in enumerate(entries):
        if not isinstance(e, Reclassification):
            continue
        if e.status == "confirmada" and e.origin == "terminal_interativo":
            eff.append((i, e, None))
        elif e.id in confirmations:
            pos, conf = confirmations[e.id]
            eff.append((pos, e, conf))
        else:
            unconfirmed.append(e.id)
    eff.sort(key=lambda x: x[0])
    return [(e, c) for _, e, c in eff], unconfirmed


def _valid(
    doc: SpecDocument, analysis: AnalysisReport, r: Reclassification, ctx: KeyContext
) -> bool:
    known = {c.criterion_id for c in analysis.criterion_decisions} or set(analysis.criteria_found)
    if r.criterion_id not in known:
        return False
    try:
        return reuse_key(doc, analysis, r.criterion_id, ctx) == r.key
    except KeyError:
        return False


def record_confirmation(
    path: Path,
    doc: SpecDocument,
    analysis: AnalysisReport,
    ctx: KeyContext,
    *,
    reclass_id: str,
    on: date,
) -> ReclassConfirmation:
    entries = load_entries(path)
    target = next(
        (e for e in entries if isinstance(e, Reclassification) and e.id == reclass_id), None
    )
    if target is None:
        raise ValueError(f"reclassificação {reclass_id} não existe em {LOG_NAME}")
    _, unconfirmed = _effective(entries)
    if reclass_id not in unconfirmed:
        raise ValueError(f"reclassificação {reclass_id} já está confirmada")
    if not _valid(doc, analysis, target, ctx):
        raise ValueError(
            f"reclassificação {reclass_id} expirou (o critério mudou); registre uma nova"
        )
    conf = ReclassConfirmation(
        id="RC-" + _sha([reclass_id, on.isoformat(), len(entries)])[:8], confirms=reclass_id, on=on
    )
    _append(path, conf)
    return conf


def find(path: Path, reclass_id: str) -> Reclassification | None:
    return next(
        (e for e in load_entries(path) if isinstance(e, Reclassification) and e.id == reclass_id),
        None,
    )


def apply(
    doc: SpecDocument, analysis: AnalysisReport, entries: Sequence[Entry], ctx: KeyContext
) -> AnalysisReport:
    """Marca as reclassificações efetivas e válidas. Não toca em decisão, bloqueio nem perguntas."""
    effective, unconfirmed = _effective(entries)
    current: dict[str, SeverityReclassification | None] = {}
    expired: list[str] = []
    for r, conf in effective:
        if not _valid(doc, analysis, r, ctx):
            expired.append(r.id)
            continue
        current[r.target_id] = (
            None
            if r.to == r.original
            else SeverityReclassification(
                decision_id=r.id,
                original=r.original,
                to=r.to,
                by=r.by,
                on=r.on,
                justification=r.justification,
                origin=r.origin,
                confirmed_by=conf,
            )
        )
    obligations = [
        o.model_copy(update={"severity_reclassification": current[o.id]}) if o.id in current else o
        for o in analysis.obligations
    ]
    alerts = [
        a.model_copy(update={"severity_reclassification": current[a.id]}) if a.id in current else a
        for a in analysis.alerts
    ]
    return analysis.model_copy(
        update={
            "obligations": obligations,
            "alerts": alerts,
            "unconfirmed_reclassifications": unconfirmed,
            "expired_reclassifications": sorted(set(expired)),
        }
    ).with_findings()


def summary_lines(a: AnalysisReport) -> list[str]:
    """CA-P2-008: o original continua visível; a reclassificação não libera nada."""
    out: list[str] = []
    items = [(o.id, o.severity_reclassification) for o in a.obligations] + [
        (x.id, x.severity_reclassification) for x in a.alerts
    ]
    for tid, r in items:
        if r is None:
            continue
        out.append(
            f"severidade reclassificada por pessoa: {tid} {r.original} → {r.to} por {r.by} "
            f"({r.justification}); original preservada; não libera nada (liberar é 'sdqe "
            "decidir'); o registro não autentica quem decidiu"
        )
    if a.unconfirmed_reclassifications:
        out.append(
            "reclassificação aguardando confirmação em terminal: "
            + ", ".join(a.unconfirmed_reclassifications)
        )
    if a.expired_reclassifications:
        out.append("reclassificação expirada: " + ", ".join(a.expired_reclassifications))
    return out
