"""Registro de artefatos e evidências do documento e serialização canônica (CA-049)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from sdqe.contracts.indicators import ArtifactRef, Evidence, IndicatorsDocument, dump
from sdqe.indicadores.detalhe import excerpt_for, resolve
from sdqe.indicadores.leitura import Run, sha256_file


class Registry:
    """Artefatos (``<run_id>/<kind>``) e evidências citadas pelo id ``ev-<hash>``.

    O id da evidência depende só do artefato e do ponteiro: o mesmo dado tem sempre o
    mesmo id, e o documento não depende da ordem do cálculo.
    """

    def __init__(self) -> None:
        self.artifacts: dict[str, ArtifactRef] = {}
        self.evidences: dict[str, Evidence] = {}
        self.raw: dict[str, Any] = {}

    def artifact(self, run: Run, kind: str) -> str:
        aid = f"{run.run_id}/{kind}"
        if aid not in self.artifacts:
            path = run.file(kind)
            self.artifacts[aid] = ArtifactRef(
                id=aid, run_id=run.run_id, kind=kind, path=run.rel(kind), sha256=sha256_file(path)
            )
            self.raw[aid] = run.load(kind).raw
        return aid

    def pointed(self, artifact: str, pointer: str) -> Any:
        return resolve(self.raw.get(artifact), pointer)

    def evidence(self, artifact: str, pointer: str, *, line: int | None = None) -> str:
        """Id da evidência; o excerpt vem da tabela fixa de trechos (RF-016 do M4.0)."""
        eid = "ev-" + hashlib.sha256(f"{artifact}\n{pointer}".encode()).hexdigest()[:12]
        if eid not in self.evidences:
            kind = self.artifacts[artifact].kind if artifact in self.artifacts else ""
            text = excerpt_for(kind, self.pointed(artifact, pointer), pointer)
            self.evidences[eid] = Evidence(
                id=eid, artifact=artifact, pointer=pointer, line=line, excerpt=text
            )
        return eid


def collect_refs(node: Any) -> set[str]:
    """Ids de evidência citados em qualquer lista ``evidence`` do nó."""
    out: set[str] = set()
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "evidence" and isinstance(v, list):
                out |= {x for x in v if isinstance(x, str)}
            else:
                out |= collect_refs(v)
    elif isinstance(node, list):
        for v in node:
            out |= collect_refs(v)
    return out


def canonical_json(doc: IndicatorsDocument | dict[str, Any]) -> str:
    data = dump(doc) if isinstance(doc, IndicatorsDocument) else doc
    # M4.0 (D-M40-06): compacto, sem indentação. Com o detalhe da 1.1, a indentação sozinha
    # levava o documento de um projeto grande de 13 MB para 23 MB, acima do limite de 20 MB do
    # painel. As chaves continuam ordenadas: o documento segue determinístico (CA-049).
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"
