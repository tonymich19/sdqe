"""Operadores de mutação das quatro famílias aprovadas em 03/12/2026.

Famílias (decisão redefinida): troca de comparador, troca de condição lógica
``e``/``ou``, inversão booleana e alteração de limite numérico.

Escolhas de implementação:

* As trocas são regras fixas por token, aplicadas em posições determinísticas, para que
  a lista de mutações seja repetível e cada mutação tenha um ID estável.
* Python usa o tokenizador da biblioteca padrão; strings, comentários e docstrings
  nunca são alterados.
* TypeScript/JavaScript usa um analisador léxico simples que ignora strings, template
  literals e comentários. Para não confundir genéricos (``Array<T>``) com comparação,
  ``<`` e ``>`` só são trocados quando há espaço dos dois lados.
* Limite numérico: inteiros decimais viram ``n+1`` e ``n-1`` (``0`` só vira ``1``).
"""

from __future__ import annotations

import io
import re
import tokenize
from dataclasses import dataclass
from typing import Literal

Family = Literal["comparador", "logico", "booleano", "limite_numerico"]

PY_COMPARATOR = {">=": [">"], ">": [">="], "<=": ["<"], "<": ["<="], "==": ["!="], "!=": ["=="]}
PY_LOGICAL = {"and": "or", "or": "and"}
PY_BOOL = {"True": "False", "False": "True"}
TS_COMPARATOR = {
    ">=": [">"],
    ">": [">="],
    "<=": ["<"],
    "<": ["<="],
    "===": ["!=="],
    "!==": ["==="],
    "==": ["!="],
    "!=": ["=="],
}
TS_LOGICAL = {"&&": "||", "||": "&&"}
TS_BOOL = {"true": "false", "false": "true"}
_INT = re.compile(r"^(0|[1-9][0-9_]*)$")


@dataclass(frozen=True)
class Mutation:
    file: str
    line: int
    column: int
    offset: int
    family: Family
    original: str
    replacement: str

    @property
    def id(self) -> str:
        return (
            f"{self.file}:{self.line}:{self.column}:{self.family}:"
            f"{self.original}->{self.replacement}"
        )

    def apply(self, source: str) -> str:
        end = self.offset + len(self.original)
        if source[self.offset : end] != self.original:
            raise ValueError(f"o código mudou; mutação {self.id} não se aplica")
        return source[: self.offset] + self.replacement + source[end:]


def _int_variants(text: str) -> list[str]:
    if not _INT.match(text):
        return []
    n = int(text.replace("_", ""))
    return [str(n + 1)] if n == 0 else [str(n + 1), str(n - 1)]


def _line_offsets(source: str) -> list[int]:
    offs = [0]
    for line in source.splitlines(keepends=True):
        offs.append(offs[-1] + len(line))
    return offs


def python_mutations(source: str, file: str) -> list[Mutation]:
    offs = _line_offsets(source)
    out: list[Mutation] = []
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    for tok in tokens:
        (row, col) = tok.start
        offset = offs[row - 1] + col
        s = tok.string

        def add(
            family: Family,
            repl: str,
            s: str = s,
            row: int = row,
            col: int = col,
            offset: int = offset,
        ) -> None:
            out.append(Mutation(file, row, col + 1, offset, family, s, repl))

        if tok.type == tokenize.OP and s in PY_COMPARATOR:
            for r in PY_COMPARATOR[s]:
                add("comparador", r)
        elif tok.type == tokenize.NAME and s in PY_LOGICAL:
            add("logico", PY_LOGICAL[s])
        elif tok.type == tokenize.NAME and s in PY_BOOL:
            add("booleano", PY_BOOL[s])
        elif tok.type == tokenize.NUMBER:
            for r in _int_variants(s):
                add("limite_numerico", r)
    return out


_TS_OPS = sorted(
    {*TS_COMPARATOR, *TS_LOGICAL, "=>", ">>>", ">>", "<<", "<<=", ">>=", ">>>=", "??", "?."},
    key=len,
    reverse=True,
)
_IDENT = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
_NUM = re.compile(r"[0-9][0-9_]*(?:\.[0-9_]+)?(?:[eE][+-]?[0-9]+)?n?")


def _skip_string(src: str, i: int, quote: str) -> int:
    i += 1
    while i < len(src):
        ch = src[i]
        if ch == "\\":
            i += 2
            continue
        if ch == quote:
            return i + 1
        if quote != "`" and ch == "\n":
            return i
        i += 1
    return i


def typescript_mutations(source: str, file: str) -> list[Mutation]:  # noqa: PLR0915
    out: list[Mutation] = []
    i, line, line_start = 0, 1, 0
    n = len(source)
    prev_ident = ""
    while i < n:
        ch = source[i]
        if ch == "\n":
            line += 1
            i += 1
            line_start = i
            continue
        if source.startswith("//", i):
            j = source.find("\n", i)
            i = n if j < 0 else j
            continue
        if source.startswith("/*", i):
            j = source.find("*/", i + 2)
            j = n if j < 0 else j + 2
            line += source.count("\n", i, j)
            if "\n" in source[i:j]:
                line_start = source.rfind("\n", i, j) + 1
            i = j
            continue
        if source.startswith('"""', i):
            # Texto bruto de várias linhas (Kotlin, Java 15+, Dart, C# 11+).
            j = source.find('"""', i + 3)
            j = n if j < 0 else j + 3
            line += source.count("\n", i, j)
            if "\n" in source[i:j]:
                line_start = source.rfind("\n", i, j) + 1
            i = j
            prev_ident = ""
            continue
        if ch in "'\"`":
            j = _skip_string(source, i, ch)
            line += source.count("\n", i, j)
            if "\n" in source[i:j]:
                line_start = source.rfind("\n", i, j) + 1
            i = j
            prev_ident = ""
            continue
        col = i - line_start + 1
        if m := _IDENT.match(source, i):
            word = m.group(0)
            if word in TS_BOOL and prev_ident != ".":
                out.append(Mutation(file, line, col, i, "booleano", word, TS_BOOL[word]))
            i = m.end()
            prev_ident = word
            continue
        if m := _NUM.match(source, i):
            for r in _int_variants(m.group(0)):
                out.append(Mutation(file, line, col, i, "limite_numerico", m.group(0), r))
            i = m.end()
            prev_ident = ""
            continue
        op = next((o for o in _TS_OPS if source.startswith(o, i)), None)
        if op:
            if op in TS_LOGICAL:
                out.append(Mutation(file, line, col, i, "logico", op, TS_LOGICAL[op]))
            elif op in TS_COMPARATOR:
                spaced = (
                    i > 0
                    and source[i - 1] in " \t"
                    and source[i + len(op) : i + len(op) + 1] in (" ", "\t")
                )
                if op not in {"<", ">"} or spaced:
                    for r in TS_COMPARATOR[op]:
                        out.append(Mutation(file, line, col, i, "comparador", op, r))
            i += len(op)
            prev_ident = ""
            continue
        prev_ident = "." if ch == "." else ("" if not ch.isspace() else prev_ident)
        i += 1
    return out


def mutations_for(language: str, source: str, file: str) -> list[Mutation]:
    """``python`` usa o tokenizador; ``typescript`` e ``familia-c`` (Kotlin, Java, Dart,
    Go, C#...) usam o analisador léxico da família C; ``nenhuma`` não gera mutações."""
    if language == "python":
        return python_mutations(source, file)
    if language == "nenhuma":
        return []
    return typescript_mutations(source, file)
