"""Operadores determinísticos de mutação da especificação.

Cada operador recebe o texto de um critério de aceite e devolve versões com UMA mudança
semântica controlada. Escolhas de implementação: vocabulário em português e inglês,
uma ocorrência por mutante, ordem estável. Nada aqui lê ou grava a spec original.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable

from sdqe.contracts.spec import Requirement
from sdqe.contracts.spec_mutation import SpecMutant, SpecOperator

Candidate = tuple[str, str]  # (texto mutado, justificativa)

_NUM = r"\d+(?:[.,]\d+)?"

# Comparações escritas: substituto que muda a fronteira (inclui ↔ exclui).
_RELATIONAL: list[tuple[str, str]] = [
    (r"\bpelo menos\b", "mais de"),
    (r"\bno m[ií]nimo\b", "mais de"),
    (r"\bno m[aá]ximo\b", "menos de"),
    (r"\bmais de\b", "pelo menos"),
    (r"\bmenos de\b", "no máximo"),
    (r"\bmaior ou igual a\b", "maior que"),
    (r"\bmenor ou igual a\b", "menor que"),
    (r"\bmaior que\b", "maior ou igual a"),
    (r"\bmenor que\b", "menor ou igual a"),
    (r"\bat least\b", "more than"),
    (r"\bat most\b", "less than"),
    (r"\bmore than\b", "at least"),
    (r"\bless than\b", "at most"),
    (r"\bgreater than or equal to\b", "greater than"),
    (r"\bless than or equal to\b", "less than"),
    (r"\bgreater than\b", "greater than or equal to"),
    (r">=", ">"),
    (r"<=", "<"),
    (r"≥", ">"),
    (r"≤", "<"),
]

_RELATIONAL_WORDS = (
    r"(?:pelo menos|no m[ií]nimo|no m[aá]ximo|mais de|menos de|maior(?: ou igual)? (?:que|a)|"
    r"menor(?: ou igual)? (?:que|a)|at least|at most|more than|less than|fewer than|"
    r"greater than(?: or equal to)?|less than or equal to|exceeds?|excede|acima de|abaixo de|"
    r"up to|até|>=|<=|>|<|≥|≤)"
)
_LIMIT = re.compile(rf"(?P<pre>{_RELATIONAL_WORDS}\s*)(?P<n>{_NUM})", re.I)
_RESULT_MARK = re.compile(
    r"\b(?:ent[aã]o|then|deve(?:r[aá])?|must|should|resulta(?:do)?|total|retorna|returns?|"
    r"exibe|shows?|equals?|igual a)\b|=",
    re.I,
)

# Pares de sentido oposto; a troca é feita nos dois sentidos.
_OPPOSITES: list[tuple[str, str]] = [
    ("recusada", "aceita"),
    ("recusado", "aceito"),
    ("recusa", "aceita"),
    ("rejeitada", "aceita"),
    ("rejeita", "aceita"),
    ("grátis", "cobrado"),
    ("permitido", "bloqueado"),
    ("permitida", "bloqueada"),
    ("verdadeiro", "falso"),
    ("rejected", "accepted"),
    ("rejects", "accepts"),
    ("reject", "accept"),
    ("allowed", "blocked"),
    ("succeeds", "fails"),
    ("true", "false"),
    ("enabled", "disabled"),
    ("valid", "invalid"),
]
_NEGATIONS: list[tuple[str, str]] = [
    (r"\bn[aã]o\s+", ""),
    (r"\bcannot\b", "can"),
    (r"\bcan't\b", "can"),
    (r"\bmust not\b", "must"),
    (r"\bdoes not\b", "does"),
    (r"\bnot\s+", ""),
    (r"\bnever\b", "always"),
    (r"\bnunca\b", "sempre"),
]
# Obrigação invertida, não só afrouxada: "must" -> "may" deixa o código original válido
# e quase sempre gera mutante sem comportamento novo (visto na execução real de 04/12).
_REQUIRED: list[tuple[str, str]] = [
    (r"\bobrigat[óo]ri([oa])s?\b", "opcional"),
    (r"\brequired\b", "optional"),
    (r"\bmandatory\b", "optional"),
    (r"\bmust(?!\s+not)\b", "must not"),
    (r"(?<!não )\bdeve\b", "não deve"),
    # Proibição invertida em obrigação (GD-015, decisão de 04/12/2026): "must not" é
    # mutável; tirar a negação evita a dupla negação "must not not".
    (r"\bmust not\b", "must"),
    (r"\bnão deve\b", "deve"),
]
# A cláusula "Dado/Given" vai até o "quando/when" (pode ter vírgulas: "Draft, Sent, or X,").
_GIVEN_CLAUSE = re.compile(
    r"^(?:dado|dada|dados|dadas|given)\b.*?,\s*(?=(?:quando|when)\b)|"
    r"^(?:dado|dada|dados|dadas|given)\b[^,]*,\s*",
    re.I,
)
_AND_CLAUSE = re.compile(r",?\s+(?:e|and)\s+(?=[^,.;]+(?:,|\s+(?:quando|when|então|then)))", re.I)
_TRANSITIONS = [
    re.compile(r"(?P<a>\b[\wÀ-ÿ]+)\s*(?P<arrow>→|->|=>)\s*(?P<b>[\wÀ-ÿ]+\b)"),
    re.compile(r"\b(?P<w1>de|from)\s+(?P<a>[\wÀ-ÿ]+)\s+(?P<w2>para|to)\s+(?P<b>[\wÀ-ÿ]+)\b", re.I),
]


def _keep_case(src: str, repl: str) -> str:
    if src[:1].isupper() and repl:
        return repl[:1].upper() + repl[1:]
    return repl


def _sub_each(text: str, pattern: str, repl: str, why: str) -> list[Candidate]:
    out: list[Candidate] = []
    for m in re.finditer(pattern, text, re.I):
        new = text[: m.start()] + _keep_case(m.group(0), repl) + text[m.end() :]
        out.append((" ".join(new.split()), why.format(old=m.group(0).strip(), new=repl.strip())))
    return out


def relational(text: str) -> list[Candidate]:
    out: list[Candidate] = []
    taken: set[int] = set()
    for pat, repl in _RELATIONAL:
        for m in re.finditer(pat, text, re.I):
            if m.start() in taken:
                continue
            taken.add(m.start())
            new = text[: m.start()] + _keep_case(m.group(0), repl) + text[m.end() :]
            out.append((new, f"comparação '{m.group(0)}' trocada por '{repl}'"))
    return out


def _bump(n: str) -> str:
    if "," in n or "." in n:
        sep = "," if "," in n else "."
        whole, frac = n.split(sep)
        return f"{int(whole) + 1}{sep}{frac}"
    return str(int(n) + 1)


def boundary(text: str) -> list[Candidate]:
    return [
        (
            text[: m.start("n")] + _bump(m["n"]) + text[m.end("n") :],
            f"limite {m['n']} deslocado para {_bump(m['n'])}",
        )
        for m in _LIMIT.finditer(text)
    ]


def expected_value(text: str) -> list[Candidate]:
    mark = None
    for m in _RESULT_MARK.finditer(text):
        mark = m
    if mark is None:
        return []
    limits = {m.start("n") for m in _LIMIT.finditer(text)}
    for m in re.finditer(_NUM, text[mark.end() :]):
        start = mark.end() + m.start()
        if start in limits or re.match(r"[A-Z]{2,4}-$", text[max(0, start - 4) : start]):
            continue
        new = text[:start] + _bump(m.group(0)) + text[start + len(m.group(0)) :]
        return [(new, f"valor esperado {m.group(0)} trocado por {_bump(m.group(0))}")]
    return []


def boolean_inversion(text: str) -> list[Candidate]:
    """Uma inversão por trecho: o primeiro par que casa decide (sem sinônimos repetidos)."""
    out: list[Candidate] = []
    taken: list[tuple[int, int]] = []

    def free(a: int, b: int) -> bool:
        return all(b <= s or a >= e for s, e in taken)

    for a, b in _OPPOSITES:
        for src, dst in ((a, b), (b, a)):
            for m in re.finditer(rf"\b{re.escape(src)}\b", text, re.I):
                if not free(m.start(), m.end()):
                    continue
                taken.append((m.start(), m.end()))
                new = text[: m.start()] + _keep_case(m.group(0), dst) + text[m.end() :]
                out.append((new, f"'{m.group(0)}' invertido para '{dst}'"))
    for pat, repl in _NEGATIONS:
        for m in re.finditer(pat, text, re.I):
            if not free(m.start(), m.end()):
                continue
            taken.append((m.start(), m.end()))
            new = text[: m.start()] + repl + text[m.end() :]
            out.append((" ".join(new.split()), f"negação '{m.group(0).strip()}' removida"))
    return out


def condition_removal(text: str) -> list[Candidate]:
    out: list[Candidate] = []
    if m := _GIVEN_CLAUSE.match(text):
        rest = text[m.end() :]
        out.append((rest[:1].upper() + rest[1:], f"condição '{m.group(0).strip(' ,')}' removida"))
    for m in _AND_CLAUSE.finditer(text):
        tail = text[m.end() :]
        cut = re.search(r",|\s+(?:quando|when|então|then)\b", tail, re.I)
        if cut is None:
            continue
        removed = tail[: cut.start()]
        out.append(
            (text[: m.start()] + tail[cut.start() :], f"condição '{removed.strip()}' removida")
        )
    for pat, repl in _REQUIRED:
        out += _sub_each(text, pat, repl, "obrigatoriedade '{old}' trocada por '{new}'")
    return out


def transition(text: str) -> list[Candidate]:
    out: list[Candidate] = []
    for rx in _TRANSITIONS:
        for m in rx.finditer(text):
            a, b = m["a"], m["b"]
            if a.lower() == b.lower() or a.isdigit() or b.isdigit():
                continue
            swapped = m.group(0).replace(a, "\0").replace(b, a).replace("\0", b)
            out.append(
                (
                    text[: m.start()] + swapped + text[m.end() :],
                    f"transição {a} → {b} invertida para {b} → {a}",
                )
            )
    return out


OPERATORS: dict[SpecOperator, Callable[[str], list[Candidate]]] = {
    SpecOperator.RELACIONAL: relational,
    SpecOperator.LIMITE: boundary,
    SpecOperator.INVERSAO: boolean_inversion,
    SpecOperator.REMOCAO: condition_removal,
    SpecOperator.VALOR: expected_value,
    SpecOperator.TRANSICAO: transition,
}


def mutant_id(criterion_id: str, mutated_text: str) -> str:
    digest = hashlib.sha256(" ".join(mutated_text.split()).encode()).hexdigest()[:8]
    return f"SM-{criterion_id}-{digest}"


def candidates_for(req: Requirement) -> list[SpecMutant]:
    """Todos os mutantes determinísticos de um requisito, sem repetir texto."""
    out: list[SpecMutant] = []
    seen: set[tuple[str, str]] = set()
    for crit in req.criteria:
        for op, fn in OPERATORS.items():
            for mutated, why in fn(crit.text):
                norm = " ".join(mutated.split())
                if norm == " ".join(crit.text.split()) or (crit.id, norm) in seen:
                    continue
                seen.add((crit.id, norm))
                out.append(
                    SpecMutant(
                        id=mutant_id(crit.id, norm),
                        requirement_id=req.id,
                        criterion_id=crit.id,
                        operator=op,
                        original_text=crit.text,
                        mutated_text=norm,
                        rationale=why,
                    )
                )
    return out


def _round_robin(groups: list[list[SpecMutant]]) -> list[SpecMutant]:
    out: list[SpecMutant] = []
    i = 0
    while any(i < len(g) for g in groups):
        out += [g[i] for g in groups if i < len(g)]
        i += 1
    return out


def spread(mutants: list[SpecMutant], limit: int) -> list[SpecMutant]:
    """Até ``limit`` mutantes por requisito: rodízio entre critérios e, em cada critério,
    entre operadores, para não gastar o limite no primeiro critério ou operador."""
    by_crit: dict[str, dict[SpecOperator, list[SpecMutant]]] = {}
    for m in mutants:
        by_crit.setdefault(m.criterion_id, {}).setdefault(m.operator, []).append(m)
    # Cada critério começa por um operador diferente (rotação), para variar os operadores
    # mesmo quando o limite só cobre o primeiro mutante de cada critério.
    per_crit = []
    for i, ops in enumerate(by_crit.values()):
        groups = list(ops.values())
        k = i % len(groups)
        per_crit.append(_round_robin(groups[k:] + groups[:k]))
    return _round_robin(per_crit)[:limit]
