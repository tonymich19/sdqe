"""Documentos JSON trocados entre os cinco agentes e persistidos em cada execução.

As classes de alerta (Critical/Warning/Info), os estados de teste (passou, falhou,
não executou), os estados de mutação (Killed/Survived/Invalid/Equivalent) e a fórmula
do Mutation Score seguem a documentação aprovada. A forma dos documentos, os nomes
dos campos e a versão ``1.0`` são escolhas de implementação.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1.0"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _now() -> datetime:
    return datetime.now(UTC)


class Envelope(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    kind: str
    generated_at: datetime = Field(default_factory=_now)


class StepError(_Strict):
    """Falha registrada de uma etapa (RNF07)."""

    step: str
    code: str
    message: str
    detail: str | None = None


# ---------------------------------------------------------------- Agente 1


class Severity(StrEnum):
    CRITICAL = "Critical"
    WARNING = "Warning"
    INFO = "Info"


class Location(_Strict):
    line: int | None = Field(default=None, ge=1)
    requirement_id: str | None = None
    criterion_id: str | None = None


class Alert(_Strict):
    id: str
    severity: Severity
    code: str
    message: str
    location: Location
    source: Literal["estrutural", "semantica"]
    suggestion: str | None = None


class AnalysisReport(Envelope):
    kind: Literal["analysis"] = "analysis"
    spec_path: str
    spec_sha256: str
    requirements_found: list[str]
    criteria_found: list[str]
    alerts: list[Alert]
    blocked_requirements: list[str] = Field(
        description="Requisitos com alerta Critical: não recebem testes gerados."
    )
    semantic_review: Literal["executada", "nao_executada", "falhou"]
    errors: list[StepError] = []


# ---------------------------------------------------------------- Agente 2


class CriterionPlan(_Strict):
    criterion_id: str
    automatable: bool
    reason: str | None = None
    test_names: list[str] = []

    @model_validator(mode="after")
    def _check(self) -> CriterionPlan:
        if not self.automatable and not (self.reason and self.reason.strip()):
            raise ValueError("critério não automatizável precisa de motivo")
        if self.automatable and not self.test_names:
            raise ValueError("critério automatizável precisa de ao menos um teste")
        return self


class GeneratedTestFile(_Strict):
    requirement_id: str
    path: str | None
    sha256: str | None
    fingerprint: str
    criteria: list[CriterionPlan]
    status: Literal["gerado", "mantido", "rejeitado"]
    rejection_reason: str | None = None


class GenerationReport(Envelope):
    kind: Literal["generation"] = "generation"
    adapter: str
    files: list[GeneratedTestFile]
    skipped_blocked: list[str] = Field(description="Requisitos bloqueados por Critical.")
    errors: list[StepError] = []


# ---------------------------------------------------------------- Agente 3


class TestOutcome(StrEnum):
    PASSED = "passou"
    FAILED = "falhou"
    ERROR = "nao_executou"


class TestResult(_Strict):
    test_id: str
    name: str
    file: str | None = None
    outcome: TestOutcome
    message: str | None = None
    criterion_ids: list[str] = []
    duration_s: float | None = None

    @model_validator(mode="after")
    def _message_on_problem(self) -> TestResult:
        if self.outcome is not TestOutcome.PASSED and not self.message:
            raise ValueError("teste que falhou ou não executou precisa de mensagem (RF03.2)")
        return self


class ExecutionReport(Envelope):
    kind: Literal["execution"] = "execution"
    adapter: str
    command: list[str]
    exit_code: int | None
    results: list[TestResult]
    expected_files: list[str] = []
    global_success: bool
    errors: list[StepError] = []

    @model_validator(mode="after")
    def _global_rule(self) -> ExecutionReport:
        # RF03.3: sucesso global só quando todos os testes previstos rodam e passam.
        all_ok = (
            bool(self.results)
            and not self.errors
            and all(r.outcome is TestOutcome.PASSED for r in self.results)
        )
        if self.global_success and not all_ok:
            raise ValueError("global_success incompatível com os resultados")
        return self


# ---------------------------------------------------------------- Agente 4


class CriterionCoverage(_Strict):
    criterion_id: str
    text: str
    status: Literal["coberto", "sem_teste", "avaliacao_humana", "bloqueado_critical"]
    tests: list[TestResult] = []
    note: str | None = None


class RequirementCoverage(_Strict):
    requirement_id: str
    title: str
    criteria: list[CriterionCoverage]


class CoverageReport(Envelope):
    kind: Literal["coverage"] = "coverage"
    spec_sha256: str
    requirements: list[RequirementCoverage]
    automatable_total: int
    automatable_with_test: int
    human_review: int
    blocked: int
    uncovered_criteria: list[str]
    tests_without_criterion: list[str] = []
    summary: str


class ChangeKind(StrEnum):
    ADDED = "adicionado"
    CHANGED = "alterado"
    REMOVED = "removido"


class CriterionChange(_Strict):
    criterion_id: str
    requirement_id: str
    change: ChangeKind
    before: str | None = None
    after: str | None = None
    tests_to_review: list[str] = []
    coverage_gap: bool = False


class RequirementChange(_Strict):
    requirement_id: str
    change: ChangeKind
    fields_changed: list[str] = []
    tests_to_review: list[str] = []


class ImpactReport(Envelope):
    kind: Literal["impact"] = "impact"
    previous: InputVersions
    current: InputVersions
    requirements: list[RequirementChange]
    criteria: list[CriterionChange]
    tests_to_review: list[str]
    unchanged: bool


# ---------------------------------------------------------------- Agente 5


class MutationStatus(StrEnum):
    KILLED = "Killed"
    SURVIVED = "Survived"
    INVALID = "Invalid"
    EQUIVALENT = "Equivalent"


class MutantResult(_Strict):
    id: str
    family: Literal["comparador", "logico", "booleano", "limite_numerico"]
    file: str
    line: int
    column: int
    original: str
    replacement: str
    status: MutationStatus | None
    evidence: str
    killing_tests: list[str] = []
    equivalence_justification: str | None = None
    duration_s: float | None = None


class MutationReport(Envelope):
    kind: Literal["mutation"] = "mutation"
    reference_passed: bool
    reference_message: str | None = None
    mutants: list[MutantResult]
    killed: int
    survived: int
    invalid: int
    equivalent: int
    unclassified: int
    score: float | None
    score_display: str
    originals_intact: bool | None
    errors: list[StepError] = []


# ---------------------------------------------------------------- Execução


class RunStatus(StrEnum):
    COMPLETE = "completa"
    INCOMPLETE = "incompleta"


class InputVersions(_Strict):
    """Identificação das entradas usadas (RNF04)."""

    spec_path: str
    spec_sha256: str
    app_sha256: str | None = None
    tests_sha256: str | None = None
    git_commit: str | None = None
    label: str | None = None


class RunManifest(Envelope):
    kind: Literal["run"] = "run"
    run_id: str
    sdqe_version: str
    command: str
    status: RunStatus
    inputs: InputVersions
    steps: dict[str, Literal["ok", "falhou", "pulado"]]
    artifacts: dict[str, str]
    errors: list[StepError] = []
    finished_at: datetime | None = None


ImpactReport.model_rebuild()
