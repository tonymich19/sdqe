"""REQ-16 / HUM-011: só decisões revisadas por pessoa são reaproveitadas (AC-140..143, AC-103)."""

from __future__ import annotations

import inspect
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from sdqe import benchmark, golden
from sdqe.agents.spec_analyzer import analyze
from sdqe.semantica.reuso import (
    HumanDecision,
    KeyContext,
    apply_reuse,
    load,
    record_answer,
    reuse_key,
)
from sdqe.spec.parser import parse_text

SPEC = (
    "# Spec\n\n## RF-001 — Reserva\n\n### Descrição\nReserva de estoque.\n\n"
    "### Critérios de aceite\n"
    "- CA-001: Ao cancelar a reserva, o status deve ser CANCELADA e o aviso deve ser "
    "adequado.\n"
    "- CA-002: Ao confirmar a reserva, o status deve ser CONFIRMADA.\n"
)
REVIEW = {
    "criteria": [
        {
            "criterion_id": "CA-001",
            "result_excerpt": "o status deve ser CANCELADA",
            "undefined_terms": [{"term": "adequado", "why": "a spec não diz"}],
            "contradicts": [],
            "obligations": [
                {"excerpt": "o status deve ser CANCELADA", "testability": "total"},
                {"excerpt": "o aviso deve ser adequado", "testability": "indeterminada"},
            ],
        },
        {
            "criterion_id": "CA-002",
            "result_excerpt": "o status deve ser CONFIRMADA",
            "undefined_terms": [],
            "contradicts": [],
        },
    ],
    "findings": [],
}
CTX = KeyContext(
    config_sha256="cfg", prompt_version="p1", model="opus", sources_sha256={"spec": "s1"}
)


def _analysis(fake_llm, spec: str = SPEC):  # type: ignore[no-untyped-def]
    parsed = parse_text(spec, "spec.md")
    return parsed.document, analyze(parsed, fake_llm({"analise_semantica": REVIEW}))


def _answer(tmp_path: Path, fake_llm, **kw: object) -> tuple[Path, HumanDecision]:  # type: ignore[no-untyped-def]
    doc, a = _analysis(fake_llm)
    (q,) = [q for q in a.questions if "CA-001" in q.criteria]
    aviso = next(o.id for o in a.obligations if "aviso" in o.excerpt)
    path = tmp_path / "decisoes-humanas.jsonl"
    args: dict[str, object] = {
        "question_id": q.id,
        "question_version": q.version,
        "obligations": {aviso: "liberado"},
        "by": "Pessoa Fictícia",
        "on": date(2026, 12, 5),
        "note": "aviso com o motivo, conferido com o time",
        "justification": "aviso conferido com o time",
        "origin": "terminal_interativo",
    }
    args.update(kw)
    dec = record_answer(path, doc, a, CTX, **args)  # type: ignore[arg-type]
    return path, dec


def test_resposta_versionada(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    path, dec = _answer(tmp_path, fake_llm)
    assert load(path) == [dec]
    assert dec.criterion_id == "CA-001"
    with pytest.raises(ValueError, match="versão"):
        _answer(tmp_path, fake_llm, question_version="outra")
    with pytest.raises(ValidationError):
        HumanDecision.model_validate({**dec.model_dump(), "by": ""})


def test_chave_completa(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    path, dec = _answer(tmp_path, fake_llm)
    doc, a = _analysis(fake_llm)
    out = apply_reuse(doc, a, load(path), CTX)
    aviso = next(o for o in out.obligations if "aviso" in o.excerpt)
    assert aviso.decision == "liberado"
    assert aviso.decision_origin == "reaproveitada"
    assert aviso.reused_from == dec.id
    crit = next(c for c in out.criterion_decisions if c.criterion_id == "CA-001")
    # "adequado" é juízo de valor: a obrigação liberada pela pessoa continua com testabilidade
    # "impossivel" (RC-03), então o critério não vira "liberado" integral.
    assert crit.decision == "liberado_parcialmente"
    assert crit.decision_origin == "reaproveitada"
    assert "CA-001" not in out.blocked_criteria


def test_invalidacao_seletiva(tmp_path: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    path, _ = _answer(tmp_path, fake_llm)
    doc, a = _analysis(fake_llm)
    for ctx in (
        KeyContext("cfg2", "p1", "opus", {"spec": "s1"}),
        KeyContext("cfg", "p2", "opus", {"spec": "s1"}),
        KeyContext("cfg", "p1", "sonnet", {"spec": "s1"}),
        KeyContext("cfg", "p1", "opus", {"spec": "s2"}),
    ):
        out = apply_reuse(doc, a, load(path), ctx)
        crit = next(c for c in out.criterion_decisions if c.criterion_id == "CA-001")
        assert crit.decision == "liberado_parcialmente", ctx
        assert crit.decision_origin == "nova"
    # Mudar o texto de CA-001 invalida só a decisão dele; CA-002 não é afetado.
    novo = SPEC.replace("o aviso deve ser adequado", "o aviso deve ser adequado e visível")
    doc2, a2 = _analysis(fake_llm, novo)
    assert reuse_key(doc2, a2, "CA-001", CTX) != reuse_key(doc, a, "CA-001", CTX)
    assert reuse_key(doc2, a2, "CA-002", CTX) == reuse_key(doc, a, "CA-002", CTX)


def test_benchmark_e_golden_sem_reuso() -> None:
    for module in (benchmark, golden):
        src = inspect.getsource(module)
        assert "semantica.reuso" not in src
        assert "apply_reuse" not in src
    assert "reuse" not in inspect.signature(analyze).parameters


def test_origem_da_decisao(fake_llm) -> None:  # type: ignore[no-untyped-def]
    _, a = _analysis(fake_llm)
    assert {o.decision_origin for o in a.obligations} == {"nova"}
    assert {c.decision_origin for c in a.criterion_decisions} == {"nova"}


def test_definicao_do_glossario_alterada_depois_da_aprovacao_invalida_o_reuso(  # type: ignore[no-untyped-def]
    tmp_path: Path, fake_llm
) -> None:
    # G2-023 (AC-245): decisão humana tomada com uma versão do glossário não vale para outra.
    antes = KeyContext("cfg", "p1", "opus", {"spec": "s1", "glossario": "g1"})
    depois = KeyContext("cfg", "p1", "opus", {"spec": "s1", "glossario": "g2"})
    doc, a = _analysis(fake_llm)
    (q,) = [q for q in a.questions if "CA-001" in q.criteria]
    aviso = next(o.id for o in a.obligations if "aviso" in o.excerpt)
    path = tmp_path / "decisoes-humanas.jsonl"
    record_answer(
        path,
        doc,
        a,
        antes,
        question_id=q.id,
        question_version=q.version,
        obligations={aviso: "liberado"},
        by="Pessoa Fictícia",
        on=date(2026, 12, 5),
        note="fictício",
        justification="fictício",
        origin="terminal_interativo",
    )
    assert (
        next(
            c
            for c in apply_reuse(doc, a, load(path), antes).criterion_decisions
            if c.criterion_id == "CA-001"
        ).decision_origin
        == "reaproveitada"
    )
    crit = next(
        c
        for c in apply_reuse(doc, a, load(path), depois).criterion_decisions
        if c.criterion_id == "CA-001"
    )
    assert crit.decision_origin == "nova"
