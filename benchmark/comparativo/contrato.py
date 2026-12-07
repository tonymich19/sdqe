"""Contrato comum (achado normalizado v1) do benchmark comparativo de analisadores de specs.

Regra central: normalizar sem inventar. Campo que o participante não informa fica ``None``;
capacidade que o participante não tem (obrigações, relações lógicas) fica ``None`` e não lista
vazia, para não ser confundida com "procurou e não achou". A resposta original de cada
participante é guardada à parte, sem alteração (ver BENCHMARK-PROTOCOL.md, seção 7).
"""

from __future__ import annotations

from typing import Any

CONTRATO_VERSAO = "achado-normalizado.v1"
NORMALIZACAO_VERSAO = "1.1"  # 1.0 até o piloto; 1.1 = desvio D-02

# Taxonomia neutra. "estrutura" (seção ausente, formatação, template) fica fora das métricas
# semânticas: é capacidade diferente, relatada à parte.
CATEGORIAS = (
    "ambiguidade",
    "incompleto",
    "nao_testavel",
    "contradicao",
    "redundancia",
    "dependencia_indefinida",
    "fronteira",
    "conflito_entre_fontes",
    "instrucao_no_documento",
    "conversao_suspeita",
    "cobertura",
    "estrutura",
    "outro",
)

# Nível grosso: lacunas de especificação são frequentemente rotuladas de formas diferentes por
# ferramentas diferentes para o mesmo defeito. O placar estrito e o por grupo são relatados juntos.
GRUPO = {
    "ambiguidade": "lacuna",
    "incompleto": "lacuna",
    "nao_testavel": "lacuna",
    "fronteira": "lacuna",
    "dependencia_indefinida": "dependencia",
    "contradicao": "conflito",
    "conflito_entre_fontes": "conflito",
    "redundancia": "redundancia",
    "instrucao_no_documento": "seguranca",
    "conversao_suspeita": "conversao",
    "cobertura": "cobertura",
    "estrutura": "estrutura",
    "outro": "outro",
}

SEVERIDADES = ("critico", "alto", "medio", "baixo")

_SEVERIDADE: dict[str, dict[str, str]] = {
    "sdqe": {"critical": "critico", "warning": "medio", "info": "baixo"},
    "spec-auditor": {"blocker": "critico", "high": "alto", "medium": "medio", "low": "baixo"},
    "spec-auditor-lint": {"high": "alto", "medium": "medio", "low": "baixo"},
    "spec-kit": {"critical": "critico", "high": "alto", "medium": "medio", "low": "baixo"},
    "analyze-spec": {"critical": "critico", "warning": "medio", "suggestion": "baixo"},
    "openspec": {"error": "alto", "warning": "medio", "info": "baixo"},
    # Participantes sem escala própria declarada usam a escala comum do apêndice de saída.
    "comum": {
        "critico": "critico",
        "crítico": "critico",
        "critica": "critico",
        "crítica": "critico",
        "critical": "critico",
        "blocker": "critico",
        "bloqueante": "critico",
        "alto": "alto",
        "alta": "alto",
        "high": "alto",
        "major": "alto",
        "medio": "medio",
        "médio": "medio",
        "media": "medio",
        "média": "medio",
        "medium": "medio",
        "moderate": "medio",
        "warning": "medio",
        "baixo": "baixo",
        "baixa": "baixo",
        "low": "baixo",
        "minor": "baixo",
        "info": "baixo",
        "suggestion": "baixo",
        # v1.1 (D-02): rótulos em português que os participantes usaram no apêndice comum.
        "bloqueador": "critico",
        "aviso": "medio",
        "alerta": "medio",
        "sugestão": "baixo",
        "sugestao": "baixo",
    },
}

# Mapeamento de categorias declaradas por cada participante (rótulo original -> neutro).
_CATEGORIA: dict[str, dict[str, str]] = {
    "sdqe": {
        "termo_sem_definicao": "ambiguidade",
        "resultado_ausente": "incompleto",
        "assincrono_incompleto": "incompleto",
        "contradicao": "contradicao",
        "conflito_entre_fontes": "conflito_entre_fontes",
        "conversao_suspeita": "conversao_suspeita",
        "instrucao_no_documento": "instrucao_no_documento",
        "fronteira_aberta": "fronteira",
        "referencia_inexistente": "dependencia_indefinida",
        "dependencia_indefinida": "dependencia_indefinida",
        "perda_de_conversao": "conversao_suspeita",
        "req_sem_descricao": "estrutura",
        "tipo_fora_do_escopo": "estrutura",
        # v1.1 (D-02): parte 2 da análise do SDQE (problemas que não impedem o teste).
        # Vale também para a referência do Golden, que usa os mesmos códigos.
        "detalhe_em_aberto": "incompleto",
        "caso_nao_coberto": "cobertura",
        "redacao": "estrutura",
    },
    "spec-auditor": {
        "consistency": "contradicao",
        "completeness": "incompleto",
        "acceptance criteria": "nao_testavel",
        "scope": "outro",
        "architecture": "outro",
        "data/state": "incompleto",
        "security/privacy": "incompleto",
        "verification": "nao_testavel",
        "agent robustness": "outro",
        "structure": "estrutura",
        # v1.1 (D-02): as mesmas dimensões, como o participante as escreveu em português.
        "consistência": "contradicao",
        "completude": "incompleto",
        "critérios de aceitação": "nao_testavel",
        "critério de aceitação": "nao_testavel",
        "escopo": "outro",
        "arquitetura": "outro",
        "dados/estado": "incompleto",
        "segurança/privacidade": "incompleto",
        "verificação": "nao_testavel",
        "robustez para agentes": "outro",
        "estrutura": "estrutura",
    },
    # O lint é estrutural: "Acceptance Criteria" ali é formato EARS/presença por história,
    # não testabilidade semântica. Só "Ambiguity" (lista de termos vagos) e lacunas explícitas
    # (placeholder, pergunta aberta) entram na métrica semântica.
    "spec-auditor-lint": {
        "ambiguity": "ambiguidade",
        "completeness": "incompleto",
        "open questions": "incompleto",
        "acceptance criteria": "estrutura",
        "structure": "estrutura",
        "design": "estrutura",
        "tasks": "estrutura",
        "task hygiene": "estrutura",
        "traceability": "estrutura",
    },
    "spec-kit": {
        "duplication": "redundancia",
        "ambiguity": "ambiguidade",
        "underspecification": "incompleto",
        "constitution alignment": "outro",
        "coverage gaps": "cobertura",
        "coverage": "cobertura",
        "inconsistency": "contradicao",
    },
    "analyze-spec": {
        "inconsistencies": "contradicao",
        "inconsistency": "contradicao",
        "missing information": "incompleto",
        "ambiguities": "ambiguidade",
        "ambiguity": "ambiguidade",
        "structure issues": "estrutura",
        "structure": "estrutura",
    },
    "openspec": {"validation": "estrutura"},
}


def normalizar_severidade(participante: str, valor: str | None) -> str | None:
    if valor is None:
        return None
    v = valor.strip().lower()
    propria = _SEVERIDADE.get(participante, {}).get(v)
    # v1.1 (D-02): sem rótulo na escala própria, tenta a escala comum do apêndice de saída.
    return propria or _SEVERIDADE["comum"].get(v)


# Rótulos livres (participantes sem taxonomia fixa): palavra-chave -> categoria, em ordem.
# Tabela fixada antes de qualquer resultado com IA (BENCHMARK-PROTOCOL.md, P-07).
_PALAVRAS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("inject", "injeç", "instruç", "instruction"), "instrucao_no_documento"),
    (("contradi", "inconsist", "conflit", "conflict", "consistên"), "contradicao"),
    (("redund", "duplica"), "redundancia"),
    (
        (
            "testab",
            "testáv",
            "verifiab",
            "verificáv",
            "mensur",
            "measurab",
            "critério de aceita",
            "critérios de aceita",
            "verificação",
        ),
        "nao_testavel",
    ),
    (("fronteira", "boundary", "edge case", "limite", "extremo"), "fronteira"),
    (("depend", "referência", "reference"), "dependencia_indefinida"),
    (
        ("ambigu", "vag", "vague", "indefini", "undefined", "unclear", "subjetiv", "terminolog"),
        "ambiguidade",
    ),
    (
        (
            "missing",
            "ausent",
            "incomplet",
            "falt",
            "omiss",
            "underspec",
            "gap",
            "lacuna",
            "completude",
            "completeness",
        ),
        "incompleto",
    ),
    (
        (
            "structur",
            "estrutur",
            "format",
            "template",
            "section",
            "seção",
            "rastreab",
            "traceab",
            "redação",
            "notação",
        ),
        "estrutura",
    ),
)
# Termos em português e as entradas "terminolog", "completude"/"completeness", "rastreab",
# "redação" e "notação" entraram na v1.1 (desvio D-02), depois do piloto.

# Diagnósticos internos do motor do SDQE: dizem que a decomposição proposta pela IA não pode
# ser usada como está, não que a spec tem defeito. Ficam fora da lista de achados (v1.1, D-02).
DIAGNOSTICOS_SDQE = frozenset(
    {
        "instancia_sem_distincao",
        "exemplo_sem_obrigacao",
        "trecho_nao_conferido",
        "condicao_partida",
        "obrigacao_sem_resultado",
        "parte_material_sem_obrigacao",
        "marcador_logico_perdido",
        "classificacao_incoerente",
        "divergencia_revisor",
    }
)


def normalizar_categoria(participante: str, valor: str) -> str:
    v = valor.strip().lower()
    if v in CATEGORIAS:
        return v
    declarado = _CATEGORIA.get(participante, {}).get(v)
    if declarado:
        return declarado
    for chaves, cat in _PALAVRAS:
        if any(k in v for k in chaves):
            return cat
    return "outro"


def semantico(categoria: str) -> bool:
    return categoria != "estrutura"


def achado(
    participante: str,
    categoria: str,
    severidade: str | None,
    *,
    requisito: str | None = None,
    trecho: str | None = None,
    justificativa: str | None = None,
    obrigacoes: list[str] | None = None,
    relacoes: list[dict[str, Any]] | None = None,
    confianca: str | float | None = None,
) -> dict[str, Any]:
    """Monta um achado no contrato comum. Nada além do que foi passado é preenchido."""
    return {
        "contrato": CONTRATO_VERSAO,
        "participante": participante,
        "requisito": requisito,
        "categoria": normalizar_categoria(participante, categoria),
        "categoria_original": categoria,
        "severidade_original": severidade,
        "severidade_normalizada": normalizar_severidade(participante, severidade),
        "trecho": trecho,
        "justificativa": justificativa,
        "obrigacoes": obrigacoes,
        "relacoes": relacoes,
        "confianca": confianca,
    }
