"""Documentos JSON trocados entre os cinco agentes e persistidos em cada execução.

As classes de alerta (Critical/Warning/Info), os estados de teste (passou, falhou,
não executou), os estados de mutação (Killed/Survived/Invalid/Equivalent) e a fórmula
do Mutation Score seguem a documentação aprovada. A forma dos documentos, os nomes
dos campos e a versão ``1.0`` são escolhas de implementação.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from sdqe.contracts.achados import Finding, canonical_findings

SCHEMA_VERSION = "1.0"
# 1.1 (0.1.3): manifest e mutation.json ganham campos novos. A 0.1.3 lê 1.0 e 1.1; leitores
# 1.0 (como a 0.1.2) rejeitam 1.1 (docs/compatibilidade.md).
SCHEMA_VERSION_1_1 = "1.1"
SchemaVersion = Literal["1.0", "1.1"]
# 1.2 (0.2.0, DEC-06): só o analysis.json, que ganha o bloco opcional ``intake``. Os demais
# artefatos seguem em 1.0/1.1 e continuam recusando versões desconhecidas (N-09).
AnalysisSchemaVersion = Literal["1.0", "1.1", "1.2", "1.3"]
DataOrigin = Literal["real", "simulado", "nao_declarada"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _now() -> datetime:
    return datetime.now(UTC)


class Envelope(_Strict):
    schema_version: SchemaVersion = "1.0"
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


class SeverityReclassification(_Strict):
    """Reclassificação humana de severidade (P2, D-P2-01..03; Constituição, Art. V).

    Só informa: ``severity`` continua o da análise automática, e bloqueio, geração, cobertura e
    gate não mudam por causa dela (Art. VI). ``origin`` descreve o canal do registro e não
    autentica quem decidiu (mesma limitação do Human Override, D-HO-03).
    """

    decision_id: str
    original: Severity
    to: Severity
    by: str = Field(description="Quem decidiu, como declarado em --por (texto não autenticado)")
    on: date
    justification: str
    origin: Literal["terminal_interativo", "nao_interativo"]
    confirmed_by: str | None = Field(
        default=None, description="ID da linha de confirmação, quando confirmada depois"
    )


class Location(_Strict):
    line: int | None = Field(default=None, ge=1)
    requirement_id: str | None = None
    criterion_id: str | None = None


class PrdReference(_Strict):
    """Trecho do PRD (ou decisão vinculada) que motivou uma pergunta ou um alerta."""

    rule_id: str
    line: int | None = Field(default=None, ge=1)
    excerpt: str | None = Field(
        default=None, description="Texto copiado literalmente do PRD; conferido pelo SDQE"
    )


class Alert(_Strict):
    id: str
    severity: Severity
    code: str
    message: str
    location: Location
    source: Literal["estrutural", "semantica", "comparacao_prd"]
    suggestion: str | None = None
    prd_reference: PrdReference | None = None
    term: str | None = Field(
        default=None, description="Termo do critério a que o alerta se refere, quando houver"
    )
    severity_reclassification: SeverityReclassification | None = Field(
        default=None,
        description="P2: reclassificação humana efetiva; ``severity`` continua o original",
    )


class SpecClarification(_Strict):
    """Lacuna da própria spec encaminhada para esclarecimento, critério por critério."""

    alert_id: str
    requirement_id: str
    criterion_id: str | None = Field(
        description="None só quando a lacuna atinge o requisito inteiro"
    )
    line: int | None = Field(default=None, ge=1)
    excerpt: str = Field(description="Texto da spec que motivou a dúvida")
    question: str


class IntakeSource(_Strict):
    """Fonte registrada para a análise (REQ-05, 0.2.0)."""

    id: str
    path: str
    type: str
    purpose: str
    authority: Literal["define_comportamento", "esclarece", "contexto", "localizacao"]
    sha256: str


class IntakeLoss(_Strict):
    """Sinal de perda de informação na conversão do documento (REQ-04): não é defeito da spec."""

    code: Literal["conversao_suspeita"] = "conversao_suspeita"
    line: int = Field(ge=1)
    reason: str
    excerpt: str


class IntakeInfo(_Strict):
    """Classificação do documento, fontes e perdas de conversão (0.2.0, ``schema_version`` 1.2)."""

    declared_type: str | None = Field(description="Tipo declarado pela pessoa no sdqe.json")
    suggested_type: str = Field(description="Sugestão determinística por marcadores")
    effective_type: str
    markers: list[str]
    functional_checks: bool
    may_release: bool
    sources: list[IntakeSource]
    suspected_losses: list[IntakeLoss] = []
    limitations: list[str] = []


# ---------------------------------------------------------------- 0.2.0: obrigações (REQ-06..09)

Testability = Literal["total", "parcial", "impossivel", "indeterminada", "nao_aplicavel"]
ObligationDecision = Literal["liberado", "bloqueado", "pendente_revisao", "nao_aplicavel"]
CriterionDecisionValue = Literal[
    "liberado", "liberado_parcialmente", "bloqueado", "pendente_revisao", "nao_aplicavel"
]
Feasibility = Literal[
    "viavel",
    "manual",
    "automatizavel",
    "dependente_de_infraestrutura",
    "dependente_de_dados",
    "inviavel",
    "nao_determinada",
]


OperationalNeedKind = Literal[
    "controle_de_relogio",
    "simulacao_de_eventos",
    "controle_de_processo_externo",
    "infraestrutura",
    "dados",
]
Availability = Literal["disponivel", "indisponivel", "nao_determinada"]


class OperationalNeed(_Strict):
    """O que a execução precisa controlar, com o trecho literal que mostra a necessidade."""

    kind: OperationalNeedKind
    excerpt: str
    origin: Literal["regra", "ia"] = Field(
        description="regra: léxico fixo do SDQE; ia: proposta conferida no critério"
    )


class OperationalProfile(_Strict):
    """Viabilidade operacional separada da testabilidade semântica (0.2.0, REQ-23).

    A necessidade (``needs``) vem do texto. Disponibilidade do ambiente, execução manual e
    automação só deixam ``nao_determinada`` com declaração do ambiente; o SDQE não inventa
    capacidade do ambiente de teste.
    """

    needs: list[OperationalNeed] = []
    availability: Availability = "nao_determinada"
    manual_execution: Literal["possivel", "impossivel", "nao_determinada"] = "nao_determinada"
    automation: Literal["possivel", "impossivel", "nao_determinada"] = "nao_determinada"


DependencyKind = Literal[
    "obrigatoria", "informativa", "documental", "precondicao", "execucao", "resultado_esperado"
]
# MUD-06 (DV-14): tipo da condição que o critério escreve. Suficiente: dentro dela o efeito
# acontece, fora dela a spec não diz. Necessária: fora dela o efeito não acontece. Necessária e
# suficiente: os dois lados são escritos.
ConditionKind = Literal["suficiente", "necessaria", "necessaria_e_suficiente"]
# DV-13: documental e informativa nunca bloqueiam; as demais seguem o estado do alvo.
BLOCKING_DEPENDENCIES: frozenset[str] = frozenset(
    {"obrigatoria", "precondicao", "execucao", "resultado_esperado"}
)


class ObligationDependency(_Strict):
    criterion_id: str
    kind: DependencyKind = Field(
        description="obrigatoria (entre obrigações, declarada), informativa, documental "
        "(remissão), precondicao, execucao ou resultado_esperado (DV-13)"
    )
    reference_excerpt: str | None = Field(
        default=None,
        description="Trecho do critério que diz qual parte do alvo é usada (MUD-05); None = "
        "a referência não diz",
    )


class ObligationExample(_Strict):
    """Instância de um Scenario Outline: a linha de Examples e os parâmetros (DEF-GHK-001)."""

    line: int = Field(ge=1)
    values: dict[str, str]


class ObligationEvidence(_Strict):
    source_id: str
    excerpt: str
    line: int | None = Field(default=None, ge=1)


HumanOrigin = Literal["terminal_interativo", "nao_interativo"]


class ObligationOverride(_Strict):
    """Exceção humana (Human Override, D-HO-05): a pessoa liberou o que a análise não liberou.

    É exceção autorizada, nunca comprovação de qualidade (Constituição, Art. V): a severidade e
    os alertas continuam os da análise automática (CONST-002). ``origin`` descreve o canal em que
    o ato foi registrado; não autentica quem o praticou (D-HO-03).
    """

    decision_id: str
    by: str = Field(description="Quem decidiu, como declarado em --por (texto não autenticado)")
    on: date
    justification: str
    origin: HumanOrigin = Field(
        description="Canal do registro (terminal com confirmação digitada ou não); não prova "
        "que uma pessoa agiu"
    )
    confirmed_by: str | None = Field(
        default=None, description="ID da linha de confirmação, quando confirmada depois"
    )
    original_decision: ObligationDecision
    original_severity: Severity | None = None


class Obligation(_Strict):
    """Comportamento verificável de um critério (REQ-06). A decisão é sempre do Python."""

    id: str = Field(description="OB-<critério>-<hash8 do trecho normalizado>; estável")
    criterion_id: str
    requirement_id: str
    excerpt: str = Field(description="Trecho literal do critério, conferido pelo SDQE")
    condition_excerpt: str | None = Field(
        default=None,
        description="Condição comum do critério (antes do resultado), nunca partida entre "
        "obrigações",
    )
    line: int | None = Field(default=None, ge=1)
    implicit: bool = Field(
        default=False, description="Sem decomposição válida: o critério inteiro (como na 0.1.3)"
    )
    precondition: str | None = None
    action: str | None = None
    expected_result: str | None = None
    observation: list[str] = []
    constraints: list[str] = []
    missing_info: list[str] = []
    depends_on: list[ObligationDependency] = []
    evidence: list[ObligationEvidence] = []
    severity: Severity | None = None
    testability: Testability
    decision: ObligationDecision
    feasibility: Feasibility = "nao_determinada"
    operational: OperationalProfile = Field(default_factory=OperationalProfile)
    condition_kind: ConditionKind | None = Field(
        default=None,
        description="Tipo da condição escrita no critério (MUD-06); None = sem condição",
    )
    example: ObligationExample | None = Field(
        default=None,
        description="Linha de Examples desta instância; None = vale para o cenário inteiro",
    )
    reasons: list[str] = Field(default=[], description="Códigos que explicam a decisão")
    alert_ids: list[str] = []
    decision_origin: Literal["nova", "reaproveitada"] = "nova"
    reused_from: str | None = Field(
        default=None, description="ID da decisão humana reaproveitada (REQ-16)"
    )
    override: ObligationOverride | None = Field(
        default=None,
        description="Human Override: liberada por pessoa quando a análise não liberou (exceção)",
    )
    severity_reclassification: SeverityReclassification | None = Field(
        default=None,
        description="P2: reclassificação humana efetiva; ``severity`` continua o original e a "
        "decisão não muda por causa dela",
    )


class SemanticProblem(_Strict):
    """Validação determinística que não passou (REQ-08): sempre visível, nunca libera."""

    code: str
    criterion_id: str
    obligation_id: str | None = None
    message: str


class CriterionDecision(_Strict):
    criterion_id: str
    requirement_id: str
    decision: CriterionDecisionValue
    testability: Testability
    severity: Severity | None = None
    feasibility: Feasibility = "nao_determinada"
    obligations: list[str] = []
    unresolved: list[str] = Field(
        default=[], description="Partes materiais que nenhuma obrigação resolveu"
    )
    not_applicable_reason: str | None = None
    reasons: list[str] = []
    decision_origin: Literal["nova", "reaproveitada"] = "nova"
    override_obligations: list[str] = Field(
        default=[], description="Human Override: obrigações liberadas por exceção humana"
    )


class QuestionSource(_Strict):
    source_id: str
    line: int | None = Field(default=None, ge=1)
    excerpt: str


class ClarificationQuestion(_Strict):
    """Pergunta específica para a pessoa (REQ-12). Nunca afirma valor como regra."""

    id: str = Field(description="QS-<hash8 da causa>; estável enquanto a causa for a mesma")
    version: str = Field(description="Muda quando a pergunta muda; resposta antiga não vale")
    group_key: str
    missing: str = Field(description="O que está indefinido")
    why: str = Field(description="Por que impede a validação")
    decision_needed: str
    criteria: list[str]
    obligations: list[str]
    alert_ids: list[str] = []
    problem_codes: list[str] = []
    source: QuestionSource
    hypotheses: list[str] = Field(
        default=[], description="Textos da IA, sempre marcados como hipótese, nunca como regra"
    )
    status: Literal["aberta", "respondida"] = "aberta"


class CauseGroup(_Strict):
    """Achados com a mesma causa (REQ-11). Agrupar não muda nenhuma decisão."""

    id: str
    key: str
    code: str
    severity: Severity | None = None
    criteria: list[str]
    obligations: list[str]
    alert_ids: list[str] = []
    problem_codes: list[str] = []
    terms: list[str] = []
    question_id: str | None = None


class SemanticSummary(_Strict):
    raw_alerts: int
    unique_causes: int
    affected_criteria: int
    blocked_obligations: int
    pending_obligations: int


class ReviewedObligation(_Strict):
    id: str
    excerpt: str
    decision: ObligationDecision
    testability: Testability


class ReviewEvaluation(_Strict):
    decision: CriterionDecisionValue
    testability: Testability
    obligations: list[ReviewedObligation]


class ReviewRecord(_Strict):
    """Revisão independente de uma decisão sensível (REQ-10, HUM-013).

    Concordância entre a análise e o revisor não é aprovação humana: nada aqui oficializa.
    """

    criterion_id: str
    triggers: list[str]
    outcome: Literal["mantida", "pendente_revisao", "nao_revisada_teto", "falhou"]
    divergent: bool = False
    reason: str | None = None
    initial: ReviewEvaluation
    reviewer: ReviewEvaluation | None = None
    model_effective: str | None = None
    cost_usd: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_s: float | None = None


class ReuseContext(_Strict):
    """Partes da chave de reaproveitamento que vêm da execução (REQ-16)."""

    config_sha256: str
    prompt_version: str
    model: str
    sources_sha256: dict[str, str] = {}


class AnalysisReport(Envelope):
    schema_version: AnalysisSchemaVersion = "1.0"  # type: ignore[assignment]
    kind: Literal["analysis"] = "analysis"
    spec_path: str
    spec_sha256: str
    requirements_found: list[str]
    criteria_found: list[str]
    alerts: list[Alert]
    blocked_requirements: list[str] = Field(
        description="Requisitos com todos os critérios bloqueados por Critical: não recebem "
        "testes gerados."
    )
    blocked_criteria: list[str] = Field(
        default=[],
        description="Critérios afetados por alerta Critical: não recebem testes; os demais "
        "critérios do mesmo requisito seguem.",
    )
    semantic_review: Literal["executada", "nao_executada", "falhou"]
    prd_sha256: str | None = None
    prd_comparison: Literal["executada", "nao_executada", "falhou", "nao_aplicavel"] = (
        "nao_aplicavel"
    )
    clarifications: list[SpecClarification] = Field(
        default=[],
        description="Critérios encaminhados para esclarecimento; os demais seguem.",
    )
    errors: list[StepError] = []
    intake: IntakeInfo | None = Field(
        default=None, description="0.2.0: tipo do documento, fontes e perdas de conversão"
    )
    obligations: list[Obligation] = Field(
        default=[], description="0.2.0: obrigações por critério com as quatro dimensões"
    )
    criterion_decisions: list[CriterionDecision] = []
    partially_released_criteria: list[str] = Field(
        default=[],
        description="0.2.0: critérios com obrigação liberada e outra não (ou testabilidade "
        "parcial). Até a geração por obrigação (M5) não recebem testes.",
    )
    pending_review_criteria: list[str] = []
    not_applicable_criteria: list[str] = []
    semantic_problems: list[SemanticProblem] = []
    decision_rules_version: str | None = None
    questions: list[ClarificationQuestion] = []
    cause_groups: list[CauseGroup] = []
    semantic_summary: SemanticSummary | None = None
    reviews: list[ReviewRecord] = []
    reuse_context: ReuseContext | None = None
    unconfirmed_decisions: list[str] = Field(
        default=[],
        description="Human Override: decisões gravadas fora de terminal e ainda não confirmadas "
        "(não mudam nada)",
    )
    expired_decisions: list[str] = Field(
        default=[],
        description="Human Override: decisões confirmadas que deixaram de valer porque a chave "
        "do critério ou a versão da pergunta mudou",
    )
    unconfirmed_reclassifications: list[str] = Field(
        default=[],
        description="P2: reclassificações de severidade gravadas fora de terminal e ainda não "
        "confirmadas (não mudam nada)",
    )
    expired_reclassifications: list[str] = Field(
        default=[],
        description="P2: reclassificações que deixaram de valer porque a chave do critério mudou",
    )
    findings: list[Finding] = Field(
        default=[],
        description="0.2.0: lista canônica de achados (alertas e problemas, com severidade e "
        "origem). Sempre recalculada de ``alerts`` e ``semantic_problems``.",
    )

    @model_validator(mode="after")
    def _canonical(self) -> AnalysisReport:
        # Derivada, nunca confiada da entrada: a lista não pode divergir dos dois canais.
        self.findings = canonical_findings(self.alerts, self.semantic_problems)
        return self

    def with_findings(self) -> AnalysisReport:
        """Cópia com a lista canônica refeita (depois de ``model_copy(update=...)``)."""
        return self.model_copy(
            update={"findings": canonical_findings(self.alerts, self.semantic_problems)}
        )


# ---------------------------------------------------------------- Agente 1: PRD


class PrdQuestion(_Strict):
    """Pergunta concreta sobre uma regra do PRD, sempre com o trecho que a motivou."""

    id: str
    rule_id: str
    severity: Severity = Field(
        description="Critical: impede escrever a parte da spec que depende da regra."
    )
    category: Literal["ausente", "ambigua", "contraditoria"]
    question: str
    excerpt: str
    version: str = Field(
        description="Hash curto de regra, versão da regra, pergunta e trecho. Uma decisão só "
        "responde a pergunta se citar este ID, esta regra e esta versão."
    )
    line: int = Field(ge=1)
    status: Literal["aberta", "respondida"]
    decision_id: str | None = None


class PrdDecision(_Strict):
    """Resposta registrada por pessoa responsável (o SDQE só lê, nunca escreve)."""

    id: str
    question_id: str | None
    rule_id: str | None
    question_version: str | None = None
    owner: str
    answer: str
    date: str | None = None
    line: int = Field(ge=1)


class PrdRuleStatus(_Strict):
    rule_id: str
    title: str
    line: int = Field(ge=1)
    sha256: str
    status: Literal["clara", "pendente", "esclarecida", "nao_analisada"] = Field(
        description="pendente: há pergunta Critical aberta; a parte da spec não pode ser escrita"
    )
    open_questions: list[str] = []
    decisions: list[str] = []
    spec_requirements: list[str] = []


class PrdAnalysisReport(Envelope):
    kind: Literal["prd_analysis"] = "prd_analysis"
    prd_path: str
    prd_sha256: str
    decisions_path: str | None
    rules: list[PrdRuleStatus]
    questions: list[PrdQuestion]
    decisions: list[PrdDecision] = []
    ready_rules: list[str] = Field(description="Regras liberadas para escrever a spec.")
    pending_rules: list[str] = Field(description="Regras com dúvida Critical aberta.")
    premature_spec: list[str] = Field(
        default=[],
        description="Requisitos da spec escritos a partir de regra ainda pendente.",
    )
    semantic_review: Literal["executada", "nao_executada", "falhou", "reaproveitada"]
    errors: list[StepError] = []


# ---------------------------------------------------------------- Agente 2


TestKind = Literal["automatico", "manual"]


class ManualScript(_Strict):
    """Roteiro manual proposto pelo gerador a partir do critério da spec validada."""

    preconditions: list[str] = Field(min_length=1)
    steps: list[str] = Field(min_length=1)
    expected: str = Field(min_length=1)


class CriterionPlan(_Strict):
    criterion_id: str
    automatable: bool
    reason: str | None = None
    test_names: list[str] = []
    dependencies: list[str] = []
    manual_script: ManualScript | None = None
    manual_path: str | None = None
    approved_kind: TestKind | None = Field(
        default=None, description="Classificação aprovada por pessoa usada nesta geração."
    )

    @model_validator(mode="after")
    def _check(self) -> CriterionPlan:
        if not self.automatable and not (self.reason and self.reason.strip()):
            raise ValueError("critério não automatizável precisa de motivo")
        if self.automatable and not self.test_names:
            raise ValueError("critério automatizável precisa de ao menos um teste")
        return self


class ClassificationProposal(_Strict):
    criterion_id: str
    requirement_id: str
    criterion_sha256: str
    proposed: TestKind
    reason: str | None
    dependencies: list[str] = []


class ApprovalRecord(_Strict):
    """Decisão de pessoa designada sobre a classificação proposta (etapa 6)."""

    criterion_id: str
    criterion_sha256: str = Field(description="Muda quando o critério muda: aprovação expira.")
    proposed: TestKind
    decided: TestKind
    corrected: bool
    reason: str | None = None
    approved_by: str
    approved_at: datetime

    @model_validator(mode="after")
    def _reason_on_correction(self) -> ApprovalRecord:
        if self.corrected != (self.proposed != self.decided):
            raise ValueError("'corrected' deve indicar se a decisão difere da proposta")
        if self.corrected and not (self.reason and self.reason.strip()):
            raise ValueError("correção da classificação precisa de motivo")
        return self


class ClassificationApprovals(Envelope):
    kind: Literal["classification_approvals"] = "classification_approvals"
    records: list[ApprovalRecord] = []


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
    skipped_criteria: list[str] = Field(
        default=[], description="Critérios bloqueados por Critical; os demais seguiram."
    )
    proposals: list[ClassificationProposal] = []
    spec_sha256: str | None = Field(
        default=None, description="Versão da spec validada usada como única fonte dos testes."
    )
    errors: list[StepError] = []
    awaiting_test_spec: list[str] = Field(
        default=[],
        description="P1 (D-TS-04): critérios sem Test Spec aprovada por pessoa, retidos porque "
        "test_spec.exigir_aprovacao=true; não recebem teste e nunca contam como cobertos",
    )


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


class ManualResult(_Strict):
    """Resultado de um roteiro manual, lido do arquivo preenchido pela pessoa."""

    criterion_id: str
    path: str
    status: Literal["pendente", "passou", "falhou", "invalido", "desatualizado"]
    observed: str | None = None
    evidence: str | None = None
    environment: str | None = Field(
        default=None, description="Ambiente usado (navegador, escala, margens...), quando pedido"
    )
    executed_by: str | None = None
    executed_at: str | None = None
    message: str | None = None


class ManualExecutionReport(Envelope):
    kind: Literal["manual_execution"] = "manual_execution"
    results: list[ManualResult]
    errors: list[StepError] = []


# ---------------------------------------------------------------- Agente 4


class FailureTriage(_Strict):
    """Origem provável de uma falha e o que precisa ser verificado de novo."""

    criterion_id: str
    kind: TestKind
    item: str = Field(description="teste automático ou roteiro manual que falhou")
    origin: Literal["codigo", "spec", "teste"]
    basis: str
    recheck: list[str]


class CriterionCoverage(_Strict):
    criterion_id: str
    text: str
    status: Literal[
        "coberto",
        "coberto_parcial",
        "sem_teste",
        "avaliacao_humana",
        "bloqueado_critical",
        "nao_medido",
        "nao_aplicavel",
    ] = Field(
        description="nao_medido: nenhum teste foi executado nesta execução; nao_aplicavel "
        "(0.2.0): a spec marca o critério como não aplicável, fora do denominador"
    )
    tests: list[TestResult] = []
    open_parts: list[str] = Field(
        default=[],
        description="Termos com fronteira não escrita na spec: o teste cobre só os casos "
        "inequívocos, e o critério não conta como completamente coberto",
    )
    note: str | None = None
    kind: TestKind | None = None
    approval: Literal["aprovada", "pendente", "nao_exigida"] = "nao_exigida"
    manual_result: ManualResult | None = None
    origin: Literal["experimental", "qualificada", "aprovado_humano", "oficial"] | None = Field(
        default=None,
        description="melhor origem entre os testes do critério: experimental (gerado, sem "
        "aprovação), qualificada (passou na qualificação automática do SDQE com o conteúdo "
        "atual; não é aprovação), aprovado_humano (arquivo aprovado por pessoa) ou oficial "
        "(suíte aprovada)",
    )
    extent: Literal["nao_medida", "sem_cobertura", "parcial", "integral"] | None = Field(
        default=None,
        description="0.2.0 (REQ-13): integral só com todas as obrigações aplicáveis verificadas",
    )
    maturity: Literal["experimental", "qualificada", "aprovada_humano", "oficial"] | None = Field(
        default=None, description="0.2.0: maturidade da evidência, separada da extensão"
    )
    exception: bool = Field(
        default=False,
        description="Human Override: critério com obrigação liberada por exceção humana. Continua "
        "elegível e nunca conta como coberto, mesmo com todos os testes passando (D-HO-06)",
    )


class ScenarioCoverage(_Strict):
    """Cenário exigido por uma propriedade (DV-17): proposto, implementado ou validado.

    "implementado" vem da associação pelo nome do teste; "validado" exige prova que o SDQE
    ainda não produz de forma determinística (nunca é atribuído nesta versão).
    """

    name: str
    state: Literal["proposto", "implementado", "validado"]
    tests: list[str] = []


class ObligationCoverage(_Strict):
    id: str
    criterion_id: str
    decision: ObligationDecision
    status: Literal[
        "verificada",
        "falhou",
        "nao_testada",
        "nao_medida",
        "bloqueada",
        "pendente",
        "nao_aplicavel",
        "propriedade_nao_validada",
    ]
    property: Literal["atomica"] | None = Field(
        default=None, description="Propriedade que um teste aprovado não prova sozinho"
    )
    exception: bool = Field(
        default=False,
        description="Human Override: obrigação liberada por exceção; não conta como verificada",
    )
    scenarios: list[ScenarioCoverage] = []


class RequirementCoverage(_Strict):
    requirement_id: str
    title: str
    criteria: list[CriterionCoverage]


class CoverageReport(Envelope):
    schema_version: AnalysisSchemaVersion = "1.0"  # type: ignore[assignment]
    kind: Literal["coverage"] = "coverage"
    spec_sha256: str
    requirements: list[RequirementCoverage]
    automatable_total: int
    automatable_with_test: int
    human_review: int
    blocked: int
    uncovered_criteria: list[str] = Field(
        description="só quando a cobertura foi medida (houve testes executados)"
    )
    measured: bool = Field(
        default=True, description="False quando nenhum teste foi executado: cobertura não medida"
    )
    partial_criteria: list[str] = Field(
        default=[], description="Critérios com teste, mas só nos casos inequívocos"
    )
    tests_without_criterion: list[str] = []
    summary: str
    manual_summary: str | None = Field(
        default=None, description="Cenários manuais, sempre separados da cobertura automática."
    )
    pending_approval: list[str] = []
    failures: list[FailureTriage] = []
    suite: Literal["oficial", "experimental"] = Field(
        default="experimental", description="estado da suíte (aprovar-suite); P-04"
    )
    origin_counts: dict[str, int] = Field(
        default={}, description="critérios completamente cobertos por origem do melhor teste"
    )
    experimental_only: list[str] = Field(
        default=[], description="critérios cobertos só por testes ainda não aprovados por pessoa"
    )
    obligations: list[ObligationCoverage] = Field(
        default=[],
        description="0.2.0: cobertura por obrigação. A verificação é atribuída pelos testes do "
        "critério, que só recebem as obrigações liberadas (os testes não citam OB-ids).",
    )
    obligation_totals: dict[str, int] = {}
    not_applicable: list[str] = []
    exception_criteria: list[str] = Field(
        default=[],
        description="Human Override: critérios com exceção humana (fora do numerador da "
        "cobertura, no denominador)",
    )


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
    prd_rules_changed: list[str] = []
    criteria_to_revalidate: list[str] = Field(
        default=[],
        description="Critérios atingidos por mudança no PRD ou na spec: validação refeita.",
    )


# ---------------------------------------------------------------- Agente 5


class MutationStatus(StrEnum):
    KILLED = "Killed"
    SURVIVED = "Survived"
    INVALID = "Invalid"
    EQUIVALENT = "Equivalent"
    # Fora do denominador do score (decisão humana de 04/12/2026, 14:43 UTC):
    INDETERMINATE = "Indeterminado"  # a spec original não decide o caso; só por pessoa
    NOT_MEASURED = "Não medido"  # sem teste ligado ao critério: nada mediu o mutante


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
    schema_version: SchemaVersion = "1.1"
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
    suite: Literal["oficial", "experimental"] | None = Field(
        default=None, description="estado da suíte usada (0.1.3); None em relatórios 1.0"
    )
    tests_sha256: str | None = Field(default=None, description="hash dos testes usados (0.1.3)")
    source_sha256: str | None = Field(default=None, description="hash do código mutado (0.1.3)")


# ---------------------------------------------------------------- Execução


class RunStatus(StrEnum):
    COMPLETE = "completa"
    INCOMPLETE = "incompleta"


class FileHash(_Strict):
    path: str
    sha256: str


class InputVersions(_Strict):
    """Identificação das entradas usadas (RNF04)."""

    spec_path: str
    spec_sha256: str
    app_sha256: str | None = None
    tests_sha256: str | None = None
    git_commit: str | None = None
    prd_sha256: str | None = None
    label: str | None = None
    # 0.1.3: hashes dos arquivos de configuração e dos registros humanos. None = arquivo
    # ausente ou execução anterior à 0.1.3 (sem como saber o conteúdo usado).
    config_sha256: str | None = None
    approvals_sha256: str | None = Field(default=None, description="approval.file")
    test_approvals_sha256: str | None = Field(default=None, description="testes-aprovados")
    suite_approval_sha256: str | None = None
    manual_results_sha256: str | None = Field(default=None, description="manual_tests_dir")
    failure_reviews_sha256: str | None = Field(default=None, description="revisoes-falhas")
    equivalences_sha256: str | None = Field(default=None, description="mutation.equivalences")
    spec_equivalences_sha256: str | None = None
    traceability_sha256: str | None = None
    spec_mutants_sha256: str | None = Field(
        default=None, description="spec_mutation.implementations"
    )
    prd_decisions_sha256: str | None = None
    test_files: list[FileHash] | None = Field(
        default=None,
        description="RF-009: sha256 de cada arquivo de teste, na ordem do tests_sha256 (que se "
        "recalcula a partir desta lista). None = execução anterior ao hardening do M1",
    )


class ModelUsageRecord(_Strict):
    """Uso por modelo informado pelo Claude CLI (``modelUsage``)."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    cost_usd: float | None = Field(
        default=None, description="estimativa do CLI; com OAuth não é cobrança"
    )
    cost_basis: str | None = None


class LLMCall(_Strict):
    """Uma tentativa de chamada ao agente de IA (uma sessão isolada do CLI)."""

    step: str | None = None
    task: str
    attempt: int
    ok: bool
    error_code: str | None = None
    duration_s: float
    cost_usd: float | None = None
    model_requested: str | None = None
    model_init: str | None = None
    models: dict[str, ModelUsageRecord] = {}
    isolation: str | None = Field(
        default=None, description="isolada, violada, inconclusiva ou bloqueada_politica"
    )
    isolation_findings: list[dict[str, str]] = []
    cli_version: str | None = None
    request: int = 0
    preventive: bool = False
    session_opened: bool = False
    probe_sent: bool = False
    prompt_sent: bool = False


class LLMUsageSummary(_Strict):
    """Modelo efetivo, tokens e custo estimado da execução (P-05, P-09).

    Contagens separadas (0.1.2): uma solicitação pode virar um bloqueio preventivo (nenhuma
    sessão aberta) ou tentativas reais; cada tentativa pode abrir uma sessão, enviar a sonda
    sintética e, se o isolamento for confirmado, enviar o texto do projeto (chamada).
    """

    requests: int = Field(description="operações de IA pedidas pelas etapas")
    preventive_blocks: int = Field(description="solicitações barradas antes de abrir sessão")
    attempts: int = Field(description="tentativas reais (inclui novas tentativas)")
    sessions_opened: int = Field(description="sessões do CLI efetivamente abertas")
    probes: int = Field(description="sondas sintéticas enviadas")
    calls_made: int = Field(description="chamadas com texto do projeto enviadas ao modelo")
    failures: int = Field(description="tentativas reais que terminaram em erro")
    duration_s: float
    model_requested: str = Field(
        description="valor de llm.model, ou 'padrao_da_conta' quando ausente"
    )
    models_effective: list[str] = Field(description="modelos que responderam, lidos da resposta")
    tokens: dict[str, ModelUsageRecord] = {}
    cost_usd: float | None = Field(
        default=None, description="soma do custo estimado; None quando o CLI não informou"
    )
    cost_note: str = (
        "custo estimado pelo Claude CLI a preço de tabela (costBasis); "
        "com assinatura OAuth não corresponde a cobrança"
    )
    by_step: dict[str, dict[str, float | int | None]] = {}
    calls_detail: list[LLMCall] = []


class AIIsolation(_Strict):
    """Isolamento do agente de IA; não é garantia absoluta (docs/validacao-isolamento-cli.md)."""

    verdict: Literal["isolada", "violada", "inconclusiva", "bloqueada", "nao_usada"]
    cli_version: str | None = None
    validated_versions: list[str] = []
    profile: list[str] = Field(default=[], description="flags fixas do perfil, sem o schema")
    env_names: list[str] = Field(default=[], description="nomes (não valores) repassados ao CLI")
    findings: list[dict[str, str]] = []
    note: str = (
        "sonda sintética na mesma sessão de cada chamada; detecção de MCP, conectores, hooks, "
        "skills, memória e advisor. Reduz riscos; não é garantia absoluta"
    )


class TestRunIsolation(_Strict):
    """Proteção da execução dos testes gerados (não é sandbox)."""

    mechanism: str = "restricted_env"
    note: str = (
        "os testes rodam como processo comum do usuário, com ambiente de variáveis reduzido; "
        "têm acesso ao sistema de arquivos e à rede. restricted_env não é sandbox"
    )


class GateReason(_Strict):
    """Um motivo do Quality Gate: o que fez a execução não ser aprovada."""

    code: str
    artifact: str | None = Field(description="artefato da execução de onde vem o motivo")
    items: list[str] = Field(description="critérios, requisitos, regras, testes ou etapas")


GateStatus = Literal["aprovado", "aprovado_com_excecoes", "reprovado", "incompleto"]


class QualityGate(_Strict):
    """Gate calculado pelo núcleo, pela mesma função que define o código de saída (N-01).

    ``aprovado`` é aprovação integral. ``aprovado_com_excecoes`` (código 0, só no perfil padrão)
    é aprovação com exceções humanas autorizadas: nunca equivale a ``aprovado`` (D-HO-07).
    """

    code: Literal[0, 1, 2]
    status: GateStatus
    profile: Literal["padrao", "oficial"]
    reasons: list[GateReason]


class RiskRequirement(_Strict):
    """P2 (D-P2-08/09): evidências exigidas pelo nível de risco declarado e o que o ciclo tem."""

    requirement_id: str
    level: str | None = Field(description="None = requisito sem nível declarado")
    required: list[str]
    met: list[str]
    missing: list[str]
    manual_validation: Literal["necessaria", "dispensavel"] = Field(
        description="dispensavel só com autonomia declarada no nível e nenhuma evidência "
        "faltante; o SDQE não pula etapa por conta própria"
    )


class RiskGate(_Strict):
    """P2: avaliação por risco (``sdqe ciclo --gate-risco``). Só acrescenta motivos ao gate."""

    levels: list[str]
    requirements: list[RiskRequirement]
    note: str = (
        "níveis e políticas declarados por pessoa no sdqe.json; o risco nunca remove motivo do "
        "Quality Gate; mutation_score_min usa o score da execução inteira"
    )


class RunManifest(Envelope):
    schema_version: SchemaVersion = "1.1"
    kind: Literal["run"] = "run"
    run_id: str
    sdqe_version: str
    sdqe_build: str | None = None
    command: str
    status: RunStatus
    inputs: InputVersions
    steps: dict[str, Literal["ok", "falhou", "parcial", "bloqueado", "pulado", "nao_aplicavel"]] = (
        Field(
            description="ok: concluída; falhou: tentou e não conseguiu; parcial: concluída com "
            "parte falha; bloqueado: impedida antes de executar (isolamento, versão do CLI, etapa "
            "anterior); pulado: desligada pelo comando ou configuração; nao_aplicavel: não se "
            "aplica nesta execução (ex.: impacto no primeiro ciclo)"
        )
    )
    artifacts: dict[str, str]
    errors: list[StepError] = []
    llm: LLMUsageSummary | None = None
    ai_isolation: AIIsolation | None = None
    test_isolation: TestRunIsolation = TestRunIsolation()
    finished_at: datetime | None = None
    quality_gate: QualityGate | None = Field(
        default=None, description="0.1.3; ausente em manifests anteriores"
    )
    data_origin: DataOrigin = Field(
        default="nao_declarada", description="declarada em sdqe.json (data_origin)"
    )
    artifact_sha256: dict[str, str] = Field(
        default_factory=dict,
        description="RF-009: sha256 dos bytes de cada artefato em artifacts, gravado no fim da "
        "execução; vazio em manifests anteriores ao hardening do M1",
    )
    risk_gate: RiskGate | None = Field(
        default=None, description="P2: só com --gate-risco e bloco risk no sdqe.json"
    )


ImpactReport.model_rebuild()
