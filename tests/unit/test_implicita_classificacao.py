"""OBS-G2-RF-01 (rodada 3): obrigação implícita segue as regras da explícita.

Na rodada real a IA não propôs obrigação e pôs o critério inteiro como parte não resolvida;
mesmo com Critical conferido o critério ficava pendente. Agora: ausência comprovada de
informação indispensável (Critical que atinge a obrigação) bloqueia; análise inconclusiva
continua pendente; nunca se gera teste nesses estados. Variações sintéticas em domínios
diferentes, sem relação com os IDs do Golden. Dados fictícios.
"""

from __future__ import annotations

import pytest
from semantica_helpers import critical, spec, warning

from sdqe.semantica import Decomposition, ObligationProposal, decide

CASES = [
    # (texto, alerta, testabilidade esperada)
    (
        "O módulo deve processar as faturas de forma adequada.",
        ("adequada", "TERMO_SEM_DEFINICAO"),
        "impossivel",
    ),
    ("O painel de frotas deve ser agradável.", ("agradável", "TERMO_SEM_DEFINICAO"), "impossivel"),
    (
        "O limite de crédito do cliente deve ser respeitado.",
        ("limite de crédito", "TERMO_SEM_DEFINICAO"),
        "indeterminada",
    ),
    ("O sistema deve cuidar das matrículas.", (None, "RESULTADO_AUSENTE"), "impossivel"),
]


def _unresolved_only(text: str) -> Decomposition:
    return Decomposition(unresolved=(text.rstrip("."),))


@pytest.mark.parametrize(("text", "alert", "testability"), CASES)
def test_ausencia_comprovada_bloqueia_a_implicita(
    text: str, alert: tuple[str | None, str], testability: str
) -> None:
    term, code = alert
    d = decide(spec(text), {"CA-001": _unresolved_only(text)}, [critical("CA-001", term, code)])
    (ob,) = d.obligations_of("CA-001")
    crit = d.criterion("CA-001")
    assert ob.implicit
    assert ob.decision == "bloqueado"
    assert ob.testability == testability
    assert crit.decision == "bloqueado"
    assert crit.unresolved == []
    assert "parte_nao_resolvida_bloqueada" in ob.reasons  # rastreável: não sumiu


def test_analise_inconclusiva_continua_pendente_e_sem_testabilidade_total() -> None:
    text = "O relatório mensal deve consolidar as vendas."
    d = decide(spec(text), {"CA-001": _unresolved_only(text)}, [])
    (ob,) = d.obligations_of("CA-001")
    assert d.criterion("CA-001").decision == "pendente_revisao"
    assert ob.testability == "indeterminada"
    assert d.criterion("CA-001").unresolved


def test_warning_nao_vira_bloqueio() -> None:
    text = "O desconto deve valer entre 10 e 20 itens."
    d = decide(spec(text), {"CA-001": _unresolved_only(text)}, [warning("CA-001", "entre 10 e 20")])
    assert d.criterion("CA-001").decision == "pendente_revisao"


def test_contradicao_bloqueia_a_implicita() -> None:
    text = "O frete deve ser grátis e deve custar R$ 10,00."
    d = decide(
        spec(text), {"CA-001": _unresolved_only(text)}, [critical("CA-001", None, "CONTRADICAO")]
    )
    assert d.criterion("CA-001").decision == "bloqueado"


def test_parte_nao_resolvida_fora_da_obrigacao_bloqueada_continua_pendente() -> None:
    text = "O pedido deve ser gravado e o painel deve ser agradável."
    dec = Decomposition(
        obligations=(ObligationProposal(excerpt="O pedido deve ser gravado", testability="total"),),
        unresolved=("o painel deve ser agradável",),
    )
    d = decide(spec(text), {"CA-001": dec}, [critical("CA-001", "agradável")])
    # A parte não resolvida não tem dona implícita: continua pendente (nada é absorvido).
    assert d.criterion("CA-001").decision == "pendente_revisao"
