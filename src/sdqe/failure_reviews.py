"""Revisão humana de falhas (``sdqe revisar-falha``) e registros humanos do ciclo (N-04, M1).

Escolhas de implementação:

* A pessoa confirma a origem de uma falha: ``codigo`` (não conformidade), ``teste`` (teste
  com defeito) ou ``spec`` (spec em revisão). O registro fica em
  ``.sdqe/revisoes-falhas.json`` com quem revisou, quando, o motivo e três hashes: do
  critério, do arquivo do teste (ou roteiro) e do código da aplicação.
* A revisão vale enquanto os três hashes forem iguais aos atuais. Qualquer mudança a
  invalida, e a falha volta a "em investigação" nos indicadores (CA-018).
* As falhas revisáveis são as do ``coverage.json`` do ciclo mais recente que mediu a
  cobertura. Sem ciclo, o comando recusa.
* O ciclo grava ``registros_humanos.json`` com as revisões e a rastreabilidade como estavam
  na execução, e a validade de cada revisão.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from sdqe.agents import test_quality
from sdqe.approvals import criterion_sha
from sdqe.contracts import CoverageReport, FailureTriage, SpecDocument
from sdqe.contracts.reviews import (
    CheckedFailureReview,
    ConfirmedOrigin,
    FailureReview,
    FailureReviewsFile,
    HumanRecordsReport,
    InvalidReason,
)
from sdqe.contracts.spec_mutation import TraceabilityFile
from sdqe.project import FAILURE_REVIEWS, ConfigError, Project, tree_hash


def _sha_file(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _app_sha(project: Project) -> str:
    return tree_hash(project.root, project.config.source_paths)


def _latest_failures(project: Project) -> tuple[CoverageReport, list[FailureTriage]]:
    runs = project.state_dir / "runs"
    for d in sorted(runs.iterdir(), reverse=True) if runs.is_dir() else []:
        path = d / "coverage.json"
        if not path.is_file():
            continue
        cov = CoverageReport.model_validate_json(path.read_text(encoding="utf-8"))
        return cov, cov.failures
    raise ConfigError("nenhum ciclo com cobertura medida; rode 'sdqe ciclo' antes")


def _item_path(project: Project, cov: CoverageReport, f: FailureTriage) -> Path | None:
    for rc in cov.requirements:
        for cc in rc.criteria:
            if cc.criterion_id != f.criterion_id:
                continue
            if f.kind == "manual" and cc.manual_result is not None:
                return project.inside(cc.manual_result.path)
            for t in cc.tests:
                if t.test_id == f.item:
                    rel = t.file or test_quality.test_file(project, t.test_id)
                    return project.inside(rel) if rel else None
    return None


def load(project: Project) -> FailureReviewsFile:
    path = project.inside(FAILURE_REVIEWS)
    if not path.is_file():
        return FailureReviewsFile()
    return FailureReviewsFile.model_validate_json(path.read_text(encoding="utf-8"))


def review(
    project: Project,
    doc: SpecDocument,
    criterion_id: str,
    origin: ConfirmedOrigin,
    by: str,
    reason: str,
) -> list[FailureReview]:
    if not by.strip():
        raise ConfigError("informe quem revisou (--por)")
    if not reason.strip():
        raise ConfigError("informe o motivo da revisão (--motivo)")
    current = {c.id: criterion_sha(r.id, c) for r, c in doc.all_criteria()}
    if criterion_id not in current:
        raise ConfigError(f"{criterion_id} não existe na spec atual")
    cov, failures = _latest_failures(project)
    mine = [f for f in failures if f.criterion_id == criterion_id]
    if not mine:
        raise ConfigError(f"{criterion_id}: sem falha registrada no último ciclo")
    when = datetime.now(UTC).isoformat(timespec="seconds")
    app = _app_sha(project)
    new = []
    for f in mine:
        path = _item_path(project, cov, f)
        new.append(
            FailureReview(
                criterion_id=criterion_id,
                item=f.item,
                kind=f.kind,
                confirmed_origin=origin,
                reason=reason.strip(),
                reviewed_by=by.strip(),
                reviewed_at=when,
                criterion_sha256=current[criterion_id],
                item_sha256=_sha_file(path) if path else None,
                app_sha256=app,
            )
        )
    data = load(project)
    data = data.model_copy(update={"reviews": [*data.reviews, *new]})
    path = project.inside(FAILURE_REVIEWS)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return new


def _item_sha_now(project: Project, cov: CoverageReport | None, r: FailureReview) -> str | None:
    if cov is not None:
        f = FailureTriage(
            criterion_id=r.criterion_id,
            kind=r.kind,
            item=r.item,
            origin="teste",
            basis="",
            recheck=[],
        )
        path = _item_path(project, cov, f)
        if path is not None:
            return _sha_file(path)
    return None


def human_records(
    project: Project, doc: SpecDocument, coverage: CoverageReport | None
) -> HumanRecordsReport:
    """Revisões (com validade) e rastreabilidade como estão nesta execução."""
    current = {c.id: criterion_sha(r.id, c) for r, c in doc.all_criteria()}
    app = _app_sha(project)
    checked = []
    for r in load(project).reviews:
        bad: list[InvalidReason] = []
        if current.get(r.criterion_id) != r.criterion_sha256:
            bad.append("criterio_alterado")
        if r.app_sha256 != app:
            bad.append("codigo_alterado")
        if r.item_sha256 is None or _item_sha_now(project, coverage, r) != r.item_sha256:
            bad.append("teste_alterado")
        checked.append(
            CheckedFailureReview(**r.model_dump(), valid=not bad, invalid_reasons=sorted(bad))
        )
    trace_path = project.inside(project.config.spec_mutation.traceability)
    links = []
    if trace_path.is_file():
        try:
            links = TraceabilityFile.model_validate(
                json.loads(trace_path.read_text(encoding="utf-8"))
            ).links
        except (ValueError, ValidationError) as exc:
            raise ConfigError(f"rastreabilidade inválida: {exc}") from exc
    return HumanRecordsReport(
        failure_reviews=checked,
        failure_reviews_sha256=_sha_file(project.inside(FAILURE_REVIEWS)),
        traceability=links,
        traceability_sha256=_sha_file(trace_path),
    )
