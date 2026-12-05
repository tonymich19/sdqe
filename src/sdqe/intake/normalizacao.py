"""Normalização sem perda semântica (REQ-04, SEM-016, SEM-017).

Cada elemento extraído guarda a fonte, as linhas e o texto original literal (``text``: as
linhas inteiras; ``excerpt``: o trecho exato dentro delas). Escolhas de implementação:

* RF/CA continua lido pelo parser da 0.1.3, sem mudança: o ``SpecDocument`` é o mesmo.
* Gherkin: ``Background`` ligado a cada cenário (``links``), passos na ordem, tabelas inteiras
  (inclusive ``Examples``). Só ``Then`` (e ``And``/``But`` que o continuam) vira critério.
* Caso de teste manual: tabela com colunas de passo e de resultado esperado; cada célula de
  resultado esperado vira critério.
* Prosa nunca vira critério. Tipos sem normalização dedicada não geram critérios e a limitação
  fica registrada.
* Sinais de perda na conversão viram ``conversao_suspeita``, separados dos problemas da spec.
  O SDQE não reconstrói o que se perdeu.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from sdqe.contracts import AcceptanceCriterion, Requirement, SpecDocument
from sdqe.contracts.spec import ExampleRow
from sdqe.spec.parser import ParseResult, parse_text, sha256_text

ElementKind = Literal[
    "acceptance_criterion",
    "background",
    "scenario",
    "step",
    "table",
]


@dataclass(frozen=True)
class Element:
    id: str
    kind: ElementKind
    source_id: str
    line_start: int
    line_end: int
    text: str
    excerpt: str
    parent: str | None = None
    ref: str | None = None  # ID do critério no formato RF/CA
    links: tuple[str, ...] = ()


@dataclass(frozen=True)
class SuspectedLoss:
    line: int
    reason: str
    excerpt: str
    code: str = "conversao_suspeita"


@dataclass
class Normalized:
    source_id: str
    doc_type: str
    elements: list[Element] = field(default_factory=list)
    suspected_losses: list[SuspectedLoss] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    document: SpecDocument | None = None


_I = re.IGNORECASE
_TABLE_REF = re.compile(
    r"\b(tabela (acima|abaixo|a seguir)|conforme a tabela|ver (a )?tabela|veja a tabela|"
    r"table (above|below)|see (the )?table)\b",
    _I,
)
_DEF_REF = re.compile(
    r"\b(definid[oa]s? (acima|abaixo)|conforme definid|ver (a )?defini|"
    r"as defined (above|below)|see (the )?definition)",
    _I,
)
_DEF_HEADING = re.compile(r"^#{1,6}\s*(defini|glossário|glossario|definitions|glossary)", _I)
_FEATURE = re.compile(r"^\s*(Feature|Funcionalidade|Característica):", _I)
_BACKGROUND = re.compile(r"^\s*(Background|Contexto|Cenário de Fundo):", _I)
_SCENARIO = re.compile(r"^\s*(Scenario Outline|Scenario|Esquema do Cenário|Cenário|Exemplo):", _I)
_OUTLINE = re.compile(r"^\s*(Scenario Outline|Esquema do Cenário):", _I)
_EXAMPLES = re.compile(r"^\s*(Examples|Exemplos):", _I)
_STEP = re.compile(r"^\s*(Given|When|Then|And|But|Dado|Dada|Quando|Então|Entao|E|Mas)\s", _I)
_TABLE_ROW = re.compile(r"^\s*\|")
_PLACEHOLDER = re.compile(r"<[^<>\s]+>")
_KEYWORD_ROLE = {
    "given": "given",
    "dado": "given",
    "dada": "given",
    "when": "when",
    "quando": "when",
    "then": "then",
    "então": "then",
    "entao": "then",
}
_CONTINUATION = {"and", "but", "e", "mas"}
_CONT_LINE = re.compile(r"^\s+\S")
_MIN_EXAMPLE_ROWS = 2


def _eid(source_id: str, kind: str, line: int) -> str:
    return f"{source_id}:{kind}:{line}"


def _block_end(lines: list[str], start: int, stop: int) -> int:
    """Última linha não vazia (1-based) entre ``start`` e ``stop`` (exclusivo, 1-based)."""
    end = start
    for n in range(start, stop):
        if lines[n - 1].strip():
            end = n
    return end


def _generic_losses(lines: list[str], has_table: bool) -> list[SuspectedLoss]:
    out: list[SuspectedLoss] = []
    has_definitions = any(_DEF_HEADING.match(ln) for ln in lines)
    for n, ln in enumerate(lines, 1):
        if not has_table and _TABLE_REF.search(ln):
            out.append(SuspectedLoss(n, "cita uma tabela que não está no documento", ln))
        if not has_definitions and _DEF_REF.search(ln):
            out.append(SuspectedLoss(n, "cita uma definição que não está no documento", ln))
    return out


def lost_reference(fragment: str, full_text: str) -> str | None:
    """Motivo, se o trecho cita tabela ou definição interna que o documento não tem (RC-07)."""
    lines = full_text.splitlines()
    has_table = any(_TABLE_ROW.match(ln) for ln in lines)
    losses = _generic_losses([fragment], has_table)
    if not losses:
        return None
    if "definição" in losses[0].reason and any(_DEF_HEADING.match(ln) for ln in lines):
        return None
    return losses[0].reason


def _rf_ca(text: str, lines: list[str], source_id: str, path: str, out: Normalized) -> None:
    doc = parse_text(text, path).document
    out.document = doc
    for _, crit in doc.all_criteria():
        end = crit.line
        while end < len(lines) and _CONT_LINE.match(lines[end]) and lines[end].strip():
            end += 1  # linhas de continuação do mesmo item
        out.elements.append(
            Element(
                id=_eid(source_id, "acceptance_criterion", crit.line),
                kind="acceptance_criterion",
                source_id=source_id,
                line_start=crit.line,
                line_end=end,
                text="\n".join(lines[crit.line - 1 : end]),
                excerpt=lines[crit.line - 1].strip(),
                ref=crit.id,
            )
        )


@dataclass
class _Container:
    element_index: int
    kind: Literal["background", "scenario"]
    line: int
    outline: bool = False
    roles: set[str] = field(default_factory=set)
    has_placeholder: bool = False
    example_rows: int | None = None  # None: sem Examples
    in_examples: bool = False


def _close_containers(lines: list[str], containers: list[_Container], out: Normalized) -> None:
    """Fecha o intervalo de linhas de cada cenário/background e confere sinais de perda."""
    for i, c in enumerate(containers):
        stop = containers[i + 1].line if i + 1 < len(containers) else len(lines) + 1
        el = out.elements[c.element_index]
        end = _block_end(lines, c.line, stop)
        out.elements[c.element_index] = Element(
            **{**el.__dict__, "line_end": end, "text": "\n".join(lines[c.line - 1 : end])}
        )
        if c.kind != "scenario":
            continue
        head = lines[c.line - 1]
        if "then" in c.roles and "when" not in c.roles:
            out.suspected_losses.append(
                SuspectedLoss(c.line, "cenário com Then sem nenhum When", head)
            )
        if (c.outline or c.has_placeholder) and c.example_rows is None:
            out.suspected_losses.append(
                SuspectedLoss(c.line, "Scenario Outline com parâmetros e sem Examples", head)
            )
        elif c.example_rows is not None and c.example_rows < _MIN_EXAMPLE_ROWS:
            out.suspected_losses.append(SuspectedLoss(c.line, "Examples sem linhas de dados", head))


def _gherkin(lines: list[str], source_id: str, out: Normalized) -> None:
    containers: list[_Container] = []
    background_id: str | None = None
    current: _Container | None = None
    last_role: str | None = None
    table_start: int | None = None

    def close_table(upto: int) -> None:
        nonlocal table_start
        if table_start is None:
            return
        parent = out.elements[current.element_index].id if current else None
        text = "\n".join(lines[table_start - 1 : upto])
        out.elements.append(
            Element(
                id=_eid(source_id, "table", table_start),
                kind="table",
                source_id=source_id,
                line_start=table_start,
                line_end=upto,
                text=text,
                excerpt=text,
                parent=parent,
            )
        )
        if current and current.in_examples:
            current.example_rows = upto - table_start + 1
        table_start = None

    for n, ln in enumerate(lines, 1):
        if table_start is not None and not _TABLE_ROW.match(ln):
            close_table(n - 1)
        if _BACKGROUND.match(ln) or _SCENARIO.match(ln):
            kind: Literal["background", "scenario"] = (
                "background" if _BACKGROUND.match(ln) else "scenario"
            )
            el = Element(
                id=_eid(source_id, kind, n),
                kind=kind,
                source_id=source_id,
                line_start=n,
                line_end=n,
                text=ln,
                excerpt=ln.strip(),
                links=(background_id,) if kind == "scenario" and background_id else (),
            )
            if kind == "background":
                background_id = el.id
            out.elements.append(el)
            current = _Container(len(out.elements) - 1, kind, n, outline=bool(_OUTLINE.match(ln)))
            containers.append(current)
            last_role = None
        elif _EXAMPLES.match(ln) and current:
            current.in_examples = True
            current.example_rows = 0
        elif _TABLE_ROW.match(ln):
            if table_start is None:
                table_start = n
        elif (m := _STEP.match(ln)) and current:
            word = m.group(1).lower()
            role = last_role if word in _CONTINUATION else _KEYWORD_ROLE[word]
            last_role = role
            if role:
                current.roles.add(role)
            current.has_placeholder |= bool(_PLACEHOLDER.search(ln))
            parent = out.elements[current.element_index].id
            out.elements.append(
                Element(
                    id=_eid(source_id, "step", n),
                    kind="step",
                    source_id=source_id,
                    line_start=n,
                    line_end=n,
                    text=ln,
                    excerpt=ln.strip(),
                    parent=parent,
                )
            )
            if role == "then" and current.kind == "scenario":
                out.elements.append(
                    Element(
                        id=_eid(source_id, "acceptance_criterion", n),
                        kind="acceptance_criterion",
                        source_id=source_id,
                        line_start=n,
                        line_end=n,
                        text=ln,
                        excerpt=ln.strip(),
                        parent=parent,
                    )
                )
    if table_start is not None:
        close_table(len(lines))
    _close_containers(lines, containers, out)
    if not any(_FEATURE.match(ln) for ln in lines):
        out.limitations.append("documento Gherkin sem 'Feature:'")


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def _manual(lines: list[str], source_id: str, out: Normalized) -> None:
    header = re.compile(r"\b(resultado esperado|expected result)\b", _I)
    for h, ln in enumerate(lines, 1):
        if not (_TABLE_ROW.match(ln) and header.search(ln)):
            continue
        cols = [c.lower() for c in _cells(ln)]
        col = next(i for i, c in enumerate(cols) if header.search(c))
        end = h
        while end < len(lines) and _TABLE_ROW.match(lines[end]):
            end += 1
        table_text = "\n".join(lines[h - 1 : end])
        out.elements.append(
            Element(
                id=_eid(source_id, "table", h),
                kind="table",
                source_id=source_id,
                line_start=h,
                line_end=end,
                text=table_text,
                excerpt=table_text,
            )
        )
        for n in range(h + 1, end + 1):
            row = lines[n - 1]
            cells = _cells(row)
            if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                continue  # linha separadora
            step = Element(
                id=_eid(source_id, "step", n),
                kind="step",
                source_id=source_id,
                line_start=n,
                line_end=n,
                text=row,
                excerpt=row.strip(),
                parent=_eid(source_id, "table", h),
            )
            out.elements.append(step)
            expected = cells[col] if col < len(cells) else ""
            if not expected:
                out.suspected_losses.append(
                    SuspectedLoss(n, "passo sem resultado esperado na tabela", row)
                )
                continue
            out.elements.append(
                Element(
                    id=_eid(source_id, "acceptance_criterion", n),
                    kind="acceptance_criterion",
                    source_id=source_id,
                    line_start=n,
                    line_end=n,
                    text=row,
                    excerpt=expected,
                    parent=step.id,
                )
            )
        return
    out.limitations.append("caso manual sem tabela com coluna de resultado esperado")


def normalize(text: str, doc_type: str, source_id: str, path: str = "<memoria>") -> Normalized:
    """Elementos rastreáveis de um documento, conforme o tipo efetivo (REQ-03)."""
    lines = text.splitlines()
    out = Normalized(source_id=source_id, doc_type=doc_type)
    if doc_type == "functional_spec":
        _rf_ca(text, lines, source_id, path, out)
    elif doc_type == "gherkin":
        _gherkin(lines, source_id, out)
    elif doc_type == "manual_test_case":
        _manual(lines, source_id, out)
    else:
        out.limitations.append(
            f"sem normalização dedicada para '{doc_type}' nesta versão: o documento não gera "
            "critérios de aceitação; revisão humana necessária"
        )
    has_table = any(_TABLE_ROW.match(ln) for ln in lines)
    out.suspected_losses = _generic_losses(lines, has_table) + out.suspected_losses
    return out


def _block_text(lines: list[str], start: int, end: int) -> str:
    return "\n".join(lines[start - 1 : end]).strip("\n")


_PLACEHOLDER_NAME = re.compile(r"<([^<>\s]+)>")


def _example_rows(lines: list[str], norm: Normalized, scenario_id: str) -> tuple[ExampleRow, ...]:
    """Linhas de dados das tabelas ``Examples`` do cenário, com a linha e os parâmetros.

    Tabela de dados de passo (sem ``Examples:`` antes) não entra. Linhas repetidas ficam: a
    deduplicação é decisão do motor, com registro (DEF-GHK-001).
    """
    out: list[ExampleRow] = []
    for t in norm.elements:
        if t.kind != "table" or t.parent != scenario_id:
            continue
        prev = next(
            (lines[n - 1] for n in range(t.line_start - 1, 0, -1) if lines[n - 1].strip()), ""
        )
        if not _EXAMPLES.match(prev):
            continue
        header = _cells(lines[t.line_start - 1])
        for n in range(t.line_start + 1, t.line_end + 1):
            cells = _cells(lines[n - 1])
            out.append(ExampleRow(line=n, values=dict(zip(header, cells, strict=False))))
    return tuple(out)


def _gherkin_view(text: str, norm: Normalized, path: str) -> SpecDocument:
    """Um requisito por cenário; cada ``Then`` é um critério com o passo literal (G2/RC: REQ-04).

    A descrição leva o ``Background`` e o bloco inteiro do cenário (passos, ``Scenario
    Outline`` e ``Examples``), sem reescrever nada: a análise vê o mesmo texto da pessoa.
    """
    lines = text.splitlines()
    by_id = {e.id: e for e in norm.elements}
    scenarios = [e for e in norm.elements if e.kind == "scenario"]
    starts = [e.line_start for e in norm.elements if e.kind in ("scenario", "background")]
    reqs: list[Requirement] = []
    n_ca = 0
    for i, sc in enumerate(scenarios, 1):
        nxt = min((s for s in starts if s > sc.line_start), default=len(lines) + 1)
        block = _block_text(lines, sc.line_start, nxt - 1)
        background = ""
        for link in sc.links:
            bg = by_id[link]
            bnext = min((s for s in starts if s > bg.line_start), default=len(lines) + 1)
            background = _block_text(lines, bg.line_start, bnext - 1) + "\n\n"
        crits: list[AcceptanceCriterion] = []
        rows = _example_rows(lines, norm, sc.id)
        for e in norm.elements:
            if e.kind == "acceptance_criterion" and e.parent == sc.id:
                n_ca += 1
                used = set(_PLACEHOLDER_NAME.findall(e.excerpt))
                crits.append(
                    AcceptanceCriterion(
                        id=f"CA-{n_ca:03d}",
                        text=e.excerpt,
                        line=e.line_start,
                        examples=rows if used & {k for r in rows for k in r.values} else (),
                    )
                )
        reqs.append(
            Requirement(
                id=f"RF-{i:03d}",
                kind="funcional",
                title=sc.excerpt,
                description=background + block,
                criteria=tuple(crits),
                line=sc.line_start,
            )
        )
    return SpecDocument(path=path, sha256=sha256_text(text), requirements=tuple(reqs))


def _manual_view(text: str, norm: Normalized, path: str) -> SpecDocument:
    """Um requisito por tabela de caso manual; cada resultado esperado é um critério."""
    lines = text.splitlines()
    title = next((ln.lstrip("# ").strip() for ln in lines if ln.startswith("#")), "Caso manual")
    reqs: list[Requirement] = []
    n_ca = 0
    tables = [e for e in norm.elements if e.kind == "table"]
    for i, t in enumerate(tables, 1):
        crits: list[AcceptanceCriterion] = []
        for e in norm.elements:
            if e.kind == "acceptance_criterion" and t.line_start < e.line_start <= t.line_end:
                n_ca += 1
                crits.append(
                    AcceptanceCriterion(id=f"CA-{n_ca:03d}", text=e.excerpt, line=e.line_start)
                )
        reqs.append(
            Requirement(
                id=f"RF-{i:03d}",
                kind="funcional",
                title=title,
                description=text.strip(),
                criteria=tuple(crits),
                line=t.line_start,
            )
        )
    return SpecDocument(path=path, sha256=sha256_text(text), requirements=tuple(reqs))


def parse_by_type(text: str, doc_type: str, path: str) -> ParseResult:
    """Documento como ``SpecDocument`` conforme o tipo efetivo.

    RF/CA e tipos sem normalização dedicada continuam pelo parser da 0.1.3 (o ``SpecDocument``
    é o mesmo de antes). Gherkin e caso de teste manual passam a gerar critérios pelos
    elementos normalizados, para a análise semântica rodar sobre eles (G2-028/029 eram
    ``nao_executado`` porque o parser de RF/CA não achava critério).
    """
    if doc_type not in ("gherkin", "manual_test_case"):
        return parse_text(text, path)
    norm = normalize(text, doc_type, "spec", path)
    view = _gherkin_view if doc_type == "gherkin" else _manual_view
    return ParseResult(view(text, norm, path), (), text)
