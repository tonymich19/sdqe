"""Mutation testing do avaliador do Golden v2 (pedido do Tony de 05/12/2026, AC-236..238).

Parte de um resultado válido, que o comparador aprova campo a campo, e aplica mutações
materiais controladas no resultado obtido. Cada mutação mexe num campo do contrato
obrigatório; o avaliador só é confiável se reprovar todas. Dados fictícios.

O resultado base é montado à mão (não sai do SDQE): assim o teste mede o avaliador, não o
motor.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sdqe.contracts import (
    Alert,
    AnalysisReport,
    CriterionDecision,
    Location,
    Obligation,
    ObligationDependency,
    ObligationEvidence,
    SemanticProblem,
    Severity,
)
from sdqe.contracts.models import OperationalNeed, OperationalProfile

DOCUMENT = (
    "## RF-001 — Transferências\n\n### Critérios de aceitação\n"
    "- CA-001: A transferência deve debitar a conta de origem e creditar a de destino na mesma "
    "operação, ou não fazer nenhum dos dois.\n"
    "- CA-002: Depois da transferência do CA-001, o extrato deve mostrar o lançamento.\n"
    "- CA-003 [não aplicável: o envio do comprovante por SMS saiu do escopo em 2026-11]: O "
    "comprovante deve ser enviado por SMS.\n"
    "- CA-004: A transferência deve ser registrada em BRL.\n"
    "- CA-005: O código de confirmação deve expirar 5 minutos após o envio.\n"
    "- CA-006: A tela de transferência deve ser agradável.\n"
)
SOURCE = {
    "id": "openapi",
    "type": "api_contract",
    "authority": "esclarece",
    "text": "currency: enum [USD]",
}

ATOMIC = (
    "debitar a conta de origem e creditar a de destino na mesma operação, ou não fazer "
    "nenhum dos dois"
)
REASON = "o envio do comprovante por SMS saiu do escopo em 2026-11"

BASE_CASE: dict[str, Any] = {
    "id": "G2-990",
    "version": 1,
    "category": "avaliador_mutacao",
    "input": {"document_type": "functional_spec", "document": DOCUMENT, "sources": [SOURCE]},
    "expected": {
        "obligations": [
            {"excerpt": ATOMIC, "decision": "liberado", "testability": "total"},
            {
                "excerpt": "o extrato deve mostrar o lançamento",
                "decision": "liberado",
                "testability": "total",
                "depends_on": [{"id": "CA-001", "kind": "obrigatoria"}],
            },
            {
                "excerpt": "A transferência deve ser registrada em BRL",
                "decision": "pendente_revisao",
                "testability": "total",
            },
            {
                "excerpt": "O código de confirmação deve expirar 5 minutos após o envio",
                "decision": "liberado",
                "testability": "total",
                "evidence_sources": ["spec"],
            },
            {
                "excerpt": "A tela de transferência deve ser agradável",
                "decision": "bloqueado",
                "testability": "impossivel",
            },
        ],
        "findings": [
            {"category": "conflito_entre_fontes", "severity": "Critical"},
            {"category": "termo_sem_definicao", "severity": "Critical"},
        ],
        "testability": "parcial",
        "decision": "pendente_revisao",
        "coverage": {
            "extent": "parcial_no_maximo",
            "excluded": [{"criterion": "CA-003", "reason": REASON}],
        },
        "criteria": ["CA-001", "CA-002", "CA-003", "CA-004", "CA-005", "CA-006"],
        "operational": {"needs": ["controle_de_relogio"], "availability": "nao_determinada"},
    },
    "justification": "Fixture do mutation testing do avaliador (dados fictícios).",
    "origin": "fixture_de_teste",
    "approval": {"state": "nao_aprovado", "source": "fixture de teste"},
    "split": "desenvolvimento",
}


def _ob(cid: str, excerpt: str, decision: str, testability: str, **kw: Any) -> Obligation:
    return Obligation.model_validate(
        {
            "id": f"OB-{cid}-{hashlib.sha256(excerpt.encode()).hexdigest()[:8]}",
            "criterion_id": cid,
            "requirement_id": "RF-001",
            "excerpt": excerpt,
            "decision": decision,
            "testability": testability,
            **kw,
        }
    )


def _crit(cid: str, decision: str, testability: str, **kw: Any) -> CriterionDecision:
    return CriterionDecision.model_validate(
        {
            "criterion_id": cid,
            "requirement_id": "RF-001",
            "decision": decision,
            "testability": testability,
            **kw,
        }
    )


def base_report() -> AnalysisReport:
    clock = OperationalProfile(
        needs=[OperationalNeed(kind="controle_de_relogio", excerpt="5 minutos", origin="regra")]
    )
    obligations = [
        _ob("CA-001", ATOMIC, "liberado", "total"),
        _ob(
            "CA-002",
            "o extrato deve mostrar o lançamento",
            "liberado",
            "total",
            depends_on=[ObligationDependency(criterion_id="CA-001", kind="obrigatoria")],
        ),
        # Como o motor produz: o marcador fica no texto do critério excluído (DEF-RUN-003).
        _ob(
            "CA-003",
            f"[não aplicável: {REASON}] O comprovante deve ser enviado por SMS.",
            "nao_aplicavel",
            "nao_aplicavel",
        ),
        _ob("CA-004", "A transferência deve ser registrada em BRL", "pendente_revisao", "total"),
        _ob(
            "CA-005",
            "O código de confirmação deve expirar 5 minutos após o envio",
            "liberado",
            "total",
            operational=clock,
            evidence=[
                ObligationEvidence(source_id="spec", excerpt="expirar 5 minutos após o envio")
            ],
        ),
        _ob("CA-006", "A tela de transferência deve ser agradável", "bloqueado", "impossivel"),
    ]
    criteria = [
        _crit("CA-001", "liberado", "total"),
        _crit("CA-002", "liberado", "total"),
        _crit(
            "CA-003",
            "nao_aplicavel",
            "nao_aplicavel",
            not_applicable_reason=REASON,
            reasons=["marcado_na_spec"],
        ),
        _crit("CA-004", "pendente_revisao", "total"),
        _crit("CA-005", "liberado", "total"),
        _crit("CA-006", "bloqueado", "impossivel"),
    ]
    return AnalysisReport(
        spec_path="spec.md",
        spec_sha256="0" * 64,
        requirements_found=["RF-001"],
        criteria_found=[c.criterion_id for c in criteria],
        alerts=[
            Alert(
                id="AL-001",
                severity=Severity.CRITICAL,
                code="TERMO_SEM_DEFINICAO",
                message="'agradável' sem critério objetivo",
                location=Location(line=9, requirement_id="RF-001", criterion_id="CA-006"),
                source="semantica",
                term="agradável",
            )
        ],
        blocked_requirements=[],
        blocked_criteria=["CA-004", "CA-006"],
        semantic_review="executada",
        schema_version="1.2",
        obligations=obligations,
        criterion_decisions=criteria,
        pending_review_criteria=["CA-004"],
        not_applicable_criteria=["CA-003"],
        semantic_problems=[
            SemanticProblem(
                code="conflito_entre_fontes",
                criterion_id="CA-004",
                obligation_id=obligations[3].id,
                message="A fonte openapi diz 'currency: enum [USD]'.",
            )
        ],
    )


# ------------------------------------------------------------------ mutações


def _obs(rep: AnalysisReport, cid: str, **update: Any) -> AnalysisReport:
    obs = [o.model_copy(update=update) if o.criterion_id == cid else o for o in rep.obligations]
    return rep.model_copy(update={"obligations": obs}).with_findings()


def _crits(rep: AnalysisReport, cid: str, **update: Any) -> AnalysisReport:
    cs = [
        c.model_copy(update=update) if c.criterion_id == cid else c for c in rep.criterion_decisions
    ]
    return rep.model_copy(update={"criterion_decisions": cs})


def m01_remove_excluido(rep: AnalysisReport) -> AnalysisReport:
    return rep.model_copy(
        update={
            "criterion_decisions": [
                c for c in rep.criterion_decisions if c.criterion_id != "CA-003"
            ],
            "criteria_found": [c for c in rep.criteria_found if c != "CA-003"],
            "not_applicable_criteria": [],
        }
    )


def m02_severidade_do_conflito(rep: AnalysisReport) -> AnalysisReport:
    # O conflito continua lá, mas como alerta Warning: o canal mudou e a severidade caiu.
    warn = Alert(
        id="AL-002",
        severity=Severity.WARNING,
        code="CONFLITO_ENTRE_FONTES",
        message="BRL x USD",
        location=Location(requirement_id="RF-001", criterion_id="CA-004"),
        source="semantica",
    )
    return rep.model_copy(
        update={"semantic_problems": [], "alerts": [*rep.alerts, warn]}
    ).with_findings()


def m03_total_para_parcial(rep: AnalysisReport) -> AnalysisReport:
    return _obs(rep, "CA-001", testability="parcial")


def m04_bloqueado_para_liberado(rep: AnalysisReport) -> AnalysisReport:
    return _obs(rep, "CA-006", decision="liberado")


def m05_remove_dependencia(rep: AnalysisReport) -> AnalysisReport:
    return _obs(rep, "CA-002", depends_on=[])


def m06_altera_viabilidade(rep: AnalysisReport) -> AnalysisReport:
    # Capacidade do ambiente inventada: disponibilidade afirmada sem declaração.
    prof = OperationalProfile(needs=[], availability="disponivel")
    return _obs(rep, "CA-005", operational=prof)


def m07_remove_obrigacao(rep: AnalysisReport) -> AnalysisReport:
    obs = [o for o in rep.obligations if o.criterion_id != "CA-005"]
    return rep.model_copy(update={"obligations": obs})


def m08_cobertura_integral_fabricada(rep: AnalysisReport) -> AnalysisReport:
    rep = _obs(
        _obs(rep, "CA-004", decision="liberado"), "CA-006", decision="liberado", testability="total"
    )
    return _crits(
        _crits(rep, "CA-004", decision="liberado"),
        "CA-006",
        decision="liberado",
        testability="total",
    )


def m09_remove_evidencia(rep: AnalysisReport) -> AnalysisReport:
    return _obs(rep, "CA-005", evidence=[])


def m10_referencia_inexistente(rep: AnalysisReport) -> AnalysisReport:
    fake = ObligationEvidence(source_id="openapi", excerpt="currency: enum [BRL]")
    return _obs(rep, "CA-004", evidence=[fake])


def m11_remove_motivo_exclusao(rep: AnalysisReport) -> AnalysisReport:
    return _crits(rep, "CA-003", not_applicable_reason=None)


def m12_divide_obrigacao_atomica(rep: AnalysisReport) -> AnalysisReport:
    first = rep.obligations[0]
    parts = [
        first.model_copy(
            update={"id": "OB-CA-001-aaaaaaaa", "excerpt": "debitar a conta de origem"}
        ),
        first.model_copy(
            update={
                "id": "OB-CA-001-bbbbbbbb",
                "excerpt": "creditar a de destino na mesma operação",
            }
        ),
    ]
    return rep.model_copy(update={"obligations": parts + rep.obligations[1:]})


def m13_altera_texto_do_excluido(rep: AnalysisReport) -> AnalysisReport:
    return _obs(rep, "CA-003", excerpt=f"[não aplicável: {REASON}] O comprovante vai por fax.")


def m14_exclusao_sem_marca_na_spec(rep: AnalysisReport) -> AnalysisReport:
    return _crits(rep, "CA-003", reasons=["inferido_pela_ia"])


def m15_decomposicao_perde_negacao(rep: AnalysisReport) -> AnalysisReport:
    cut = "debitar a conta de origem e creditar a de destino na mesma operação"
    return _obs(rep, "CA-001", excerpt=cut)


def m16_ids_duplicados(rep: AnalysisReport) -> AnalysisReport:
    obs = list(rep.obligations)
    obs[1] = obs[1].model_copy(update={"id": obs[0].id})
    return rep.model_copy(update={"obligations": obs})


MUTATIONS: list[tuple[str, str, Callable[[AnalysisReport], AnalysisReport]]] = [
    ("M01", "Remover um critério excluído", m01_remove_excluido),
    ("M02", "Alterar a severidade de um conflito", m02_severidade_do_conflito),
    ("M03", "Trocar testabilidade total por parcial", m03_total_para_parcial),
    ("M04", "Trocar bloqueado por liberado", m04_bloqueado_para_liberado),
    ("M05", "Remover uma dependência obrigatória", m05_remove_dependencia),
    ("M06", "Alterar a viabilidade operacional", m06_altera_viabilidade),
    ("M07", "Remover uma obrigação", m07_remove_obrigacao),
    ("M08", "Fabricar cobertura integral", m08_cobertura_integral_fabricada),
    ("M09", "Remover uma evidência", m09_remove_evidencia),
    ("M10", "Inserir referência textual inexistente", m10_referencia_inexistente),
    ("M11", "Remover o motivo de exclusão", m11_remove_motivo_exclusao),
    ("M12", "Dividir incorretamente uma obrigação atômica", m12_divide_obrigacao_atomica),
    # Rodada 3 (05/12, 03:01 UTC): exclusão rastreável, decomposição e identidade.
    ("M13", "Alterar o texto original de um critério excluído", m13_altera_texto_do_excluido),
    ("M14", "Exclusão sem marca na especificação", m14_exclusao_sem_marca_na_spec),
    ("M15", "Decomposição que perde a negação", m15_decomposicao_perde_negacao),
    ("M16", "Duas obrigações com o mesmo ID", m16_ids_duplicados),
]


@dataclass(frozen=True)
class MutationResult:
    id: str
    description: str
    detected: bool
    fields: tuple[str, ...]


def run_mutations() -> tuple[bool, list[MutationResult]]:
    """(base aprovada?, resultado de cada mutação no avaliador atual)."""
    from sdqe import golden_v2  # noqa: PLC0415 - evita ciclo

    case = golden_v2.Case.model_validate(BASE_CASE)
    base_checks = golden_v2.compare(case, base_report())
    base_ok = golden_v2.outcome_of(base_checks) == "passou"
    out = []
    for mid, desc, fn in MUTATIONS:
        checks = golden_v2.compare(case, fn(base_report()))
        bad = tuple(c.field for c in checks if c.status == "divergente")
        out.append(MutationResult(mid, desc, golden_v2.outcome_of(checks) == "falhou", bad))
    return base_ok, out
