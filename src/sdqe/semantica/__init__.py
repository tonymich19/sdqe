"""Motor semântico da 0.2.0: obrigações, dimensões e decisão determinística (M3)."""

from sdqe.semantica.motor import (
    DECISION_RULES_VERSION,
    Decisions,
    conversion_losses,
    critical_testability,
    decide,
    gate_message,
    not_applicable_marks,
    obligation_id,
    reaggregate,
)
from sdqe.semantica.proposta import (
    AsyncProposal,
    Decomposition,
    DependencyProposal,
    EvidenceProposal,
    ObligationProposal,
    SourceConflictProposal,
)

__all__ = [
    "DECISION_RULES_VERSION",
    "AsyncProposal",
    "Decisions",
    "Decomposition",
    "DependencyProposal",
    "EvidenceProposal",
    "ObligationProposal",
    "SourceConflictProposal",
    "conversion_losses",
    "critical_testability",
    "decide",
    "gate_message",
    "not_applicable_marks",
    "obligation_id",
    "reaggregate",
]
