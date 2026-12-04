"""Limites da conferência literal de evidências (regressões de 04/12)."""

from __future__ import annotations

from sdqe.agents.spec_analyzer import analyze
from sdqe.prd.parser import normalize
from sdqe.spec.parser import parse_text

SPEC = """## RF-001 — Pedido

### Descrição
Campos editáveis: “cliente”, data e observações — nada mais.

### Critérios de aceite
- CA-001: Quando o usuário edita os campos editáveis, então o pedido é salvo.
"""


def _review(excerpt: str) -> dict[str, object]:
    return {
        "criteria": [
            {
                "criterion_id": "CA-001",
                "result_excerpt": "o pedido é salvo",
                "undefined_terms": [],
                "written_terms": [{"term": "campos editáveis", "definition_excerpt": excerpt}],
                "open_boundary_terms": [],
                "contradicts": [],
            }
        ],
        "findings": [],
    }


def _codes(fake_llm, excerpt: str) -> list[str]:  # type: ignore[no-untyped-def]
    rep = analyze(parse_text(SPEC), fake_llm({"analise_semantica": _review(excerpt)}))
    return sorted(a.code for a in rep.alerts)


def test_aspas_e_travessao_tipograficos_nao_derrubam_a_conferencia(fake_llm) -> None:  # type: ignore[no-untyped-def]
    assert normalize("“cliente” — x") == normalize('"cliente" - x')
    assert _codes(fake_llm, 'Campos editáveis: "cliente", data e observações - nada mais') == []


def test_trecho_curto_demais_nao_prova_definicao(fake_llm) -> None:  # type: ignore[no-untyped-def]
    # "data" está na spec, mas uma palavra solta não define "campos editáveis".
    assert "TERMO_SEM_DEFINICAO" in _codes(fake_llm, "data")


def test_trecho_que_nao_esta_na_spec_continua_critical(fake_llm) -> None:  # type: ignore[no-untyped-def]
    assert "TERMO_SEM_DEFINICAO" in _codes(fake_llm, "campos editáveis são cliente e itens")
