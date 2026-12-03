"""Contratos JSON versionados do SDQE (escolha de implementação, v1.0).

Todos os documentos persistidos herdam de :class:`Envelope`, que carrega
``schema_version`` e ``kind``. Um consumidor externo identifica o tipo e a versão
de qualquer arquivo JSON do SDQE sem depender de dashboard (RNF08).
"""

from sdqe.contracts.models import (
    SCHEMA_VERSION,
    Alert,
    AnalysisReport,
    ChangeKind,
    CoverageReport,
    CriterionChange,
    CriterionCoverage,
    CriterionPlan,
    Envelope,
    ExecutionReport,
    GeneratedTestFile,
    GenerationReport,
    ImpactReport,
    InputVersions,
    Location,
    MutantResult,
    MutationReport,
    MutationStatus,
    RequirementChange,
    RequirementCoverage,
    RunManifest,
    RunStatus,
    Severity,
    StepError,
    TestOutcome,
    TestResult,
)
from sdqe.contracts.spec import AcceptanceCriterion, Requirement, SpecDocument

__all__ = [
    "SCHEMA_VERSION",
    "AcceptanceCriterion",
    "Alert",
    "AnalysisReport",
    "ChangeKind",
    "CoverageReport",
    "CriterionChange",
    "CriterionCoverage",
    "CriterionPlan",
    "Envelope",
    "ExecutionReport",
    "GeneratedTestFile",
    "GenerationReport",
    "ImpactReport",
    "InputVersions",
    "Location",
    "MutantResult",
    "MutationReport",
    "MutationStatus",
    "Requirement",
    "RequirementChange",
    "RequirementCoverage",
    "RunManifest",
    "RunStatus",
    "Severity",
    "SpecDocument",
    "StepError",
    "TestOutcome",
    "TestResult",
]
