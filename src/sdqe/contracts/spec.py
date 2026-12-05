"""Modelo interno de uma especificação Markdown já interpretada."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExampleRow(_Strict):
    """Linha de dados de ``Examples`` de um Scenario Outline (DEF-GHK-001)."""

    line: int = Field(ge=1)
    values: dict[str, str]


class AcceptanceCriterion(_Strict):
    id: str = Field(pattern=r"^CA-\d+$")
    text: str
    line: int = Field(ge=1)
    examples: tuple[ExampleRow, ...] = Field(
        default=(), description="Linhas de Examples do cenário cujo passo usa parâmetros"
    )


class Requirement(_Strict):
    id: str = Field(pattern=r"^(RF|RNF)-\d+$")
    kind: Literal["funcional", "nao_funcional"]
    title: str
    description: str
    criteria: tuple[AcceptanceCriterion, ...] = ()
    line: int = Field(ge=1)
    has_description_section: bool = True
    has_criteria_section: bool = True
    prd_rules: tuple[str, ...] = Field(
        default=(), description="Regras do PRD citadas na seção opcional 'Origem no PRD'"
    )


class SpecDocument(_Strict):
    path: str
    sha256: str
    requirements: tuple[Requirement, ...] = ()

    def requirement(self, req_id: str) -> Requirement | None:
        return next((r for r in self.requirements if r.id == req_id), None)

    def all_criteria(self) -> list[tuple[Requirement, AcceptanceCriterion]]:
        return [(r, c) for r in self.requirements for c in r.criteria]
