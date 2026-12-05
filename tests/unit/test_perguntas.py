"""REQ-12: perguntas específicas, agrupadas, sem valor afirmado como regra (AC-100..105)."""

from __future__ import annotations

import re

from semantica_helpers import critical, spec

from sdqe.contracts import ClarificationQuestion
from sdqe.semantica import decide
from sdqe.semantica.perguntas import build_questions

DOC = spec(
    "Ao enviar o pedido, o aviso deve ser adequado.",
    "Ao cancelar o pedido, o aviso deve ser adequado.",
)


def _q(alerts):  # type: ignore[no-untyped-def]
    alerts = [a.model_copy(update={"id": f"AL-{i:03d}"}) for i, a in enumerate(alerts, 1)]
    _, questions, _ = build_questions(DOC, alerts, decide(DOC, {}, alerts))
    return questions


def test_pergunta_tem_os_cinco_campos() -> None:
    (q,) = _q([critical("CA-001", term="adequado")])
    assert {"missing", "why", "obligations", "decision_needed", "source"} <= set(
        ClarificationQuestion.model_fields
    )
    assert "adequado" in q.missing
    assert q.why
    assert q.decision_needed
    assert q.obligations
    assert q.source.source_id == "spec"
    assert q.source.line == DOC.requirements[0].criteria[0].line
    assert "adequado" in q.source.excerpt


def test_pergunta_nao_afirma_regra() -> None:
    alerta = critical("CA-001", term="adequado").model_copy(
        update={
            "message": '"adequado": use fonte de 14 px e a cor #FF0000',
            "suggestion": "O aviso deve ter 14 px e ficar vermelho.",
        }
    )
    (q,) = _q([alerta])
    texto = " ".join([q.missing, q.why, q.decision_needed])
    assert not re.search(r"\d", texto)  # nenhum valor sugerido no corpo da pergunta
    assert q.hypotheses
    assert all(h.startswith("Hipótese da IA (não é regra):") for h in q.hypotheses)


def test_perguntas_agrupadas() -> None:
    (q,) = _q([critical("CA-001", term="adequado"), critical("CA-002", term="Adequado")])
    assert q.criteria == ["CA-001", "CA-002"]
    assert len(q.obligations) == 2
    assert q.id.startswith("QS-")
    assert q.version


def test_versao_muda_com_a_pergunta() -> None:
    (a,) = _q([critical("CA-001", term="adequado")])
    (b,) = _q([critical("CA-001", term="adequado"), critical("CA-002", term="adequado")])
    assert a.id == b.id  # mesma causa
    assert a.version != b.version  # a pergunta mudou (mais obrigações)


def _rejeicao(texto: str, fake_llm):  # type: ignore[no-untyped-def]
    from sdqe.agents.spec_analyzer import analyze
    from sdqe.spec.parser import parse_text

    md = (
        "# Spec\n\n## RF-001 — Cadastro\n\n### Descrição\nCadastro de clientes.\n\n"
        f"### Critérios de aceite\n- CA-001: {texto}\n"
    )
    review = {
        "criteria": [
            {
                "criterion_id": "CA-001",
                "result_excerpt": texto.split(", ", 1)[1].rstrip("."),
                "undefined_terms": [],
                "contradicts": [],
                "rejection_signal": "nao_fixado",
            }
        ],
        "findings": [],
    }
    return analyze(parse_text(md, "spec.md"), fake_llm({"analise_semantica": review}))


def test_rejeicao_observavel_sem_alerta(fake_llm) -> None:  # type: ignore[no-untyped-def]
    for texto in (
        "Com e-mail repetido, o cadastro não deve ser gravado.",
        "Com e-mail repetido, a API deve responder HTTP 409.",
        "Com e-mail repetido, o status do pedido deve ficar REJEITADO.",
        "Com e-mail repetido, o botão Salvar deve ficar desabilitado.",
        "Com e-mail repetido, a mensagem deve informar o motivo da recusa.",
    ):
        rep = _rejeicao(texto, fake_llm)
        assert [a.code for a in rep.alerts] == [], texto


def test_rejeicao_sem_sinal_gera_alerta(fake_llm) -> None:  # type: ignore[no-untyped-def]
    rep = _rejeicao("Com e-mail repetido, o cadastro deve ser recusado.", fake_llm)
    assert [(a.code, a.term) for a in rep.alerts] == [("DETALHE_EM_ABERTO", "sinal da rejeição")]
