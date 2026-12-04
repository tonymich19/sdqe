"""REQ-10 / HUM-013: revisão independente das decisões sensíveis (AC-080..084).

IA SIMULADA (FakeLLM): prova as regras de seleção, isolamento do conteúdo e comparação.
"""

from __future__ import annotations

import json

from sdqe.agents.revisor import review_sensitive, select_sensitive
from sdqe.agents.spec_analyzer import analyze
from sdqe.contracts import ReviewRecord
from sdqe.spec.parser import parse_text

SPEC = (
    "# Spec\n\n## RF-001 — Reserva\n\n### Descrição\nReserva de estoque.\n\n"
    "### Critérios de aceite\n"
    "- CA-001: Ao cancelar a reserva, o status deve ser CANCELADA e o aviso deve ser "
    "adequado.\n"
    "- CA-002: Ao confirmar a reserva, o status deve ser CONFIRMADA.\n"
)
OBS = [
    {"excerpt": "o status deve ser CANCELADA", "testability": "total"},
    {"excerpt": "o aviso deve ser adequado", "testability": "indeterminada"},
]


def _check(cid: str, undefined: list[str], obligations: list[dict[str, str]] | None = None):  # type: ignore[no-untyped-def]
    texts = {
        "CA-001": "o status deve ser CANCELADA",
        "CA-002": "o status deve ser CONFIRMADA",
    }
    out: dict[str, object] = {
        "criterion_id": cid,
        "result_excerpt": texts[cid],
        "undefined_terms": [{"term": t, "why": "a spec não diz"} for t in undefined],
        "contradicts": [],
    }
    if obligations is not None:
        out["obligations"] = obligations
    return out


INITIAL = {"criteria": [_check("CA-001", ["adequado"], OBS), _check("CA-002", [])], "findings": []}


def _initial(fake_llm):  # type: ignore[no-untyped-def]
    doc = parse_text(SPEC, "spec.md")
    return doc, analyze(doc, fake_llm({"analise_semantica": INITIAL}))


def test_selecao_de_decisoes_sensiveis(fake_llm) -> None:  # type: ignore[no-untyped-def]
    _, a = _initial(fake_llm)
    sel = select_sensitive(a)
    assert [cid for cid, _ in sel] == ["CA-001"]
    assert sel[0][1] == ["liberacao_parcial"]
    assert select_sensitive(a, unstable={"CA-002"})[1] == ("CA-002", ["instavel_no_historico"])


def test_revisor_nao_ve_a_decisao_inicial(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _initial(fake_llm)
    llm = fake_llm({"revisao_semantica": {"criteria": [_check("CA-001", ["adequado"], OBS)]}})
    review_sensitive(doc.document, a, llm, max_calls=20)
    ((task, prompt),) = llm.prompts
    assert task == "revisao_semantica:CA-001"
    for proibido in ("liberado", "bloqueado", "TERMO_SEM_DEFINICAO", "OB-CA-001", "a spec não diz"):
        assert proibido not in prompt.split("ESPECIFICAÇÃO:", 1)[0].split("REVISÃO", 1)[1]
        assert proibido not in prompt.split("ESPECIFICAÇÃO:", 1)[1]
    assert "CA-001" in prompt


def test_divergencia_vai_para_pessoa(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _initial(fake_llm)
    # O revisor acha o status indefinido e o aviso claro: diverge nas duas obrigações.
    other = [
        {"excerpt": "o status deve ser CANCELADA", "testability": "indeterminada"},
        {"excerpt": "o aviso deve ser adequado", "testability": "total"},
    ]
    llm = fake_llm({"revisao_semantica": {"criteria": [_check("CA-001", ["CANCELADA"], other)]}})
    out = review_sensitive(doc.document, a, llm, max_calls=20)
    (rec,) = out.reviews
    assert rec.divergent
    assert rec.reason
    assert rec.initial.decision == "liberado_parcialmente"
    assert rec.reviewer is not None
    assert {o.decision for o in out.obligations if o.criterion_id == "CA-001"} == {
        "pendente_revisao"
    }
    assert "CA-001" in out.pending_review_criteria
    assert "CA-001" in out.blocked_criteria
    # Uma obrigação que as duas avaliações liberam continua liberada.
    agree = [
        {"excerpt": "o status deve ser CANCELADA", "testability": "total"},
        {"excerpt": "o aviso deve ser adequado", "testability": "total"},
    ]
    llm = fake_llm({"revisao_semantica": {"criteria": [_check("CA-001", [], agree)]}})
    out = review_sensitive(doc.document, a, llm, max_calls=20)
    status, aviso = [o for o in out.obligations if o.criterion_id == "CA-001"]
    assert status.decision == "liberado"
    assert aviso.decision == "pendente_revisao"
    assert "divergencia_revisor" in aviso.reasons


def test_concordancia_nao_e_aprovacao(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _initial(fake_llm)
    llm = fake_llm({"revisao_semantica": {"criteria": [_check("CA-001", ["adequado"], OBS)]}})
    out = review_sensitive(doc.document, a, llm, max_calls=20)
    (rec,) = out.reviews
    assert not rec.divergent
    assert rec.outcome == "mantida"
    assert out.criterion_decisions == a.criterion_decisions
    assert not {"approved_by", "human", "approval"} & set(ReviewRecord.model_fields)
    assert "aprovad" not in json.dumps(rec.model_dump(mode="json"))


def test_teto_de_chamadas_e_custo(fake_llm) -> None:  # type: ignore[no-untyped-def]
    doc, a = _initial(fake_llm)
    llm = fake_llm({"revisao_semantica": {"criteria": [_check("CA-001", ["adequado"], OBS)]}})
    out = review_sensitive(doc.document, a, llm, max_calls=1, unstable={"CA-002"})
    assert len(llm.prompts) == 1
    feito, pulado = out.reviews
    assert feito.outcome == "mantida"
    assert feito.latency_s is not None
    assert {"cost_usd", "input_tokens", "output_tokens", "model_effective"} <= set(
        ReviewRecord.model_fields
    )
    assert pulado.criterion_id == "CA-002"
    assert pulado.outcome == "nao_revisada_teto"
    assert any(p.code == "revisao_pulada_teto" for p in out.semantic_problems)
    nenhum = fake_llm({})
    out = review_sensitive(doc.document, a, nenhum, max_calls=0)
    assert nenhum.prompts == []
    assert [r.outcome for r in out.reviews] == ["nao_revisada_teto"]
