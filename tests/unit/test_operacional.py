"""Viabilidade operacional separada da testabilidade semântica (REQ-23, AC-227..231).

Necessidade de controlar relógio, eventos ou processo externo sai do texto, com o trecho.
Disponibilidade do ambiente, execução manual e automação ficam não determinadas: o SDQE não
inventa capacidade do ambiente de teste. Dados fictícios; nenhum teste cita caso do Golden.
"""

from __future__ import annotations

from semantica_helpers import spec

from sdqe.semantica import Decomposition, ObligationProposal, decide
from sdqe.semantica.proposta import OperationalNeedProposal


def _one(excerpt: str, **kw: object) -> Decomposition:
    return Decomposition(
        obligations=(ObligationProposal(excerpt=excerpt, testability="total", **kw),)  # type: ignore[arg-type]
    )


def test_prazo_escrito_pede_controle_de_relogio_sem_mudar_testabilidade() -> None:
    text = "O cupom deve expirar 15 minutos após a emissão; depois disso deve ser recusado."
    d = decide(spec(text), {"CA-001": _one(text.rstrip("."))}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "total"
    assert ob.decision == "liberado"
    kinds = {n.kind for n in ob.operational.needs}
    assert kinds == {"controle_de_relogio"}
    assert all(n.origin == "regra" and n.excerpt in text for n in ob.operational.needs)
    assert ob.operational.availability == "nao_determinada"
    assert ob.operational.automation == "nao_determinada"
    assert ob.operational.manual_execution == "nao_determinada"


def test_indisponibilidade_na_condicao_pede_controle_do_processo_externo() -> None:
    text = 'Quando o serviço de frete estiver fora do ar por mais de 2 horas, a compra deve ficar "Aguardando".'
    d = decide(spec(text), {"CA-001": _one('a compra deve ficar "Aguardando"')}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "total"
    assert {n.kind for n in ob.operational.needs} == {
        "controle_de_processo_externo",
        "controle_de_relogio",
    }
    assert ob.operational.availability == "nao_determinada"


def test_processo_em_lote_pede_simulacao_de_eventos() -> None:
    text = "O processamento noturno deve marcar as faturas vencidas como Atrasadas."
    d = decide(spec(text), {"CA-001": _one(text.rstrip("."))}, [])
    (ob,) = d.obligations_of("CA-001")
    assert "simulacao_de_eventos" in {n.kind for n in ob.operational.needs}
    assert ob.testability == "total"


def test_sem_necessidade_operacional_lista_vazia() -> None:
    text = "O botão Enviar deve ficar desabilitado."
    d = decide(spec(text), {"CA-001": _one(text.rstrip("."))}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.operational.needs == []


def test_necessidade_da_ia_so_entra_com_trecho_conferido() -> None:
    text = "O comprovante deve ser enviado ao e-mail do cliente."
    good = OperationalNeedProposal(kind="infraestrutura", excerpt="enviado ao e-mail do cliente")
    bad = OperationalNeedProposal(kind="dados", excerpt="base de clientes de homologação")
    d = decide(spec(text), {"CA-001": _one(text.rstrip("."), operational_needs=[good, bad])}, [])
    (ob,) = d.obligations_of("CA-001")
    assert [(n.kind, n.origin) for n in ob.operational.needs] == [("infraestrutura", "ia")]
    assert any(p.code == "trecho_nao_conferido" for p in d.problems)
    assert ob.operational.availability == "nao_determinada"  # nunca afirmada pela IA
