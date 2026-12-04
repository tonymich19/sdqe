"""REQ-06: decomposição do critério em obrigações conferidas no texto (AC-040..044)."""

from __future__ import annotations

from semantica_helpers import spec

from sdqe.semantica import Decomposition, ObligationProposal, decide, obligation_id

RESERVA = (
    "Ao cancelar a reserva, o status deve ser CANCELADA e o recibo deve ser enviado ao cliente."
)


def _ob(excerpt: str, **kw: object) -> ObligationProposal:
    return ObligationProposal(excerpt=excerpt, testability="total", **kw)  # type: ignore[arg-type]


def test_id_estavel() -> None:
    a = obligation_id("CA-001", "o status deve ser  CANCELADA")
    b = obligation_id("CA-001", "o status deve ser CANCELADA")
    assert a == b
    assert a.startswith("OB-CA-001-")
    assert len(a.rsplit("-", 1)[1]) == 8
    assert obligation_id("CA-001", "o recibo deve ser enviado") != a
    assert obligation_id("CA-002", "o status deve ser CANCELADA") != a


def test_decomposicao_valida_gera_obrigacoes_com_condicao_comum() -> None:
    doc = spec(RESERVA)
    d = decide(
        doc,
        {
            "CA-001": Decomposition(
                obligations=(
                    _ob("o status deve ser CANCELADA"),
                    _ob("o recibo deve ser enviado ao cliente"),
                )
            )
        },
        [],
    )
    obs = d.obligations_of("CA-001")
    assert len(obs) == 2
    assert all(o.condition_excerpt == "Ao cancelar a reserva" for o in obs)
    assert all(o.decision == "liberado" and not o.implicit for o in obs)
    assert d.criterion("CA-001").decision == "liberado"
    assert d.problems == []


def test_trecho_nao_conferido() -> None:
    doc = spec(RESERVA)
    d = decide(
        doc,
        {
            "CA-001": Decomposition(
                obligations=(
                    _ob("o status deve ser CANCELADA"),
                    _ob("o recibo deve ser enviado por e-mail em PDF"),  # não está no critério
                )
            )
        },
        [],
    )
    assert "trecho_nao_conferido" in [p.code for p in d.problems]
    assert len(d.obligations_of("CA-001")) == 1  # a inventada foi descartada
    assert d.criterion("CA-001").decision == "pendente_revisao"


def test_condicao_conjunta_nao_e_partida() -> None:
    doc = spec(
        "Quando o cliente é cadastrado e o pedido vale pelo menos 100, o frete deve ser grátis."
    )
    d = decide(
        doc,
        {
            "CA-001": Decomposition(
                obligations=(
                    _ob("Quando o cliente é cadastrado"),
                    _ob("o frete deve ser grátis"),
                )
            )
        },
        [],
    )
    assert "condicao_partida" in [p.code for p in d.problems]
    assert d.criterion("CA-001").decision == "pendente_revisao"
    ok = decide(doc, {"CA-001": Decomposition(obligations=(_ob("o frete deve ser grátis"),))}, [])
    (ob,) = ok.obligations_of("CA-001")
    assert ob.condition_excerpt == ("Quando o cliente é cadastrado e o pedido vale pelo menos 100")
    assert ok.criterion("CA-001").decision == "liberado"


def test_excecao_separada_do_resultado_e_recusada() -> None:
    doc = spec("O pedido deve ser aceito, exceto quando o estoque estiver zerado.")
    d = decide(
        doc,
        {
            "CA-001": Decomposition(
                obligations=(
                    _ob("O pedido deve ser aceito"),
                    _ob("exceto quando o estoque estiver zerado"),
                )
            )
        },
        [],
    )
    codes = {p.code for p in d.problems}
    assert "obrigacao_sem_resultado" in codes
    assert d.criterion("CA-001").decision == "pendente_revisao"


def test_parte_material_sem_obrigacao() -> None:
    doc = spec(RESERVA)
    d = decide(
        doc, {"CA-001": Decomposition(obligations=(_ob("o status deve ser CANCELADA"),))}, []
    )
    assert "parte_material_sem_obrigacao" in [p.code for p in d.problems]
    assert d.criterion("CA-001").decision == "pendente_revisao"
    declared = decide(
        doc,
        {
            "CA-001": Decomposition(
                obligations=(_ob("o status deve ser CANCELADA"),),
                unresolved=("o recibo deve ser enviado ao cliente",),
            )
        },
        [],
    )
    crit = declared.criterion("CA-001")
    assert crit.unresolved == ["o recibo deve ser enviado ao cliente"]
    assert crit.decision == "pendente_revisao"


def test_marcadores_logicos_preservados() -> None:
    doc = spec("O sistema não deve aceitar reservas com mais de 5 itens.")
    perdeu = decide(
        doc,
        {"CA-001": Decomposition(obligations=(_ob("aceitar reservas com mais de 5 itens"),))},
        [],
    )
    assert "marcador_logico_perdido" in [p.code for p in perdeu.problems]
    assert perdeu.criterion("CA-001").decision == "pendente_revisao"
    inteiro = decide(
        doc,
        {
            "CA-001": Decomposition(
                obligations=(_ob("não deve aceitar reservas com mais de 5 itens"),)
            )
        },
        [],
    )
    assert inteiro.problems == []
    assert inteiro.criterion("CA-001").decision == "liberado"


def test_sem_decomposicao_o_criterio_inteiro_e_a_obrigacao() -> None:
    """REQ-06.6: sem decomposição, a decisão é a da 0.1.3."""
    doc = spec(RESERVA, "O total deve ser 10.")
    d = decide(doc, {}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.implicit
    assert ob.excerpt == RESERVA
    assert d.criterion("CA-001").decision == "liberado"
    assert d.criterion("CA-002").decision == "liberado"


def test_inseparavel_vira_uma_obrigacao() -> None:
    doc = spec(RESERVA)
    d = decide(doc, {"CA-001": Decomposition(inseparable=True)}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.excerpt == RESERVA
    assert not ob.implicit
    assert d.problems == []
