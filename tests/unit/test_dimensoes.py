"""REQ-07 / HUM-010: dimensões independentes e bloqueio por obrigação (AC-050..055)."""

from __future__ import annotations

from semantica_helpers import critical, spec, warning

from sdqe.contracts import CriterionDecision, Obligation, Severity
from sdqe.semantica import Decomposition, ObligationProposal, decide

RESERVA = (
    "Ao cancelar a reserva, o status deve ser CANCELADA e o recibo deve ser enviado no "
    "formato adequado."
)
DECOMP = Decomposition(
    obligations=(
        ObligationProposal(excerpt="o status deve ser CANCELADA", testability="total"),
        ObligationProposal(
            excerpt="o recibo deve ser enviado no formato adequado",
            testability="indeterminada",
            missing_info=["o que é 'formato adequado'"],
        ),
    )
)


def test_critical_nao_implica_bloqueio_total() -> None:
    for model in (Obligation, CriterionDecision):
        fields = set(model.model_fields)
        assert {"severity", "testability", "decision", "feasibility"} <= fields
    d = decide(spec(RESERVA), {"CA-001": DECOMP}, [critical("CA-001", term="formato adequado")])
    crit = d.criterion("CA-001")
    assert crit.severity is Severity.CRITICAL
    assert crit.decision == "liberado_parcialmente"


def test_exemplo_reserva_cancelada() -> None:
    d = decide(spec(RESERVA), {"CA-001": DECOMP}, [critical("CA-001", term="formato adequado")])
    status, recibo = d.obligations_of("CA-001")
    assert (status.decision, status.testability, status.severity) == ("liberado", "total", None)
    assert recibo.decision == "bloqueado"
    assert recibo.severity is Severity.CRITICAL
    assert "critical_atinge_obrigacao" in recibo.reasons
    assert d.criterion("CA-001").decision == "liberado_parcialmente"
    assert d.criterion("CA-001").testability == "parcial"
    assert d.partially_released == ["CA-001"]
    assert d.released_obligations("CA-001") == [status.id]


def test_contraexemplo_cancelamento_indefinido() -> None:
    texto = "Ao cancelar a reserva, o status deve ser CANCELADA e o estoque deve ser devolvido."
    decomp = Decomposition(
        obligations=(
            ObligationProposal(excerpt="o status deve ser CANCELADA", testability="total"),
            ObligationProposal(excerpt="o estoque deve ser devolvido", testability="total"),
        )
    )
    # "cancelar" está na condição comum: atinge todas as obrigações (REQ-07.2).
    d = decide(spec(texto), {"CA-001": decomp}, [critical("CA-001", term="cancelar")])
    assert {o.decision for o in d.obligations_of("CA-001")} == {"bloqueado"}
    assert d.criterion("CA-001").decision == "bloqueado"
    assert d.blocked == ["CA-001"]


def test_critical_sem_termo_ou_com_termo_fora_das_obrigacoes_bloqueia_tudo() -> None:
    for alert in (critical("CA-001"), critical("CA-001", term="inexistente no texto")):
        d = decide(spec(RESERVA), {"CA-001": DECOMP}, [alert])
        assert d.criterion("CA-001").decision == "bloqueado"


def test_precondicao_inviavel_nao_e_ambiguidade() -> None:
    texto = "Com o servidor de pagamentos fora do ar, o pedido deve ficar PENDENTE."
    decomp = Decomposition(
        obligations=(
            ObligationProposal(
                excerpt="o pedido deve ficar PENDENTE",
                testability="total",
                feasibility="dependente_de_infraestrutura",
            ),
        )
    )
    d = decide(spec(texto), {"CA-001": decomp}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.feasibility == "dependente_de_infraestrutura"
    assert (ob.testability, ob.decision, ob.severity) == ("total", "liberado", None)
    assert d.criterion("CA-001").feasibility == "dependente_de_infraestrutura"


def test_detalhe_de_implementacao_nao_e_critical() -> None:
    """Warning de detalhe em aberto não bloqueia nem rebaixa a testabilidade."""
    texto = "Ao reservar 6 unidades com 5 em estoque, a reserva deve ser recusada."
    d = decide(spec(texto), {}, [warning("CA-001", code="DETALHE_EM_ABERTO")])
    (ob,) = d.obligations_of("CA-001")
    assert ob.severity is Severity.WARNING
    assert ob.decision == "liberado"
    assert d.criterion("CA-001").decision == "liberado"


def test_subjetivo_continua_critical() -> None:
    texto = "Ao concluir a compra, a mensagem deve ser amigável."
    d = decide(spec(texto), {}, [critical("CA-001", term="amigável")])
    (ob,) = d.obligations_of("CA-001")
    assert ob.severity is Severity.CRITICAL
    assert ob.decision == "bloqueado"
    assert d.criterion("CA-001").decision == "bloqueado"


def test_testabilidade_parcial_libera_parcialmente() -> None:
    texto = "Pedidos grandes devem ter frete grátis."
    decomp = Decomposition(
        obligations=(
            ObligationProposal(
                excerpt="Pedidos grandes devem ter frete grátis",
                testability="parcial",
                missing_info=["limite exato de 'grandes'"],
            ),
        )
    )
    d = decide(spec(texto), {"CA-001": decomp}, [warning("CA-001", term="grandes")])
    (ob,) = d.obligations_of("CA-001")
    assert (ob.decision, ob.testability) == ("liberado", "parcial")
    assert d.criterion("CA-001").decision == "liberado_parcialmente"
