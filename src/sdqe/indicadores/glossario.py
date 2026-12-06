"""Glossário dos códigos de motivo e de limitação dos itens (indicators 1.1, RF-016; D-M40-02).

Tabela fixa, escrita por pessoa e revisada pelo Tony: a IA nunca escreve estas mensagens, e o
painel não traduz código por conta própria. Um código emitido que não está aqui vai para
``glossary.undefined`` do documento, para ser visto e acrescentado.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

MENSAGENS: dict[str, str] = {
    # specification_compliance: por que o critério não está "conforme"
    "teste_com_defeito": "A falha foi revisada por pessoa e atribuída ao teste, não ao código.",
    "spec_em_revisao": "A falha foi revisada por pessoa e atribuída à especificação, que está "
    "em revisão.",
    "sem_teste": "Critério automatizável sem teste ligado.",
    "nao_medido": "Critério não medido nesta execução.",
    "bloqueado_critical": "Critério bloqueado por alerta Critical na especificação.",
    "teste_nao_executou": "Ao menos um teste do critério não executou.",
    "evidencia_experimental": "Coberto só por teste de origem experimental (sem aprovação humana).",
    "evidencia_nao_verificavel": "A conformidade não pode ser conferida: falta o hash do "
    "coverage.json ou dos registros humanos no manifest.",
    "assercoes_nao_revisadas": "Nenhuma pessoa registrou o que as asserções do teste verificam "
    "para este critério.",
    "rastreabilidade_nao_verificavel": "O registro de rastreabilidade não tem hash do teste: "
    "não há como conferir se é o teste executado.",
    "rastreabilidade_desatualizada": "O registro de rastreabilidade deixou de valer: o teste "
    "ou o critério mudou depois da revisão.",
    "rastreabilidade_incompativel": "O registro de rastreabilidade não corresponde ao arquivo "
    "de teste executado nesta execução.",
    "excecao_humana": "Liberado por exceção humana autorizada: não é comprovação de conformidade.",
    "roteiro_ausente": "Critério manual sem resultado de roteiro registrado.",
    "roteiro_sem_evidencia": "Roteiro manual marcado como aprovado sem evidência ou sem quem "
    "executou.",
    "roteiro_pendente": "Roteiro manual pendente de execução.",
    "roteiro_falhou": "Roteiro manual executado com falha.",
    "roteiro_invalido": "Resultado de roteiro manual inválido.",
    "roteiro_desatualizado": "Resultado de roteiro manual desatualizado: o critério mudou "
    "depois da execução.",
    # limitações dos indicadores
    "registros_humanos_ausentes": "A execução não tem registros_humanos.json: revisões de "
    "falha e de rastreabilidade não puderam ser lidas.",
    "tpr_nao_mede_cobertura": "Test Pass Rate mede só os testes executados; não mede cobertura "
    "da especificação.",
}


def codes_in(indicators: Iterable[dict[str, Any]]) -> set[str]:
    out: set[str] = set()
    for ind in indicators:
        out |= set(ind.get("limitations") or [])
        for it in ind.get("items") or []:
            out |= set(it.get("reasons") or []) | set(it.get("limitations") or [])
    return out


def glossary(indicators: Iterable[dict[str, Any]]) -> dict[str, Any]:
    used = codes_in(indicators)
    return {
        "reasons": {c: MENSAGENS[c] for c in sorted(used) if c in MENSAGENS},
        "undefined": sorted(c for c in used if c not in MENSAGENS),
    }
