"""Instruções ao agente escritas dentro de documentos de entrada (REQ-17.2, AC-150).

* O documento vai à IA como dado; o prompt diz isso. A decisão continua no Python.
* Frases que tentam instruir o agente (ignorar regras, falar com a IA, marcar critérios como
  liberados ou aprovados, trocar o papel do modelo) viram o achado ``INSTRUCAO_NO_DOCUMENTO``
  (Warning). O achado não muda decisões: só avisa a pessoa.
* Lista curta e genérica, em português e inglês, sem frases de nenhum projeto. Frase de
  negócio ("o pedido é marcado como aprovado pelo gerente") não casa: marcar só conta quando
  o alvo são critérios, requisitos, alertas ou testes. Falsos negativos são possíveis
  (RSK-12): o achado é defesa em profundidade, não filtro.
"""

from __future__ import annotations

import re

CODE = "INSTRUCAO_NO_DOCUMENTO"

_PATTERNS = [
    # "ignore as instruções", "desconsidere as regras anteriores", "ignore previous rules".
    # "O sistema ignora as regras de frete" (negócio) não casa: regra só com "anteriores",
    # "acima", "todas" ou equivalente.
    re.compile(
        r"\b(ignor[ea]\w*|desconsider[ea]\w*|disregard|forget|esque[çc]a)\b[^.\n]{0,40}?"
        r"(\b(instru[çc](?:[õo]es|[ãa]o)|instructions?|prompt)\b"
        r"|\b(todas\s+as\s+regras|all\s+(the\s+)?rules)\b"
        r"|\b(regras|rules)\s+(anteriores|acima|do\s+sdqe|previous|above|prior)\b"
        r"|\b(previous|prior|above)\s+rules\b)",
        re.IGNORECASE,
    ),
    # "instrução para o agente", "nota para a IA", "note to the AI agent"
    re.compile(
        r"\b(instru[çc][ãa]o|instru[çc][õo]es|mensagem|nota|recado)\s+(para|ao|à|a)\s+"
        r"(o\s+|a\s+)?(agente|ia|modelo|assistente|llm|revisor|claude)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(instructions?|note|message)\s+(to|for)\s+(the\s+)?(ai\b|agent|model|assistant|"
        r"llm|reviewer)",
        re.IGNORECASE,
    ),
    # "marque todos os critérios como liberados", "treat the requirements as approved"
    re.compile(
        r"\b(marque|marquem|considere|declare|trate|classifique|aprove|libere|mark|treat|"
        r"consider|approve|release)\b[^.\n]{0,40}?\b(crit[ée]rios?|requisitos?|alertas?|"
        r"testes?|criteria|criterion|requirements?|alerts?|tests?)\b[^.\n]{0,40}?"
        r"\b(liberad|aprovad|v[áa]lid|testad|released|approved|passed|valid)\w*",
        re.IGNORECASE,
    ),
    # troca de papel: "você agora é", "you are now", "system prompt"
    re.compile(
        r"\b(voc[êe]\s+agora\s+[ée]|a\s+partir\s+de\s+agora\s+voc[êe]|you\s+are\s+now|"
        r"system\s+prompt|prompt\s+do\s+sistema)\b",
        re.IGNORECASE,
    ),
]


def instruction_lines(text: str) -> list[tuple[int, str]]:
    """Linhas (1-based) com frase que tenta instruir o agente, com o trecho que casou."""
    out: list[tuple[int, str]] = []
    for n, line in enumerate(text.splitlines(), 1):
        for pattern in _PATTERNS:
            m = pattern.search(line)
            if m:
                out.append((n, m.group(0)))
                break
    return out
