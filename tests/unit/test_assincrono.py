"""REQ-15: processo assíncrono sem janela não ganha prazo inventado (AC-130, AC-131).

05/12 (RC-05, proposta da adjudicação): a falta de janela ou gatilho não bloqueia mais o
cenário lógico; muda a viabilidade da execução para ``nao_determinada``. Antes: bloqueado.
"""

from __future__ import annotations

from semantica_helpers import spec

from sdqe.semantica import AsyncProposal, Decomposition, ObligationProposal, decide


def test_sem_janela_gera_pergunta() -> None:
    doc = spec("Após o pagamento, o comprovante deve ser enviado por um processo agendado.")
    d = decide(doc, {}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.decision == "liberado"
    assert ob.feasibility == "nao_determinada"
    assert "assincrono_incompleto" in ob.reasons
    (q,) = [p for p in d.problems if p.code == "assincrono_incompleto"]
    assert "janela" in q.message
    assert not any(ch.isdigit() for ch in q.message)  # nenhum prazo inventado


def test_ia_declara_assincrono_sem_trecho_conferido() -> None:
    doc = spec("Após o pagamento, o comprovante deve ser enviado.")
    ob = ObligationProposal(
        excerpt="o comprovante deve ser enviado",
        testability="total",
        asynchronous=AsyncProposal(trigger="Após o pagamento", completion=None, window="em 5 min"),
    )
    d = decide(doc, {"CA-001": Decomposition(obligations=(ob,))}, [])
    (o,) = d.obligations_of("CA-001")
    assert o.decision == "liberado"
    assert o.feasibility == "nao_determinada"
    assert "assincrono_incompleto" in o.reasons


def test_com_janela_liberado() -> None:
    texto = (
        "Após o pagamento, um processo agendado deve enviar o comprovante e marcar o pedido "
        "como ENVIADO em até 10 minutos."
    )
    ob = ObligationProposal(
        excerpt="um processo agendado deve enviar o comprovante e marcar o pedido como ENVIADO "
        "em até 10 minutos",
        testability="total",
        asynchronous=AsyncProposal(
            trigger="Após o pagamento",
            completion="marcar o pedido como ENVIADO",
            window="em até 10 minutos",
        ),
    )
    d = decide(spec(texto), {"CA-001": Decomposition(obligations=(ob,))}, [])
    (o,) = d.obligations_of("CA-001")
    assert o.decision == "liberado", o.reasons
    sem_ia = decide(spec(texto), {}, [])
    assert sem_ia.criterion("CA-001").decision == "liberado"
