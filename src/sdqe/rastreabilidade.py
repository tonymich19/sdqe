"""Revisão humana das asserções (``sdqe rastrear``) e sua conferência no ciclo (RF-009).

Escolhas de implementação:

* A pessoa declara o que as asserções de um teste verificam, por critério. O registro vai
  para o arquivo de rastreabilidade (``spec_mutation.traceability``) com schema_version
  "1.1", o arquivo do teste, o sha256 desse arquivo e o hash de cada critério (o mesmo de
  ``sdqe revisar-falha``). Uma nova revisão do mesmo teste substitui a anterior.
* O teste precisa existir: o arquivo é achado pela mesma regra de ``sdqe qualificar`` e,
  quando o ID tem a forma ``arquivo::nome``, o nome do teste precisa aparecer no arquivo.
* O ciclo confere cada entrada contra os arquivos atuais. A entrada só vale sem nenhum
  motivo: ``sem_hash``, ``teste_inexistente``, ``teste_alterado`` ou ``criterio_alterado``.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pydantic import ValidationError

from sdqe.agents import test_quality
from sdqe.approvals import criterion_sha
from sdqe.contracts import SpecDocument
from sdqe.contracts.reviews import CheckedTraceEntry, TraceInvalidReason
from sdqe.contracts.spec_mutation import Coverage, TraceabilityFile, TraceEntry
from sdqe.project import ConfigError, Project


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def path(project: Project) -> Path:
    return project.inside(project.config.spec_mutation.traceability)


def load(project: Project) -> TraceabilityFile:
    p = path(project)
    if not p.is_file():
        return TraceabilityFile()
    try:
        return TraceabilityFile.model_validate(json.loads(p.read_text(encoding="utf-8")))
    except (ValueError, ValidationError) as exc:
        raise ConfigError(f"rastreabilidade inválida: {exc}") from exc


def _criteria(doc: SpecDocument) -> dict[str, str]:
    return {c.id: criterion_sha(r.id, c) for r, c in doc.all_criteria()}


def _test_path(project: Project, test_id: str) -> str | None:
    rel = test_quality.test_file(project, test_id)
    if rel is None or not (project.root / rel).is_file():
        return None
    if "::" in test_id:
        name = test_id.rsplit("::", maxsplit=1)[1].split("[", maxsplit=1)[0]
        if name not in (project.root / rel).read_text(encoding="utf-8", errors="replace"):
            return None
    return rel


def rastrear(
    project: Project,
    doc: SpecDocument,
    test_id: str,
    criteria: list[str],
    coverage: Coverage,
    by: str,
) -> TraceEntry:
    if not by.strip():
        raise ConfigError("informe quem revisou as asserções (--por)")
    current = _criteria(doc)
    missing = [c for c in criteria if c not in current]
    if missing:
        raise ConfigError(f"critério inexistente na spec atual: {', '.join(missing)}")
    rel = _test_path(project, test_id)
    if rel is None:
        raise ConfigError(f"teste não encontrado: {test_id}")
    entry = TraceEntry(
        test=test_id,
        criteria=list(dict.fromkeys(criteria)),
        origin="pessoa",
        author=by.strip(),
        coverage=dict.fromkeys(criteria, coverage),
        test_file=rel,
        test_sha256=_sha(project.root / rel),
        criteria_sha256={c: current[c] for c in criteria},
    )
    data = load(project)
    links = [ln for ln in data.links if ln.test != test_id] + [entry]
    out = path(project)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        TraceabilityFile(schema_version="1.1", links=links).model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )
    return entry


def check(project: Project, doc: SpecDocument, links: list[TraceEntry]) -> list[CheckedTraceEntry]:
    """Cada entrada com a validade em relação aos arquivos atuais."""
    current = _criteria(doc)
    out = []
    for ln in links:
        bad: set[TraceInvalidReason] = set()
        if ln.test_sha256 is None or any(c not in ln.criteria_sha256 for c in ln.criteria):
            bad.add("sem_hash")
        file = project.root / ln.test_file if ln.test_file else None
        if file is None or not file.is_file():
            bad.add("teste_inexistente")
        elif ln.test_sha256 is not None and _sha(file) != ln.test_sha256:
            bad.add("teste_alterado")
        if any(
            c in ln.criteria_sha256 and current.get(c) != ln.criteria_sha256[c] for c in ln.criteria
        ):
            bad.add("criterio_alterado")
        out.append(CheckedTraceEntry(**ln.model_dump(), valid=not bad, invalid_reasons=sorted(bad)))
    return out
