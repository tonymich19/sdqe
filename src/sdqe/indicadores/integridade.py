"""Integridade referencial das evidências de um documento indicators.v1 (RF-008)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sdqe.contracts import AnalysisReport
from sdqe.indicadores.detalhe import (
    ABSENT,
    ENTRIES,
    FIELDS,
    META,
    STATUS_KEYS,
    excerpt_for,
    get_path,
    project,
    resolve,
)
from sdqe.indicadores.detalhe import ABSENT as _MISSING
from sdqe.indicadores.documento import collect_refs
from sdqe.indicadores.leitura import sha256_file


@dataclass(frozen=True)
class Violation:
    code: str
    evidence: str
    artifact: str
    pointer: str

    def line(self) -> str:
        return (
            f"{self.code} evidence={self.evidence} artifact={self.artifact} pointer={self.pointer}"
        )


def _items(data: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        it
        for ind in (data.get("indicators") or {}).values()
        if isinstance(ind, dict)
        for it in ind.get("items") or []
        if isinstance(it, dict)
    ]


def _achado_do_problema(
    it: dict[str, Any],
    e: dict[str, Any],
    loaded: dict[str, Any],
    achados: dict[str, dict[str, str]],
) -> bool:
    """Item de problema do motor (DEF-ACH-001): o id é o do achado (AC-xxx), que não está no
    objeto de /semantic_problems/<j>. Aceita quando o achado recalculado do mesmo analysis.json
    tem esse id e esse ponteiro (docs/pendencias/id-do-problema-do-motor.md, opção 2). O
    documento não muda."""
    ptr = str(e.get("pointer", ""))
    if not ptr.startswith("/semantic_problems/"):
        return False
    aid = e["artifact"]
    if aid not in achados:
        try:
            rep = AnalysisReport.model_validate(loaded[aid])
        except ValueError:
            rep = None
        achados[aid] = (
            {f.id: f"/{f.ref}" for f in rep.findings if f.origin == "problema"} if rep else {}
        )
    return achados[aid].get(str(it.get("id"))) == ptr


def verificar(data: dict[str, Any], root: Path) -> list[Violation]:
    evidences = {e["id"]: e for e in data.get("evidence") or []}
    artifacts = {a["id"]: a for a in data.get("artifacts") or []}
    runs = {r["run_id"] for r in data.get("runs") or []}
    out: list[Violation] = []
    for ref in sorted(collect_refs([data.get("indicators"), data.get("change_impact")])):
        if ref not in evidences:
            out.append(Violation("evidencia_inexistente", ref, "-", "-"))
    loaded: dict[str, Any] = {}
    hash_reported: set[str] = set()
    hashed: dict[str, str] = {}
    for eid in sorted(evidences):
        e = evidences[eid]
        aid, ptr = e.get("artifact", "-"), e.get("pointer", "-")
        art = artifacts.get(aid)
        if art is None:
            out.append(Violation("artefato_inexistente", eid, aid, ptr))
            continue
        if art.get("run_id") not in runs:
            out.append(Violation("execucao_inexistente", eid, aid, ptr))
            continue
        path = root / art.get("path", "")
        if not path.is_file():
            out.append(Violation("artefato_inexistente", eid, aid, ptr))
            continue
        # o hash de cada artefato é calculado uma vez (M4.0, volume: antes era uma vez por
        # evidência); a violação continua saindo só na primeira evidência do artefato.
        if aid not in hashed:
            hashed[aid] = sha256_file(path)
        if aid not in hash_reported and hashed[aid] != art.get("sha256"):
            hash_reported.add(aid)
            out.append(Violation("hash_divergente", eid, aid, ptr))
        if aid not in loaded:
            try:
                loaded[aid] = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                loaded[aid] = _MISSING
        if resolve(loaded[aid], ptr) is _MISSING:
            out.append(Violation("ponteiro_invalido", eid, aid, ptr))
    achados: dict[str, dict[str, str]] = {}
    for it in _items(data):
        for eid in (it.get("evidence") or [])[:1]:
            e = evidences.get(eid)
            if e is None or e.get("artifact") not in loaded:
                continue
            value = resolve(loaded[e["artifact"]], e["pointer"])
            if value is _MISSING:
                continue
            if json.dumps(str(it.get("id")), ensure_ascii=False) not in json.dumps(
                value, ensure_ascii=False
            ) and not _achado_do_problema(it, e, loaded, achados):
                out.append(Violation("id_inexistente", eid, e["artifact"], e["pointer"]))
    if data.get("schema_version") != "1.0":
        out += _verificar_11(data, evidences, artifacts, loaded)
    return out


# ------------------------------------------------------------------ 1.1 (RF-017 do M4.0)


class _Ctx:
    def __init__(
        self,
        evidences: dict[str, Any],
        artifacts: dict[str, Any],
        loaded: dict[str, Any],
    ) -> None:
        self.evidences = evidences
        self.artifacts = artifacts
        self.loaded = loaded
        self.out: list[Violation] = []

    def pointed(self, eid: str) -> tuple[dict[str, Any], Any] | None:
        e = self.evidences.get(eid)
        if e is None or self.loaded.get(e.get("artifact")) in (None, _MISSING):
            return None
        value = resolve(self.loaded[e["artifact"]], e["pointer"])
        return None if value is _MISSING else (e, value)

    def bad(self, code: str, eid: str, where: str) -> None:
        e = self.evidences.get(eid) or {}
        self.out.append(Violation(code, eid, e.get("artifact", "-"), e.get("pointer", where)))


def _verificar_11(
    data: dict[str, Any],
    evidences: dict[str, Any],
    artifacts: dict[str, Any],
    loaded: dict[str, Any],
) -> list[Violation]:
    ctx = _Ctx(evidences, artifacts, loaded)
    for eid in sorted(evidences):
        e = evidences[eid]
        art = artifacts.get(e.get("artifact"))
        if art is None or loaded.get(e["artifact"]) in (None, _MISSING):
            continue
        pointed = resolve(loaded[e["artifact"]], e["pointer"])
        if e.get("excerpt") != excerpt_for(art.get("kind", ""), pointed, e["pointer"]):
            ctx.bad("trecho_divergente", eid, e["pointer"])
    for name, ind in sorted((data.get("indicators") or {}).items()):
        base = f"/indicators/{name}"
        for k, it in enumerate(ind.get("items") or []):
            if isinstance(it, dict) and it.get("detail") is not None:
                _detail(ctx, it["detail"], f"{base}/items/{k}/detail", it)
        if ind.get("gate_context") is not None:
            _detail(ctx, ind["gate_context"], f"{base}/gate_context", None)
        _counts(ctx, name, ind, base)
    ci = data.get("change_impact") or {}
    if ci.get("detail") is not None:
        _detail(ctx, ci["detail"], "/change_impact/detail", None)
    return ctx.out


def _detail(ctx: _Ctx, d: dict[str, Any], where: str, item: dict[str, Any] | None) -> None:
    table = FIELDS.get(str(d.get("type")))
    if table is None:
        ctx.bad("detalhe_sem_fonte", "-", where)
        return
    entries = ENTRIES.get(d["type"], {})
    unavailable = set(d.get("unavailable_fields") or [])
    claimed: dict[str, str] = {}
    roles: set[str] = set()
    first = "-"
    for s in d.get("sources") or []:
        eid = (s.get("evidence") or ["-"])[0]
        first = eid if first == "-" else first
        role = s.get("role")
        if role not in table or role in roles:
            ctx.bad("detalhe_sem_fonte", eid, where)
            continue
        roles.add(role)
        for f in s.get("fields") or []:
            if f in claimed:
                ctx.bad("detalhe_sem_fonte", eid, where)
            claimed[f] = role
        found = ctx.pointed(eid)
        if found is None:
            ctx.bad("detalhe_sem_fonte", eid, where)
            continue
        listed = set(s.get("fields") or [])
        for fname, path, proj in table[role]:
            value = get_path(found[1], path)
            if value is ABSENT:
                ok = fname not in d and fname not in listed and fname in unavailable
            else:
                ok = (
                    fname in d
                    and fname in listed
                    and fname not in unavailable
                    and d[fname] == project(value, proj)
                )
            if not ok:
                ctx.bad("detalhe_divergente", eid, where)
                break
    for role, fields in table.items():
        if role not in roles and any(f not in unavailable for f, _, _ in fields):
            ctx.bad("detalhe_divergente", first, where)
    extra = set(d) - META - set(entries) - set(claimed)
    if extra:
        ctx.bad("detalhe_sem_fonte", first, where)
    for name, proj in entries.items():
        if name not in d:
            if name not in unavailable:
                ctx.bad("detalhe_divergente", first, where)
            continue
        _entries(ctx, name, proj, d[name], where, item)


def _entries(
    ctx: _Ctx, name: str, proj: Any, rows: Any, where: str, item: dict[str, Any] | None
) -> None:
    used = []
    for row in rows if isinstance(rows, list) else []:
        eid = (row.get("evidence") or ["-"])[0]
        found = ctx.pointed(eid)
        if found is None:
            ctx.bad("detalhe_sem_fonte", eid, where)
            continue
        copied = {k: v for k, v in row.items() if k not in ("evidence", "used_for_state")}
        if copied != project(found[1], proj) or not isinstance(row.get("used_for_state"), bool):
            ctx.bad("detalhe_divergente", eid, where)
            continue
        if row["used_for_state"]:
            used.append((eid, row))
            if row.get("valid") is not True:
                ctx.bad("detalhe_divergente", eid, where)
    item = item or {}
    if name == "failure_reviews":
        expected = 1 if item.get("confirmed_origin") else 0
        if len(used) != expected or any(
            r.get("confirmed_origin") != item.get("confirmed_origin") for _, r in used
        ):
            ctx.bad("detalhe_divergente", used[0][0] if used else "-", where)
    elif len(used) > 1 or (used and item.get("state") != "conforme"):
        ctx.bad("detalhe_divergente", used[0][0], where)


def _counts(ctx: _Ctx, name: str, ind: dict[str, Any], base: str) -> None:
    counts = ind.get("counts") or {}
    src = ind.get("source") or {}
    arts = [a for a in src.get("artifacts") or [] if a in ctx.artifacts]
    if name == "specification_quality" and "critical" in counts:
        aid = next((a for a in arts if ctx.artifacts[a].get("kind") == "analysis"), None)
        raw = ctx.loaded.get(aid) if aid else None
        try:
            rep = AnalysisReport.model_validate(raw)
        except ValueError:
            rep = None
        sev = [a.severity.value for a in rep.alerts] if rep else []
        problems = (
            sum(
                1
                for f in rep.findings
                if f.origin == "problema" and f.severity == "Critical" and f.criterion_id
            )
            if rep
            else -1
        )
        expected = {
            "critical": sev.count("Critical"),
            "warning": sev.count("Warning"),
            "info": sev.count("Info"),
            "critical_problems": problems,
        }
        if any(counts.get(k) != v for k, v in expected.items()):
            ctx.out.append(Violation("contagem_divergente", "-", aid or "-", f"{base}/counts"))
    bd = ind.get("breakdown")
    if bd is not None:
        kind = "mutation" if name == "code_mutation_score" else "spec_mutation"
        aid = next((a for a in arts if ctx.artifacts[a].get("kind") == kind), None)
        raw = ctx.loaded.get(aid) if aid else None
        if bd.get("by_operator") != _by_operator(raw, kind):
            ctx.out.append(Violation("contagem_divergente", "-", aid or "-", f"{base}/breakdown"))


def _by_operator(raw: Any, kind: str) -> dict[str, dict[str, int]] | None:
    if not isinstance(raw, dict) or not isinstance(raw.get("mutants"), list):
        return None
    out: dict[str, dict[str, int]] = {}
    for m in raw["mutants"]:
        op = get_path(m, ("mutant", "operator") if kind == "spec_mutation" else ("family",))
        status = m.get("status") if isinstance(m, dict) else None
        if op is ABSENT or status not in STATUS_KEYS:
            return None
        row = out.setdefault(op, dict.fromkeys([*STATUS_KEYS.values(), "total"], 0))
        row[STATUS_KEYS[status]] += 1
        row["total"] += 1
    return dict(sorted(out.items()))
