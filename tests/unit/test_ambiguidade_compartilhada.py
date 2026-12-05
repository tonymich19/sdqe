"""G2-006: ambiguidade compartilhada × local (AC-239..242). Dados fictícios.

A decomposição em obrigações nunca elimina a dependência de uma condição ou ação comum:
termo indefinido na condição bloqueia todas as obrigações do critério; termo indefinido em um
resultado bloqueia só aquele resultado.
"""

from __future__ import annotations

from semantica_helpers import critical, spec

from sdqe.semantica import Decomposition, ObligationProposal, decide


def _decomp(*excerpts: str) -> Decomposition:
    return Decomposition(
        obligations=tuple(ObligationProposal(excerpt=e, testability="total") for e in excerpts)
    )


def _states(d, cid: str = "CA-001") -> dict[str, str]:  # type: ignore[no-untyped-def]
    return {o.excerpt: o.decision for o in d.obligations_of(cid)}


def test_precondicao_compartilhada_ambigua_bloqueia_todas() -> None:
    text = (
        "Quando o cliente for elegível, o desconto deve ser aplicado e o cupom deve ser "
        "marcado como usado."
    )
    d = decide(
        spec(text),
        {"CA-001": _decomp("o desconto deve ser aplicado", "o cupom deve ser marcado como usado")},
        [critical("CA-001", term="elegível")],
    )
    assert set(_states(d).values()) == {"bloqueado"}
    assert d.criterion("CA-001").decision == "bloqueado"


def test_acao_compartilhada_ambigua_bloqueia_todas() -> None:
    text = (
        "Ao cancelar uma reserva de forma válida, o status deve mudar para Cancelada e o "
        "recibo deve ser atualizado."
    )
    d = decide(
        spec(text),
        {"CA-001": _decomp("o status deve mudar para Cancelada", "o recibo deve ser atualizado")},
        [critical("CA-001", term="de forma válida")],
    )
    assert set(_states(d).values()) == {"bloqueado"}


def test_ambiguidade_em_um_resultado_bloqueia_so_ele() -> None:
    text = (
        "Ao cancelar a reserva, o status deve mudar para Cancelada e o recibo deve ser "
        "atualizado adequadamente."
    )
    d = decide(
        spec(text),
        {
            "CA-001": _decomp(
                "o status deve mudar para Cancelada",
                "o recibo deve ser atualizado adequadamente",
            )
        },
        [critical("CA-001", term="adequadamente")],
    )
    states = _states(d)
    assert states["o status deve mudar para Cancelada"] == "liberado"
    assert states["o recibo deve ser atualizado adequadamente"] == "bloqueado"
    assert d.criterion("CA-001").decision == "liberado_parcialmente"


def test_ambiguidade_em_obrigacao_independente_nao_contamina_a_outra() -> None:
    text = "O status deve mudar para Cancelada; a tela de confirmação deve ser agradável."
    d = decide(
        spec(text),
        {
            "CA-001": _decomp(
                "O status deve mudar para Cancelada", "a tela de confirmação deve ser agradável"
            )
        },
        [critical("CA-001", term="agradável")],
    )
    states = _states(d)
    assert states["O status deve mudar para Cancelada"] == "liberado"
    assert states["a tela de confirmação deve ser agradável"] == "bloqueado"


def test_decomposicao_que_omite_a_condicao_nao_escapa_do_bloqueio() -> None:
    # A IA propõe só os resultados; a condição ambígua continua valendo para os dois.
    text = (
        "Quando o pedido for prioritário, o frete deve ser grátis e a entrega deve ser "
        "agendada para o dia seguinte."
    )
    d = decide(
        spec(text),
        {
            "CA-001": _decomp(
                "o frete deve ser grátis", "a entrega deve ser agendada para o dia seguinte"
            )
        },
        [critical("CA-001", term="prioritário")],
    )
    assert set(_states(d).values()) == {"bloqueado"}
    assert all(o.condition_excerpt for o in d.obligations_of("CA-001"))
