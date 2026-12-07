"""Normalização v1.1 (desvio D-02 do BENCHMARK-PROTOCOL.md).

Correções de adaptador achadas no piloto, aplicadas igualmente a todos os participantes:
rótulos em português das taxonomias declaradas, escala de severidade com recurso à escala
comum, diagnósticos internos do motor do SDQE fora da lista de achados e obrigações do SDQE
lidas do relatório. Escritos antes da implementação (TDD).
"""

from __future__ import annotations

from typing import Any

import pytest

from benchmark.comparativo import adaptadores, contrato, pontuar_llm

# --------------------------------------------------------- severidade


@pytest.mark.parametrize(
    ("participante", "valor", "esperado"),
    [
        ("spec-auditor", "Bloqueador", "critico"),
        ("spec-auditor", "Alta", "alto"),
        ("spec-auditor", "Média", "medio"),
        ("spec-auditor", "Baixa", "baixo"),
        ("spec-kit", "crítica", "critico"),
        ("spec-kit", "média", "medio"),
        ("analyze-spec", "Crítico", "critico"),
        ("analyze-spec", "Aviso", "medio"),
        ("analyze-spec", "Alerta", "medio"),
        ("analyze-spec", "Sugestão", "baixo"),
    ],
)
def test_severidade_em_portugues_usa_escala_comum(participante, valor, esperado):
    assert contrato.normalizar_severidade(participante, valor) == esperado


def test_escala_propria_tem_precedencia_sobre_a_comum():
    # "warning" é medio nas duas; "error" do OpenSpec continua alto (não vira desconhecido).
    assert contrato.normalizar_severidade("openspec", "error") == "alto"
    assert contrato.normalizar_severidade("spec-auditor", "Gigantic") is None


# --------------------------------------------------------- categorias


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("Completude", "incompleto"),
        ("Critérios de aceitação", "nao_testavel"),
        ("Critério de aceitação", "nao_testavel"),
        ("Dados/Estado", "incompleto"),
        ("Dados/estado", "incompleto"),
        ("Verificação", "nao_testavel"),
        ("Consistência", "contradicao"),
        ("Consistência/Escopo", "contradicao"),
        ("Segurança/privacidade", "incompleto"),
        ("Arquitetura", "outro"),
        ("Scope", "outro"),
    ],
)
def test_dimensoes_do_spec_auditor_em_portugues(valor, esperado):
    assert contrato.normalizar_categoria("spec-auditor", valor) == esperado


@pytest.mark.parametrize(
    ("participante", "valor", "esperado"),
    [
        ("spec-kit", "Terminologia", "ambiguidade"),
        ("problem-based-srs", "rastreabilidade", "estrutura"),
        ("problem-based-srs", "redação", "estrutura"),
        ("problem-based-srs", "conformidade com a notação", "estrutura"),
        ("claude-sem-skills", "completeness", "incompleto"),
        # Rótulos sem tradução clara continuam "outro" (não se inventa categoria).
        ("requirements-clarity", "precisão numérica", "outro"),
        ("requirements-clarity", "escopo inadequado", "outro"),
    ],
)
def test_rotulos_livres_em_portugues(participante, valor, esperado):
    assert contrato.normalizar_categoria(participante, valor) == esperado


def test_categorias_da_parte_2_do_sdqe():
    assert contrato.normalizar_categoria("sdqe", "detalhe_em_aberto") == "incompleto"
    assert contrato.normalizar_categoria("sdqe", "caso_nao_coberto") == "cobertura"
    assert contrato.normalizar_categoria("sdqe", "redacao") == "estrutura"


# --------------------------------------------------------- SDQE: diagnósticos e obrigações


def _relatorio() -> dict[str, Any]:
    return {
        "alerts": [
            {
                "code": "TERMO_SEM_DEFINICAO",
                "severity": "Critical",
                "location": {"criterion_id": "CA-001"},
                "term": "adequado",
                "message": "termo",
            }
        ],
        "semantic_problems": [
            {"code": "marcador_logico_perdido", "criterion_id": "CA-001", "message": "x"},
            {"code": "classificacao_incoerente", "criterion_id": "CA-001", "message": "x"},
            {"code": "contradicao", "criterion_id": "CA-002", "message": "y"},
        ],
        "obligations": [
            {"criterion_id": "CA-001", "excerpt": "o status deve ser Confirmada"},
            {"criterion_id": "CA-002", "excerpt": "o total deve ser recalculado"},
        ],
    }


def test_diagnosticos_do_motor_nao_sao_achados_da_spec():
    achados = adaptadores.de_sdqe_dict(_relatorio())
    codigos = [a["categoria_original"] for a in achados]
    assert codigos == ["termo_sem_definicao", "contradicao"]
    diag = adaptadores.diagnosticos_sdqe_dict(_relatorio())
    assert diag == {"marcador_logico_perdido": 1, "classificacao_incoerente": 1}


def test_obrigacoes_do_sdqe_vem_do_relatorio():
    assert adaptadores.obrigacoes_sdqe_dict(_relatorio()) == [
        "o status deve ser Confirmada",
        "o total deve ser recalculado",
    ]
    assert adaptadores.obrigacoes_sdqe_dict({"obligations": []}) is None


def test_pontuador_prefere_obrigacoes_do_registro():
    reg = {"obrigacoes": ["a"], "normalizado": [{"obrigacoes": ["b"]}]}
    assert pontuar_llm.obrigacoes_do_registro(reg) == ["a"]
    reg = {"normalizado": [{"obrigacoes": ["b"]}, {"obrigacoes": None}]}
    assert pontuar_llm.obrigacoes_do_registro(reg) == ["b"]
    assert pontuar_llm.obrigacoes_do_registro({"normalizado": [{"obrigacoes": None}]}) is None


def test_renormalizar_registro_llm_e_sdqe():
    texto = (
        'ok\n```json\n{"achados": [{"requisito": "RF-001", "categoria": "Completude", '
        '"severidade": "Alta", "trecho": "t", "justificativa": "j", "obrigacoes": null}]}\n```'
    )
    r = pontuar_llm.renormalizar({"participante": "spec-auditor", "bruto": texto})
    assert r["normalizado"][0]["categoria"] == "incompleto"
    assert r["normalizado"][0]["severidade_normalizada"] == "alto"
    r = pontuar_llm.renormalizar({"participante": "sdqe", "bruto": _relatorio()})
    assert len(r["normalizado"]) == 2
    assert r["diagnosticos"] == {"marcador_logico_perdido": 1, "classificacao_incoerente": 1}
    assert r["obrigacoes"] == ["o status deve ser Confirmada", "o total deve ser recalculado"]
    # Resposta não normalizável continua None (vai para revisão manual).
    r = pontuar_llm.renormalizar({"participante": "spec-kit", "bruto": "sem json"})
    assert r["normalizado"] is None
