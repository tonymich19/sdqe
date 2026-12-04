"""Relatório de qualidade dos testes (``sdqe qualificar``), no pacote de contratos (0.1.3).

Movido de ``sdqe.agents.test_quality`` para que a camada de indicadores leia o relatório sem
depender dos agentes (CA-053). O agente reexporta as mesmas classes.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Level = Literal["gerado", "executavel", "passou", "qualificado", "aprovado_humano", "oficial"]
LEVELS: list[Level] = [
    "gerado",
    "executavel",
    "passou",
    "qualificado",
    "aprovado_humano",
    "oficial",
]
DefectCode = Literal[
    "sem_assercao",
    "assercao_tautologica",
    "implementacao_como_oraculo",
    "mock_do_comportamento_testado",
    "sem_criterio",
    "criterio_inexistente",
    "instavel",
    "nao_compila",
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TestDefect(_Strict):
    code: DefectCode
    detail: str


class TestQuality(_Strict):
    test_id: str
    file: str | None
    criterion_ids: list[str]
    level: Level
    defects: list[TestDefect] = []
    runs: list[str] = Field(default=[], description="resultado de cada repetição")
    detects_violation: bool | None = Field(
        default=None, description="None = sem dados de mutação para este teste"
    )
    partial_coverage: bool = False
    static_analysis: Literal["completa", "heuristica", "nao_feita"] = "nao_feita"
    file_sha256: str | None = Field(
        default=None, description="conteúdo qualificado; outro conteúdo perde a qualificação"
    )


class CriterionQuality(_Strict):
    criterion_id: str
    tests: int
    best_level: Level | None
    qualified_tests: int
    detects_violation: bool | None
    partial_coverage: bool


class TestApproval(_Strict):
    file: str
    sha256: str = Field(min_length=64, max_length=64)
    approved_by: str = Field(min_length=1)
    approved_at: str = Field(min_length=1)


class TestApprovalsFile(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    approvals: list[TestApproval] = []


class TestQualityReport(_Strict):
    kind: Literal["test_quality"] = "test_quality"
    repetitions: int
    suite: Literal["oficial", "experimental"]
    tests: list[TestQuality]
    criteria: list[CriterionQuality]
    level_counts: dict[str, int]
    notes: list[str] = []
