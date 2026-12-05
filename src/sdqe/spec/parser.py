"""Leitura determinística do formato Markdown aprovado em 03/12/2026.

Formato reconhecido (decisão redefinida): ``## RF-001 — Título`` ou ``## RNF-001 — Título``,
seções ``### Descrição`` e ``### Critérios de aceite`` e itens ``- CA-001: texto``.
A seção opcional ``### Origem no PRD`` lista as regras do PRD (``- RN-001``) que a parte
da spec implementa; ela liga a spec ao PRD para a comparação da etapa 4.

Tolerâncias (escolha de implementação): travessão, meia-risca ou hífen entre ID e
título; acentos opcionais nos nomes das seções; ``*`` como marcador de lista.
Blocos de código cercados (```) dentro da Descrição entram na descrição; nas demais
seções são ignorados, e cabeçalhos dentro deles nunca abrem requisito.
Problemas estruturais não interrompem a leitura: viram :class:`ParseIssue` para o
Agente 1 transformar em alertas.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from sdqe.contracts.spec import AcceptanceCriterion, Requirement, SpecDocument

_REQ = re.compile(r"^##\s+(?P<id>(?:RF|RNF)-\d+)\s*(?:[—–-]+\s*(?P<title>.*))?$")
_H2 = re.compile(r"^##\s+(?P<text>.+)$")
_H3 = re.compile(r"^###\s+(?P<text>.+)$")
_ITEM = re.compile(r"^\s*[-*]\s+(?P<body>.+)$")
_CA = re.compile(r"^(?P<id>CA-\d+)\s*(?P<mark>\[[^\]]*\])?\s*[:—–-]\s*(?P<text>.*)$")
# Marcador de não aplicabilidade aceito entre o ID e o separador (DEF-GOLDEN-001). Outros
# colchetes nessa posição continuam fora do padrão.
_MARK = re.compile(r"^\[\s*(n[ãa]o\s+aplic[áa]vel|cancelado)\b", re.IGNORECASE)
_CA_LIKE = re.compile(r"^\s*CA[-_ ]?\d*", re.I)
_FENCE = re.compile(r"^\s*(```|~~~)")
_RN = re.compile(r"\bRN-\d+\b")


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip().lower()


@dataclass(frozen=True)
class ParseIssue:
    code: str
    message: str
    line: int
    requirement_id: str | None = None
    criterion_id: str | None = None


@dataclass
class _ReqDraft:
    id: str
    title: str
    line: int
    description: list[str]
    criteria: list[AcceptanceCriterion]
    has_desc: bool = False
    has_crit: bool = False
    prd_rules: list[str] | None = None


@dataclass(frozen=True)
class ParseResult:
    document: SpecDocument
    issues: tuple[ParseIssue, ...]
    text: str = ""  # texto lido, para achados por linha (0.2.0: instrução no documento)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_file(path: Path) -> ParseResult:
    return parse_text(path.read_text(encoding="utf-8"), str(path))


def parse_text(text: str, path: str = "<memoria>") -> ParseResult:  # noqa: PLR0915
    issues: list[ParseIssue] = []
    drafts: list[_ReqDraft] = []
    current: _ReqDraft | None = None
    section: str | None = None
    in_fence = False
    last_criterion: AcceptanceCriterion | None = None

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        if _FENCE.match(line) or in_fence:
            if _FENCE.match(line):
                in_fence = not in_fence
            # Blocos de código na Descrição (algoritmos, tabelas, listas de arquivos) fazem
            # parte da regra e seguem para a análise; em outras seções continuam ignorados.
            if current is not None and section == "desc" and line.strip():
                current.description.append(line.strip())
            continue
        if m := _REQ.match(line):
            current = _ReqDraft(m["id"], (m["title"] or "").strip(), lineno, [], [])
            drafts.append(current)
            section = None
            last_criterion = None
            if not current.title:
                issues.append(
                    ParseIssue("REQ_SEM_TITULO", "Requisito sem título.", lineno, current.id)
                )
            continue
        if m := _H2.match(line):
            if re.match(r"^(RF|RNF)", m["text"].strip(), re.I):
                issues.append(
                    ParseIssue(
                        "REQ_ID_FORA_DO_PADRAO",
                        f"Cabeçalho '{m['text'].strip()}' parece requisito, mas não segue "
                        "o padrão 'RF-000 — Título' ou 'RNF-000 — Título'.",
                        lineno,
                    )
                )
            current = None
            section = None
            continue
        if current is None:
            continue
        if m := _H3.match(line):
            name = _norm(m["text"])
            if name.startswith("descricao"):
                section = "desc"
                current.has_desc = True
            elif name.startswith(("criterios de aceit", "criterio de aceit")):  # aceite/aceitação
                section = "crit"
                current.has_crit = True
            elif name.startswith("origem"):
                section = "origem"
                current.prd_rules = current.prd_rules or []
            else:
                section = None
                issues.append(
                    ParseIssue(
                        "SECAO_DESCONHECIDA",
                        f"Seção '{m['text'].strip()}' não faz parte do modelo e foi ignorada.",
                        lineno,
                        current.id,
                    )
                )
            last_criterion = None
            continue
        if section == "desc":
            if line.strip():
                current.description.append(line.strip())
            continue
        if section == "origem":
            origins = current.prd_rules if current.prd_rules is not None else []
            for rid in _RN.findall(line):
                if rid not in origins:
                    origins.append(rid)
            current.prd_rules = origins
            continue
        if section == "crit":
            if m := _ITEM.match(line):
                body = m["body"].strip()
                cm = _CA.match(body)
                if cm and cm["mark"] and not _MARK.match(cm["mark"]):
                    cm = None
                if cm:
                    # O marcador fica no texto, como na forma "CA-001: [não aplicável: …]":
                    # origem textual preservada e mesma leitura de motivo (REQ-14).
                    ca_text = cm["text"].strip()
                    if cm["mark"]:
                        ca_text = f"{cm['mark']} {ca_text}"
                    last_criterion = AcceptanceCriterion(id=cm["id"], text=ca_text, line=lineno)
                    current.criteria.append(last_criterion)
                else:
                    last_criterion = None
                    code = (
                        "CA_ID_FORA_DO_PADRAO" if _CA_LIKE.match(body) else "CA_SEM_IDENTIFICADOR"
                    )
                    issues.append(
                        ParseIssue(
                            code,
                            "Critério de aceite sem identificador no formato 'CA-000: texto'; "
                            "ele não pode ser ligado a testes.",
                            lineno,
                            current.id,
                        )
                    )
            elif line.strip() and last_criterion is not None and raw.startswith((" ", "\t")):
                # Continuação de um critério em várias linhas.
                idx = current.criteria.index(last_criterion)
                last_criterion = last_criterion.model_copy(
                    update={"text": f"{last_criterion.text} {line.strip()}"}
                )
                current.criteria[idx] = last_criterion

    requirements = tuple(
        Requirement(
            id=d.id,
            kind="funcional" if d.id.startswith("RF-") else "nao_funcional",
            title=d.title,
            description=" ".join(d.description),
            criteria=tuple(d.criteria),
            line=d.line,
            has_description_section=d.has_desc,
            has_criteria_section=d.has_crit,
            prd_rules=tuple(d.prd_rules or ()),
        )
        for d in drafts
    )
    doc = SpecDocument(path=path, sha256=sha256_text(text), requirements=requirements)
    return ParseResult(doc, tuple(issues), text)
