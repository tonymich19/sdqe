"""Registros humanos usados pelos indicadores (0.1.3, M1).

* ``FailureReview``: revisão humana de uma falha (``sdqe revisar-falha``), com a origem
  confirmada e os hashes do critério, do teste (ou roteiro) e do código no momento da revisão.
  Se um deles muda, a revisão deixa de valer (CA-018).
* ``HumanRecordsReport``: cópia, feita pelo ciclo, das revisões e da rastreabilidade como
  estavam na execução, com a validade de cada revisão e de cada entrada de rastreabilidade
  (RF-009). Os indicadores leem só este artefato,
  nunca os arquivos do projeto, para não juntar dados de momentos diferentes.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.contracts.models import Envelope, StepError
from sdqe.contracts.spec_mutation import TraceEntry

ConfirmedOrigin = Literal["codigo", "teste", "spec"]
InvalidReason = Literal["criterio_alterado", "teste_alterado", "codigo_alterado"]
TraceInvalidReason = Literal["criterio_alterado", "sem_hash", "teste_alterado", "teste_inexistente"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FailureReview(_Strict):
    criterion_id: str
    item: str = Field(description="test_id do teste ou caminho do roteiro manual que falhou")
    kind: Literal["automatico", "manual"]
    confirmed_origin: ConfirmedOrigin
    reason: str = Field(min_length=1)
    reviewed_by: str = Field(min_length=1)
    reviewed_at: str = Field(min_length=1)
    criterion_sha256: str
    item_sha256: str | None = Field(description="arquivo do teste ou do roteiro; None = ausente")
    app_sha256: str


class FailureReviewsFile(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    reviews: list[FailureReview] = []


class CheckedFailureReview(FailureReview):
    valid: bool
    invalid_reasons: list[InvalidReason] = []


class CheckedTraceEntry(TraceEntry):
    """Entrada de rastreabilidade conferida pelo ciclo contra os arquivos atuais (RF-009)."""

    valid: bool
    invalid_reasons: list[TraceInvalidReason] = Field(default_factory=list)


class HumanRecordsReport(Envelope):
    kind: Literal["human_records"] = "human_records"
    failure_reviews: list[CheckedFailureReview] = Field(default_factory=list)
    failure_reviews_sha256: str | None = None
    traceability: list[CheckedTraceEntry] = Field(default_factory=list)
    traceability_sha256: str | None = None
    errors: list[StepError] = Field(default_factory=list)
