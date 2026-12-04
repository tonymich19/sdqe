"""Contratos da mutação da especificação (Specification Mutation Testing).

Pergunta respondida: se a regra escrita fosse outra, os testes de referência perceberiam?
Cada mutante é uma mudança semântica controlada em um critério de aceite, acompanhada de
uma implementação experimental que obedece à regra mutada. Os testes de referência rodam
sem mudar nenhum resultado esperado. Estados e fórmula do score são os mesmos da mutação
de código (Killed/Survived/Invalid/Equivalent; K / (K + S) × 100; N/A sem mutantes válidos).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from sdqe.contracts.models import Envelope, MutationStatus, StepError


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SpecOperator(StrEnum):
    RELACIONAL = "relacional"
    LIMITE = "limite"
    INVERSAO = "inversao_booleana"
    REMOCAO = "remocao_condicao"
    VALOR = "valor_esperado"
    TRANSICAO = "transicao"
    IA = "proposta_ia"


class InvalidReason(StrEnum):
    IMPLEMENTACAO = "implementacao_invalida"
    SEM_IMPLEMENTACAO = "sem_implementacao"
    NAO_REPRESENTA = "nao_representa_a_regra_mutada"
    NAO_COMPILA = "nao_compila"
    FALHA_PREEXISTENTE = "bloqueada_por_falha_preexistente"
    SEM_TESTE = "sem_teste_ligado_ao_criterio"  # histórico: hoje vira "Não medido"
    NAO_EXECUTOU = "testes_nao_executaram"
    CONTAMINACAO = "falha_fora_do_criterio"


class SpecMutant(_Strict):
    """Mudança semântica em um critério; nunca toca a spec original."""

    id: str = Field(description="SM-<CA>-<hash curto do texto mutado>; estável entre execuções")
    requirement_id: str
    criterion_id: str
    operator: SpecOperator
    original_text: str
    mutated_text: str
    rationale: str = ""

    @model_validator(mode="after")
    def _changed(self) -> SpecMutant:
        if " ".join(self.original_text.split()) == " ".join(self.mutated_text.split()):
            raise ValueError("mutante idêntico ao critério original")
        return self


class CodeEdit(_Strict):
    file: str = Field(description="caminho relativo à raiz da aplicação")
    old: str = Field(min_length=1, description="trecho exato, presente uma única vez")
    new: str


class MutantImplementation(_Strict):
    """Implementação experimental que obedece ao critério mutado (resposta da IA ou arquivo)."""

    edits: list[CodeEdit] = []
    explanation: str = ""
    equivalent_claim: str | None = Field(
        default=None,
        description="A IA acha que a regra mutada não muda o comportamento; nunca decide",
    )


class RepresentationReview(_Strict):
    represents: bool
    reason: str = Field(min_length=1)


class OutOfCriterionFailure(_Strict):
    """Teste de fora do critério que passou a falhar com o mutante (nunca vira Killed).

    O diagnóstico é só a hipótese que a rastreabilidade permite; quem decide é uma pessoa:
    associação ausente, dependência legítima entre requisitos, alteração indevida feita pela
    implementação mutante ou evidência insuficiente (decisão humana de 04/12/2026).
    """

    test: str
    linked_criteria: list[str] = []
    diagnosis: Literal["associacao_ausente", "dependencia_ou_alteracao_indevida"]


class SpecMutantResult(_Strict):
    mutant: SpecMutant
    mutated_spec_sha256: str
    implementation_origin: Literal["ia", "arquivo", "nenhuma"]
    implementation_note: str = Field(
        default="", description="'fixture' ou 'pessoa' para implementações vindas de arquivo"
    )
    edits: list[CodeEdit] = []
    representation: Literal[
        "nao_verificada", "revisada_por_ia", "rejeitada_pela_ia", "declarada_em_arquivo"
    ] = "nao_verificada"
    status: MutationStatus | None
    invalid_reason: InvalidReason | None = None
    evidence: str
    relevant_tests: list[str] = []
    killing_tests: list[str] = []
    other_failures: list[str] = []
    out_of_criterion: list[OutOfCriterionFailure] = []
    needs_human_review: bool = False
    equivalence_justification: str | None = None
    ai_equivalence_claim: str | None = None
    duration_s: float | None = None

    @model_validator(mode="after")
    def _rules(self) -> SpecMutantResult:
        if self.status is MutationStatus.KILLED and not self.killing_tests:
            raise ValueError("Killed exige ao menos um teste do critério que falhou")
        if self.status is MutationStatus.INVALID and self.invalid_reason is None:
            raise ValueError("Invalid exige o motivo")
        if self.status is MutationStatus.EQUIVALENT and not self.equivalence_justification:
            raise ValueError("Equivalent exige justificativa registrada por uma pessoa")
        return self


class ExperimentalTest(_Strict):
    """Proposta de teste para um sobrevivente; esperado só do critério ORIGINAL."""

    code: str = ""
    explanation: str = ""
    spec_gap: str | None = Field(
        default=None,
        description="O critério original não determina o comportamento que distingue o mutante",
    )


class SurvivorProposal(_Strict):
    mutant_id: str
    status: Literal["teste_valido", "teste_rejeitado", "lacuna_na_spec", "nao_gerado"]
    file: str | None = None
    evidence: str
    promoted: Literal[False] = Field(
        default=False, description="Proposta experimental: nunca entra sozinha na suíte"
    )


class SpecMutationReport(Envelope):
    kind: Literal["spec_mutation"] = "spec_mutation"
    spec_sha256: str
    tests_sha256: str
    source_sha256: str
    suite: Literal["oficial", "experimental"]
    suite_note: str
    traceability_note: str = "pelo ID do critério no nome do teste"
    criterion_coverage: dict[str, Coverage] = Field(
        default_factory=dict,
        description="Melhor cobertura declarada por critério; completa não prova ausência de "
        "defeitos",
    )
    max_per_requirement: int
    baseline_passed: list[str]
    baseline_not_passed: list[str]
    mutants: list[SpecMutantResult]
    killed: int
    survived: int
    invalid: int
    equivalent: int
    indeterminate: int = 0
    not_measured: int = 0
    unclassified: int
    score: float | None
    score_display: str
    originals_intact: bool
    survivor_proposals: list[SurvivorProposal] = Field(default_factory=list)
    by_operator: dict[str, dict[str, int]] = Field(
        default_factory=dict,
        description="Estados por operador, para medir quais operadores geram mutantes úteis",
    )
    errors: list[StepError] = Field(default_factory=list)


Coverage = Literal["completa", "parcial", "sem_cobertura", "indeterminada"]


class TraceEntry(_Strict):
    """Liga testes que não têm o ID do critério no nome (ex.: suíte própria do projeto)."""

    test: str = Field(min_length=3, description="trecho do ID do teste (test_id contém este texto)")
    criteria: list[str] = Field(min_length=1)
    origin: Literal["pessoa", "inferida"]
    author: str = Field(min_length=1)
    coverage: dict[str, Coverage] = Field(
        default_factory=dict,
        description="Por critério: o que as ASSERÇÕES do teste verificam (não o nome do teste "
        "nem o código executado). Ausente = indeterminada. 'sem_cobertura' (roda mas não "
        "verifica) não conta como teste do critério",
    )
    gaps: dict[str, str] = Field(
        default_factory=dict, description="Por critério: a parte que o teste não verifica"
    )
    # RF-009 (hardening do M1): o que a pessoa revisou, gravado por ``sdqe rastrear``.
    test_file: str | None = Field(default=None, description="arquivo do teste, relativo à raiz")
    test_sha256: str | None = Field(default=None, description="sha256 do arquivo revisado")
    criteria_sha256: dict[str, str] = Field(
        default_factory=dict, description="hash de cada critério revisado (o de revisar-falha)"
    )


class TraceabilityFile(_Strict):
    schema_version: Literal["1.0", "1.1"] = Field(
        default="1.0", description="1.1: entradas com test_file, test_sha256 e criteria_sha256"
    )
    links: list[TraceEntry] = []


class SuiteApproval(_Strict):
    """Registro humano que torna oficial uma suíte congelada (hash dos arquivos de teste)."""

    schema_version: Literal["1.0"] = "1.0"
    approved_by: str = Field(min_length=1)
    approved_at: str = Field(min_length=1)
    tests_sha256: str = Field(min_length=64, max_length=64)


class SpecMutationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_per_requirement: int = Field(default=5, ge=1)
    ai_proposals: bool = True
    review: bool = True
    investigate_survivors: bool = True
    timeout_s: float = Field(default=120, gt=0)
    implementations: str = ".sdqe/mutantes-spec.json"
    equivalences: str = ".sdqe/equivalencias-spec.json"
    suite_approval: str = ".sdqe/suite-oficial.json"
    traceability: str = ".sdqe/rastreabilidade.json"
