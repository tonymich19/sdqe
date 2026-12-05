"""O que a IA pode propor sobre um critério (REQ-06). Nada aqui decide: o motor confere.

A IA não tem campo para marcar não aplicabilidade (REQ-14.4) nem para decidir: a decisão de
cada obrigação é calculada pelo Python a partir dos alertas conferidos e das validações.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.contracts.models import Feasibility, OperationalNeedKind


class _Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceProposal(_Proposal):
    source_id: str = Field(description="ID de uma fonte registrada ('spec' para a própria spec)")
    excerpt: str = Field(description="Trecho copiado LITERALMENTE da fonte")


class DependencyProposal(_Proposal):
    criterion_id: str = Field(description="ID exato do critério de que esta obrigação depende")
    kind: Literal["obrigatoria", "informativa"] = Field(
        description="'obrigatoria' se o teste desta obrigação não faz sentido sem o outro "
        "critério; 'informativa' se é só contexto"
    )


class AsyncProposal(_Proposal):
    """Elementos de um processo assíncrono, cada um copiado LITERALMENTE da spec, ou null."""

    trigger: str | None = None
    completion: str | None = None
    window: str | None = None
    observation: str | None = None


class OperationalNeedProposal(_Proposal):
    kind: OperationalNeedKind
    excerpt: str = Field(description="Trecho copiado LITERALMENTE do critério")


class ObligationProposal(_Proposal):
    excerpt: str = Field(
        description="Trecho copiado LITERALMENTE do critério com o resultado desta obrigação. "
        "Não separe condições conjuntas, alternativas, exceções nem negações do resultado."
    )
    precondition: str | None = None
    action: str | None = None
    expected_result: str | None = Field(
        default=None,
        description="Resultado esperado com as palavras da spec; nunca invente valores, "
        "códigos ou mensagens",
    )
    observation: list[str] = Field(
        default_factory=list, description="Formas de observar o resultado num teste"
    )
    constraints: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(
        default_factory=list,
        description="O que a spec não diz e o teste desta obrigação precisaria saber",
    )
    depends_on: list[DependencyProposal] = Field(default_factory=list)
    evidence: list[EvidenceProposal] = Field(default_factory=list)
    testability: Literal["total", "parcial", "impossivel", "indeterminada"]
    feasibility: Feasibility = "nao_determinada"
    operational_needs: list[OperationalNeedProposal] = Field(
        default_factory=list,
        description="O que a execução precisa controlar (relógio, eventos, serviço externo, "
        "infraestrutura, dados), com trecho literal do critério. Não diga se o ambiente tem "
        "essa capacidade: isso não está na spec.",
    )
    asynchronous: AsyncProposal | None = Field(
        default=None,
        description="Preencha só se a obrigação é de processo agendado, fila, integração ou "
        "outra operação assíncrona",
    )


class SourceConflictProposal(_Proposal):
    """Trecho de uma fonte declarada que contradiz o critério. A spec nunca é sobrescrita."""

    source_id: str
    excerpt: str = Field(description="Trecho copiado LITERALMENTE da fonte")
    explanation: str


@dataclass(frozen=True)
class Decomposition:
    """Proposta da IA para um critério. Vazia = sem decomposição (o critério inteiro)."""

    obligations: tuple[ObligationProposal, ...] = ()
    unresolved: tuple[str, ...] = ()
    inseparable: bool = False
    conflicts: tuple[SourceConflictProposal, ...] = ()
