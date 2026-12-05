"""REQ-11: deduplicação por causa raiz sem mudar decisões (AC-090..092)."""

from __future__ import annotations

from semantica_helpers import critical, spec, warning

from sdqe.semantica import decide
from sdqe.semantica.perguntas import build_questions

DOC = spec(
    "Ao enviar o pedido, o aviso deve ser adequado.",
    "Ao cancelar o pedido, o aviso deve ser adequado.",
    "Ao pagar o pedido, o recibo deve ter formato válido.",
)


def _alerts():  # type: ignore[no-untyped-def]
    a = [
        critical("CA-001", term="adequado"),
        critical("CA-002", term="adequado"),
        critical("CA-003", term="formato válido"),
        warning("CA-003", term="recibo", code="DETALHE_EM_ABERTO"),
    ]
    return [x.model_copy(update={"id": f"AL-{i:03d}"}) for i, x in enumerate(a, 1)]


def test_mesma_causa_agrupada() -> None:
    alerts = _alerts()
    d = decide(DOC, {}, alerts)
    groups, _, _ = build_questions(DOC, alerts, d)
    (adequado,) = [g for g in groups if "adequado" in g.terms]
    assert adequado.criteria == ["CA-001", "CA-002"]
    assert adequado.alert_ids == ["AL-001", "AL-002"]
    assert len(adequado.obligations) == 2
    # A deduplicação não muda nenhuma decisão.
    assert d.criterion("CA-001").decision == "bloqueado"
    assert d.criterion("CA-002").decision == "bloqueado"


def test_problemas_distintos_nao_fundidos() -> None:
    alerts = _alerts()
    groups, _, _ = build_questions(DOC, alerts, decide(DOC, {}, alerts))
    keys = [g.key for g in groups]
    assert len(keys) == len(set(keys)) == 3  # adequado, formato válido, detalhe do recibo
    formato = next(g for g in groups if "formato válido" in g.terms)
    assert formato.criteria == ["CA-003"]


def test_contagens_separadas() -> None:
    alerts = _alerts()
    _, _, summary = build_questions(DOC, alerts, decide(DOC, {}, alerts))
    assert summary.raw_alerts == 4
    assert summary.unique_causes == 3
    assert summary.affected_criteria == 3
    assert summary.blocked_obligations == 3
