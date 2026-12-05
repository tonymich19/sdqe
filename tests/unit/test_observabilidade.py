"""G2-033: observabilidade funcional, igual para interface e API (AC-246..247).

Resultado funcional escrito (botão desabilitado, recusa com estado inalterado) é testável sem
mensagem de erro, código HTTP, seletor, log ou evento interno. Mesmo princípio dos casos de
rejeição G2-001, G2-011, G2-012 e G2-034. Dados fictícios.
"""

from __future__ import annotations

import pytest
from semantica_helpers import spec

from sdqe.semantica import Decomposition, ObligationProposal, decide

DETALHES = [
    "Texto exato da mensagem de erro",
    "Código HTTP da recusa",
    "Seletor do botão na tela",
    "Linha de log gravada",
    "Evento interno disparado",
    "Código de status da resposta",
]


def _total_with(excerpt: str, missing: list[str]) -> Decomposition:
    return Decomposition(
        obligations=(
            ObligationProposal(excerpt=excerpt, testability="total", missing_info=missing),
        )
    )


@pytest.mark.parametrize(
    ("text", "excerpt"),
    [
        (
            "Com o e-mail vazio, o botão Enviar deve ficar desabilitado.",
            "o botão Enviar deve ficar desabilitado",
        ),
        (
            "Ao enviar um pedido sem itens pela API, o pedido deve ser recusado e não gravado.",
            "o pedido deve ser recusado e não gravado",
        ),
    ],
    ids=["interface", "api"],
)
@pytest.mark.parametrize("detalhe", DETALHES)
def test_detalhe_de_implementacao_nao_reduz_testabilidade(
    text: str, excerpt: str, detalhe: str
) -> None:
    d = decide(spec(text), {"CA-001": _total_with(excerpt, [detalhe])}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "total", detalhe
    assert ob.decision == "liberado"
    assert any(detalhe in x for x in ob.observation)
    assert ob.missing_info == []


def test_falta_de_valor_de_negocio_continua_reduzindo() -> None:
    text = "Com o e-mail vazio, o botão Enviar deve ficar desabilitado."
    d = decide(
        spec(text),
        {
            "CA-001": _total_with(
                "o botão Enviar deve ficar desabilitado", ["Tamanho máximo do e-mail"]
            )
        },
        [],
    )
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "parcial"
