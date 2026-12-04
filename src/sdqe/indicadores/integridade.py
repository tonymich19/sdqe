"""Integridade referencial das evidências de um documento indicators.v1 (RF-008)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sdqe.indicadores.documento import collect_refs
from sdqe.indicadores.leitura import sha256_file

_MISSING = object()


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


def resolve(data: Any, pointer: str) -> Any:
    """Valor apontado por um JSON Pointer (RFC 6901) ou ``_MISSING``."""
    if pointer == "":
        return data
    if not pointer.startswith("/"):
        return _MISSING
    node = data
    for raw in pointer[1:].split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            return _MISSING
    return node


def _items(data: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        it
        for ind in (data.get("indicators") or {}).values()
        if isinstance(ind, dict)
        for it in ind.get("items") or []
        if isinstance(it, dict)
    ]


def verificar(data: dict[str, Any], root: Path) -> list[Violation]:
    evidences = {e["id"]: e for e in data.get("evidence") or []}
    artifacts = {a["id"]: a for a in data.get("artifacts") or []}
    runs = {r["run_id"] for r in data.get("runs") or []}
    out: list[Violation] = []
    for ref in sorted(collect_refs(data.get("indicators"))):
        if ref not in evidences:
            out.append(Violation("evidencia_inexistente", ref, "-", "-"))
    loaded: dict[str, Any] = {}
    hash_reported: set[str] = set()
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
        if aid not in hash_reported and sha256_file(path) != art.get("sha256"):
            hash_reported.add(aid)
            out.append(Violation("hash_divergente", eid, aid, ptr))
        if aid not in loaded:
            try:
                loaded[aid] = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                loaded[aid] = _MISSING
        if resolve(loaded[aid], ptr) is _MISSING:
            out.append(Violation("ponteiro_invalido", eid, aid, ptr))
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
            ):
                out.append(Violation("id_inexistente", eid, e["artifact"], e["pointer"]))
    return out
