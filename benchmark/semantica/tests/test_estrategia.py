"""Invólucro de variantes, gravador e reprodutor (escritos antes da implementação)."""

from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import BaseModel

from benchmark.semantica import estrategia, gravacao
from sdqe.agents.spec_analyzer import SemanticReview

ESPEC = [
    {
        "id": "RF-001",
        "titulo": "Reservas",
        "descricao": "",
        "criterios": [{"id": "CA-001", "texto": "A reserva deve ser confirmada."}],
    }
]
PROMPT = "regras...\nESPECIFICAÇÃO:\n" + json.dumps(ESPEC, ensure_ascii=False)


def _review(cid: str = "CA-001") -> dict[str, Any]:
    return {
        "criteria": [
            {
                "criterion_id": cid,
                "result_excerpt": "A reserva deve ser confirmada.",
                "undefined_terms": [],
                "contradicts": [],
            }
        ],
        "findings": [],
    }


class _Outro(BaseModel):
    ok: bool


class _LLM:
    def __init__(self) -> None:
        self.chamadas: list[tuple[str, str]] = []

    def ask(self, prompt: str, response_model: type[Any], *, task: str) -> Any:
        self.chamadas.append((task, prompt))
        if response_model is SemanticReview:
            cid = task.rsplit(":", 1)[1] if "revisao" in task else "CA-001"
            return SemanticReview.model_validate(_review(cid))
        return response_model.model_validate({"ok": True})


def test_especificacao_do_prompt():
    assert estrategia.especificacao_do_prompt(PROMPT) == ESPEC
    with pytest.raises(ValueError, match="ESPECIFICAÇÃO"):
        estrategia.especificacao_do_prompt("sem marcador")


def test_v00_repassa_o_prompt_original_sem_mudanca():
    llm = _LLM()
    envolto = estrategia.LLMComEstrategia(llm, estrategia.V00())
    r = envolto.ask(PROMPT, SemanticReview, task="analise_semantica")
    assert isinstance(r, SemanticReview)
    assert llm.chamadas == [("analise_semantica", PROMPT)]


def test_tarefa_fora_da_analise_semantica_passa_direto():
    llm = _LLM()
    envolto = estrategia.LLMComEstrategia(llm, estrategia.V01())
    assert envolto.ask("gere testes", _Outro, task="geracao:RF-001").ok is True
    assert llm.chamadas == [("geracao:RF-001", "gere testes")]


def test_v01_usa_prompt_minimo_com_a_mesma_spec_e_o_mesmo_contrato():
    llm = _LLM()
    envolto = estrategia.LLMComEstrategia(llm, estrategia.V01())
    r = envolto.ask(PROMPT, SemanticReview, task="analise_semantica")
    assert r.criteria[0].criterion_id == "CA-001"
    ((task, prompt),) = llm.chamadas
    assert task == "v01:analise_semantica"
    assert "regras..." not in prompt  # o prompt do SDQE não vai junto
    assert estrategia.especificacao_do_prompt(prompt) == ESPEC
    assert len(estrategia.V01.INSTRUCAO.splitlines()) <= 8


def test_revisao_recebe_so_o_criterio_pedido():
    llm = _LLM()
    envolto = estrategia.LLMComEstrategia(llm, estrategia.V01())
    r = envolto.ask(PROMPT, SemanticReview, task="revisao_semantica:CA-001")
    assert [c.criterion_id for c in r.criteria] == ["CA-001"]
    assert "CA-001" in llm.chamadas[0][1]
    assert llm.chamadas[0][0] == "v01:revisao_semantica:CA-001"


def test_gravador_e_reprodutor():
    llm = _LLM()
    g = gravacao.Gravador(llm)
    r1 = g.ask(PROMPT, SemanticReview, task="analise_semantica")
    assert len(g.registros) == 1
    reg = g.registros[0]
    assert reg["task"] == "analise_semantica"
    assert reg["prompt_sha256"] == gravacao.sha(PROMPT)
    assert reg["resposta"] == r1.model_dump(mode="json")
    rep = gravacao.Reprodutor(json.loads(json.dumps(g.registros)))
    r2 = rep.ask(PROMPT, SemanticReview, task="analise_semantica")
    assert r2 == r1
    with pytest.raises(gravacao.ChamadaNaoGravada):
        rep.ask(PROMPT + "x", SemanticReview, task="analise_semantica")


def test_reprodutor_respeita_a_ordem_de_chamadas_repetidas():
    llm = _LLM()
    g = gravacao.Gravador(llm)
    g.ask(PROMPT, SemanticReview, task="analise_semantica")
    g.ask(PROMPT, SemanticReview, task="analise_semantica")
    g.registros[1]["resposta"]["criteria"][0]["result_excerpt"] = None
    rep = gravacao.Reprodutor(g.registros)
    a = rep.ask(PROMPT, SemanticReview, task="analise_semantica")
    b = rep.ask(PROMPT, SemanticReview, task="analise_semantica")
    assert a.criteria[0].result_excerpt is not None
    assert b.criteria[0].result_excerpt is None


def test_variante_roda_o_pipeline_do_sdqe_de_ponta_a_ponta():
    from pathlib import Path

    from sdqe import golden_v2

    gf = golden_v2.load(Path(__file__).resolve().parents[3] / "golden" / "semantica-v2.json")
    caso = next(c for c in gf.cases if c.id == "G2-042")

    class _Roteiro(_LLM):
        def ask(self, prompt: str, response_model: type[Any], *, task: str) -> Any:
            self.chamadas.append((task, prompt))
            spec = estrategia.especificacao_do_prompt(prompt)
            crits = [c for r in spec for c in r["criterios"]]
            if ":" in task.removeprefix("v01:"):
                cid = task.rsplit(":", 1)[1]
                crits = [c for c in crits if c["id"] == cid]
            return SemanticReview.model_validate(
                {
                    "criteria": [
                        {
                            "criterion_id": c["id"],
                            "result_excerpt": c["texto"],
                            "undefined_terms": [],
                            "contradicts": [],
                        }
                        for c in crits
                    ],
                    "findings": [],
                }
            )

    llm = _Roteiro()
    rep = golden_v2._analyze(caso, estrategia.LLMComEstrategia(llm, estrategia.V01()))
    assert rep is not None
    assert rep.semantic_review == "executada"
    assert all(t.startswith("v01:") for t, _ in llm.chamadas)
