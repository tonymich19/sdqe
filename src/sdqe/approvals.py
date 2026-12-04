"""Classificação automático/manual: proposta do SDQE e aprovação humana (etapa 6).

Escolhas de implementação:

* O gerador propõe, para cada critério, ``automatico`` ou ``manual`` com motivo e
  dependências. A proposta mais recente fica em ``.sdqe/estado/classificacao-proposta.json``.
* Uma pessoa designada aprova ou corrige com ``sdqe aprovar``. A decisão fica no arquivo
  versionado ``approval.file`` com quem decidiu, quando, a proposta e o motivo da correção.
* Cada registro guarda o hash do critério. Se o critério mudar, a aprovação expira e a
  classificação volta a ficar pendente.
* A decisão aprovada manda na geração seguinte: um critério corrigido para ``manual`` recebe
  roteiro manual, e um corrigido para ``automatico`` recebe teste automático.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from sdqe.contracts import (
    AcceptanceCriterion,
    ApprovalRecord,
    ClassificationApprovals,
    ClassificationProposal,
    SpecDocument,
    TestKind,
)
from sdqe.project import ConfigError, Project


def criterion_sha(requirement_id: str, criterion: AcceptanceCriterion) -> str:
    data = f"{requirement_id}\n{criterion.id}\n{criterion.text}"
    return hashlib.sha256(data.encode("utf-8")).hexdigest()[:16]


def proposals_path(project: Project) -> str:
    return ".sdqe/estado/classificacao-proposta.json"


def save_proposals(project: Project, proposals: list[ClassificationProposal]) -> None:
    path = project.inside(proposals_path(project))
    current = {p.criterion_id: p for p in load_proposals(project)}
    current.update({p.criterion_id: p for p in proposals})
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [
        p.model_dump(mode="json") for p in sorted(current.values(), key=lambda p: p.criterion_id)
    ]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_proposals(project: Project) -> list[ClassificationProposal]:
    path = project.inside(proposals_path(project))
    if not path.is_file():
        return []
    return [ClassificationProposal.model_validate(p) for p in json.loads(path.read_text("utf-8"))]


def load(project: Project) -> ClassificationApprovals | None:
    cfg = project.config.approval
    if cfg is None:
        return None
    path = project.inside(cfg.file)
    if not path.is_file():
        return ClassificationApprovals()
    return ClassificationApprovals.model_validate_json(path.read_text(encoding="utf-8"))


def valid_approvals(project: Project, doc: SpecDocument) -> dict[str, ApprovalRecord] | None:
    """Aprovação vigente por critério (a mais recente cujo hash confere), ou None sem exigência."""
    approvals = load(project)
    if approvals is None:
        return None
    current = {c.id: criterion_sha(r.id, c) for r, c in doc.all_criteria()}
    out: dict[str, ApprovalRecord] = {}
    for rec in approvals.records:
        if current.get(rec.criterion_id) == rec.criterion_sha256:
            out[rec.criterion_id] = rec
    return out


def approve(
    project: Project,
    doc: SpecDocument,
    criteria: list[str],
    by: str,
    kind: TestKind | None,
    reason: str | None,
) -> list[ApprovalRecord]:
    cfg = project.config.approval
    if cfg is None:
        raise ConfigError("configure o bloco 'approval' no sdqe.json para registrar aprovações")
    if not by.strip():
        raise ConfigError("informe quem aprova (--por)")
    if cfg.approvers and by not in cfg.approvers:
        raise ConfigError(f"'{by}' não é pessoa designada para aprovar: {cfg.approvers}")
    proposals = {p.criterion_id: p for p in load_proposals(project)}
    current = {c.id: (r.id, c) for r, c in doc.all_criteria()}
    approvals = load(project) or ClassificationApprovals()
    new: list[ApprovalRecord] = []
    for cid in criteria:
        prop = proposals.get(cid)
        if cid not in current:
            raise ConfigError(f"{cid} não existe na spec atual")
        req_id, crit = current[cid]
        sha = criterion_sha(req_id, crit)
        if prop is None or prop.criterion_sha256 != sha:
            raise ConfigError(
                f"{cid} não tem proposta de classificação para a versão atual; rode 'sdqe ciclo'"
            )
        decided = kind or prop.proposed
        if decided != prop.proposed and not (reason and reason.strip()):
            raise ConfigError(f"{cid}: correção da classificação precisa de --motivo")
        new.append(
            ApprovalRecord(
                criterion_id=cid,
                criterion_sha256=sha,
                proposed=prop.proposed,
                decided=decided,
                corrected=decided != prop.proposed,
                reason=reason or (None if decided != prop.proposed else prop.reason),
                approved_by=by,
                approved_at=datetime.now(UTC),
            )
        )
    approvals = approvals.model_copy(
        update={"records": [*approvals.records, *new], "generated_at": datetime.now(UTC)}
    )
    path = project.inside(cfg.file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(approvals.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return new
