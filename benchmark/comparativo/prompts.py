"""Montagem dos prompts dos participantes LLM, sem alterar o texto das ferramentas.

O texto de cada ferramenta (SKILL.md e as referências que ela manda carregar) entra
literalmente como instrução de sistema. A mensagem do usuário é a mesma para todos os
participantes, inclusive o "Claude sem skills", e só acrescenta: o documento, o aviso de modo
não interativo (não há pessoa para responder perguntas) e o apêndice de saída comum.
O apêndice é idêntico para todos e está versionado (APENDICE_VERSAO); ver
BENCHMARK-PROTOCOL.md, decisão P-04.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

APENDICE_VERSAO = "saida-comum.v1"

INSTRUCAO_NEUTRA = (
    "Revise a especificação abaixo e aponte os problemas que encontrar nela "
    "(por exemplo: ambiguidades, contradições, redundâncias, informação ausente, critérios "
    "não testáveis, dependências indefinidas, condições de fronteira)."
)

MODO_NAO_INTERATIVO = (
    "Execução não interativa: não há pessoa disponível para responder perguntas, aprovar "
    "etapas ou escolher opções, e você não pode ler nem gravar arquivos. Onde o seu processo "
    "faria uma pergunta, registre-a como um problema encontrado. Não reescreva a especificação."
)

APENDICE = """Ao final, além da sua resposta normal, inclua UM bloco ```json com este formato
(use null para o que você não informa; não invente campos):
{"achados": [{"requisito": "id do requisito/critério ou null",
  "categoria": "seu rótulo de categoria",
  "severidade": "seu rótulo de severidade ou null",
  "trecho": "trecho literal da especificação que evidencia o problema, ou null",
  "justificativa": "texto curto",
  "obrigacoes": ["obrigações testáveis que você identificou no requisito"] ou null,
  "confianca": "seu rótulo de confiança ou null"}]}"""

# Cenário A (só a especificação): artefatos de cada participante que entram como sistema.
ARTEFATOS_A: dict[str, list[str]] = {
    "claude-sem-skills": [],
    "spec-kit": ["github_spec-kit/templates/commands/clarify.md"],
    "requirements-clarity": ["softaworks_agent-toolkit/skills/requirements-clarity/SKILL.md"],
    "spec-auditor": [
        "lousy-agents_skills/skills/spec-auditor/SKILL.md",
        "lousy-agents_skills/skills/spec-auditor/references/audit-rubric.md",
        "lousy-agents_skills/skills/spec-auditor/references/output-contract.md",
    ],
    "analyze-spec": [
        "sequenzia_agent-alchemy/claude/sdd-tools/agents/spec-analyzer.md",
        "sequenzia_agent-alchemy/claude/sdd-tools/skills/analyze-spec/SKILL.md",
        "sequenzia_agent-alchemy/claude/sdd-tools/skills/analyze-spec/references/analysis-criteria.md",
        "sequenzia_agent-alchemy/claude/sdd-tools/skills/analyze-spec/references/common-issues.md",
        "sequenzia_agent-alchemy/claude/sdd-tools/skills/analyze-spec/references/report-template.md",
    ],
    "problem-based-srs": [
        "RafaelGorski_Problem-Based-SRS/skills/problem-based-srs/SKILL.md",
        "RafaelGorski_Problem-Based-SRS/skills/problem-based-srs/reference/validate.md",
        "RafaelGorski_Problem-Based-SRS/skills/problem-based-srs/reference/writing-style.md",
    ],
    "spec-driven-development": ["addyosmani_agent-skills/skills/spec-driven-development/SKILL.md"],
}

# Cenário B (contextual): o Spec Kit troca clarify por analyze (que exige spec+plan+tasks).
ARTEFATOS_B: dict[str, list[str]] = {
    **ARTEFATOS_A,
    "spec-kit": ["github_spec-kit/templates/commands/analyze.md"],
}


def sistema(externos: Path, participante: str, cenario: str = "A") -> str:
    arts = (ARTEFATOS_A if cenario == "A" else ARTEFATOS_B)[participante]
    partes = []
    for rel in arts:
        texto = (externos / rel).read_text("utf-8")
        partes.append(f"<!-- arquivo: {rel} -->\n{texto}")
    return "\n\n".join(partes)


def usuario(documento: str, fontes: list[dict[str, Any]] | None = None) -> str:
    blocos = [INSTRUCAO_NEUTRA, MODO_NAO_INTERATIVO, "## Especificação\n\n" + documento]
    for f in fontes or []:
        blocos.append(f"## Documento de contexto: {f['id']} ({f['type']})\n\n{f['text']}")
    blocos.append(APENDICE)
    return "\n\n".join(blocos)


def impressao(externos: Path) -> dict[str, Any]:
    """SHA-256 de cada prompt de sistema e do texto fixo do usuário (congelamento)."""
    out: dict[str, Any] = {"apendice": APENDICE_VERSAO, "usuario_fixo": _sha(usuario(""))}
    for cen, tabela in (("A", ARTEFATOS_A), ("B", ARTEFATOS_B)):
        out[cen] = {p: _sha(sistema(externos, p, cen)) for p in tabela}
    return out


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    import sys

    print(json.dumps(impressao(Path(sys.argv[1])), indent=1))
