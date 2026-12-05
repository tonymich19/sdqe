"""Rodada 3: variações sintéticas contra sobreajuste ao Golden (pedido do Tony, §3).

As correções valem para redações equivalentes, ordem diferente, outros domínios,
dependências explícitas e informativas, condições compartilhadas e propriedades
inseparáveis. Nenhum texto daqui vem do Golden. Dados fictícios.
"""

from __future__ import annotations

import pytest
from semantica_helpers import critical, spec

from sdqe.semantica import Decomposition, ObligationProposal, decide


def _d(*excerpts: str) -> Decomposition:
    return Decomposition(
        obligations=tuple(ObligationProposal(excerpt=e, testability="total") for e in excerpts)
    )


def _state(d: object, cid: str) -> list[tuple[str, str, str]]:
    return sorted(
        (o.id, o.decision, o.testability)
        for o in d.obligations_of(cid)  # type: ignore[attr-defined]
    )


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        (
            "Ao fechar o lote, a nota deve ser emitida e o estoque deve ser baixado.",
            ("a nota deve ser emitida", "o estoque deve ser baixado"),
        ),
        (
            "When the batch closes, the invoice must be issued and the stock must be reduced.",
            ("the invoice must be issued", "the stock must be reduced"),
        ),
    ],
)
def test_ordem_das_obrigacoes_nao_muda_ids_nem_decisoes(text: str, parts: tuple[str, str]) -> None:
    a = decide(spec(text), {"CA-001": _d(*parts)}, [])
    b = decide(spec(text), {"CA-001": _d(*reversed(parts))}, [])
    assert _state(a, "CA-001") == _state(b, "CA-001")
    # a condição comum fica em todas, sem virar obrigação
    assert all(o.condition_excerpt for o in a.obligations_of("CA-001"))


def test_referencia_na_condicao_compartilhada_atinge_todas_as_obrigacoes() -> None:
    doc = spec(
        "A matrícula deve seguir a tabela fictícia.",
        "Após a matrícula (CA-001), o boleto deve ser gerado e o e-mail deve ser enviado.",
    )
    d = decide(
        doc,
        {"CA-002": _d("o boleto deve ser gerado", "o e-mail deve ser enviado")},
        [critical("CA-001", term="tabela fictícia")],
    )
    obs = d.obligations_of("CA-002")
    assert len(obs) == 2
    assert all(
        [(x.criterion_id, x.kind) for x in o.depends_on] == [("CA-001", "precondicao")] for o in obs
    )
    assert {o.decision for o in obs} == {"bloqueado"}


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        (
            "A reserva deve bloquear o quarto e cobrar o sinal em uma única transação.",
            ("bloquear o quarto", "cobrar o sinal em uma única transação"),
        ),
        (
            "O pedido deve reservar o item e debitar o cartão, ou nenhum dos dois.",
            ("reservar o item", "debitar o cartão, ou nenhum dos dois"),
        ),
    ],
)
def test_propriedade_inseparavel_em_outros_dominios(text: str, parts: tuple[str, str]) -> None:
    d = decide(spec(text), {"CA-001": _d(*parts)}, [])
    (ob,) = d.obligations_of("CA-001")
    assert "propriedade_atomica" in ob.reasons


def test_implicita_bloqueada_em_ingles() -> None:
    text = "The report must look nice."
    d = decide(
        spec(text),
        {"CA-001": Decomposition(unresolved=("The report must look nice",))},
        [critical("CA-001", term="nice", code="RESULTADO_AUSENTE")],
    )
    assert d.criterion("CA-001").decision == "bloqueado"
