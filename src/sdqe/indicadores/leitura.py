"""Leitura das execuções gravadas em ``.sdqe/runs`` (só ``sdqe.contracts``; CA-053).

Cada artefato é lido como JSON e validado pelo contrato do seu ``kind``. O formato vem do
``sdqe_version`` do manifest da mesma execução: um campo que o formato daquela versão
exige e que falta torna o artefato inválido (CA-052). Campos que versões antigas não
gravavam são tratados por quem calcula (por exemplo ``measured`` antes da 0.1.2, CA-014).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from sdqe.contracts import (
    AnalysisReport,
    CoverageReport,
    ExecutionReport,
    ImpactReport,
    ManualExecutionReport,
    MutationReport,
    PrdAnalysisReport,
    RunManifest,
)
from sdqe.contracts.hashing import tree_hash_pairs
from sdqe.contracts.reviews import HumanRecordsReport
from sdqe.contracts.spec_mutation import SpecMutationReport
from sdqe.contracts.test_quality import TestQualityReport

MODELS: dict[str, type[BaseModel]] = {
    "analysis": AnalysisReport,
    "prd_analysis": PrdAnalysisReport,
    "coverage": CoverageReport,
    "execution": ExecutionReport,
    "manual_execution": ManualExecutionReport,
    "impact": ImpactReport,
    "mutation": MutationReport,
    "spec_mutation": SpecMutationReport,
    "test_quality": TestQualityReport,
    "registros_humanos": HumanRecordsReport,
}

# Campos exigidos a partir de uma versão (formato detectado pelo sdqe_version).
FORMAT_REQUIRED: dict[str, list[tuple[tuple[int, ...], str]]] = {
    "coverage": [((0, 1, 2), "measured")],
    "spec_mutation": [((0, 1, 2), "indeterminate"), ((0, 1, 2), "not_measured")],
    "mutation": [((0, 1, 3), "suite"), ((0, 1, 3), "tests_sha256"), ((0, 1, 3), "source_sha256")],
}
NOT_DONE = frozenset({"falhou", "parcial", "bloqueado"})
HASH_KEYS = (
    "spec_sha256",
    "app_sha256",
    "tests_sha256",
    "prd_sha256",
    "config_sha256",
    "approvals_sha256",
    "test_approvals_sha256",
    "suite_approval_sha256",
    "manual_results_sha256",
    "failure_reviews_sha256",
    "equivalences_sha256",
    "spec_equivalences_sha256",
    "traceability_sha256",
    "spec_mutants_sha256",
    "prd_decisions_sha256",
)


def version_tuple(v: str) -> tuple[int, ...]:
    out = []
    for part in v.split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out)


@dataclass
class Loaded:
    kind: str
    status: Literal["ok", "ausente", "invalido"]
    model: Any = None
    raw: Any = None
    path: Path | None = None
    error: str | None = None
    code: str | None = None


@dataclass
class Run:
    run_id: str
    dir: Path
    rel_dir: str
    manifest: RunManifest
    raw_manifest: dict[str, Any]
    _cache: dict[str, Loaded] = field(default_factory=dict)

    @property
    def finished_at(self) -> str | None:
        v = self.raw_manifest.get("finished_at")
        return v if isinstance(v, str) else None

    @property
    def order(self) -> tuple[str, str]:
        return (self.finished_at or "", self.run_id)

    @property
    def command(self) -> str:
        return self.manifest.command

    @property
    def complete(self) -> bool:
        return self.manifest.status.value == "completa"

    @property
    def format(self) -> str:
        return self.manifest.sdqe_version

    @property
    def inputs(self) -> dict[str, str | None]:
        data = self.manifest.inputs.model_dump()
        return {k: data.get(k) for k in HASH_KEYS}

    @property
    def test_files(self) -> dict[str, str] | None:
        """inputs.test_files se ele recalcula o tests_sha256 gravado; None sem lista ou
        inconsistente (RF-009)."""
        files = self.manifest.inputs.test_files
        if files is None:
            return None
        pairs = [(f.path, f.sha256) for f in files]
        if tree_hash_pairs(pairs) != self.manifest.inputs.tests_sha256:
            return None
        return dict(pairs)

    def hashed(self, *kinds: str) -> bool:
        """Todos os artefatos têm sha256 gravado no manifest (RF-009)."""
        return all(k in self.manifest.artifact_sha256 for k in kinds)

    @property
    def steps(self) -> dict[str, str]:
        return dict(self.manifest.steps)

    def file(self, kind: str) -> Path:
        return self.dir / ("manifest.json" if kind == "manifest" else f"{kind}.json")

    def rel(self, kind: str) -> str:
        return f"{self.rel_dir}/{self.file(kind).name}"

    def load(self, kind: str) -> Loaded:
        if kind in self._cache:
            return self._cache[kind]
        self._cache[kind] = res = self._load(kind)
        return res

    def _load(self, kind: str) -> Loaded:
        if kind == "manifest":
            return Loaded(kind, "ok", self.manifest, self.raw_manifest, self.file(kind))
        path = self.file(kind)
        if not path.is_file():
            return Loaded(kind, "ausente", path=path)
        recorded = self.manifest.artifact_sha256.get(kind)
        if recorded is not None and sha256_file(path) != recorded:
            return Loaded(
                kind,
                "invalido",
                path=path,
                error="sha256 diferente do gravado no manifest",
                code="artefato_adulterado",
            )
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return Loaded(kind, "invalido", path=path, error=f"JSON inválido: {exc}")
        missing = [
            name
            for since, name in FORMAT_REQUIRED.get(kind, [])
            if version_tuple(self.format) >= since and isinstance(raw, dict) and name not in raw
        ]
        if missing:
            return Loaded(kind, "invalido", raw=raw, path=path, error=f"campos ausentes: {missing}")
        try:
            model = MODELS[kind].model_validate(raw)
        except ValidationError as exc:
            return Loaded(kind, "invalido", raw=raw, path=path, error=str(exc).splitlines()[0])
        return Loaded(kind, "ok", model, raw, path)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_runs(root: Path) -> list[Run]:
    """Execuções com manifest válido, em ordem de finished_at (empate pelo run_id)."""
    base = root / ".sdqe" / "runs"
    out: list[Run] = []
    if not base.is_dir():
        return out
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        mpath = d / "manifest.json"
        try:
            raw = json.loads(mpath.read_text(encoding="utf-8"))
            manifest = RunManifest.model_validate(raw)
        except (OSError, ValueError):
            continue
        out.append(Run(manifest.run_id, d, d.relative_to(root).as_posix(), manifest, raw))
    return sorted(out, key=lambda r: r.order)
