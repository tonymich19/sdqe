"""Leitura determinística do PRD e das decisões vinculadas (etapas 1 e 2 do fluxo).

Formato (escolha de implementação, pedido do Tony em 04/12/2026):

* PRD: cada regra de negócio é um cabeçalho ``## RN-001 — Título`` seguido de texto livre
  (parágrafos, listas, critérios de aceite do produto). O resto do documento é contexto.
* Decisões vinculadas: cada resposta é um cabeçalho ``## DEC-001 — Título`` com campos
  ``- Pergunta: PQ-RN-001-01``, ``- Regra: RN-001``, ``- Responsável: nome``,
  ``- Data: 2026-12-04`` e ``- Resposta: texto``. ``Responsável`` e ``Resposta`` são
  obrigatórios. O SDQE só lê esse arquivo; quem escreve é o time, depois de confirmar com
  a pessoa responsável. Responder no próprio PRD (editando a regra) também vale.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field

from sdqe.contracts import PrdDecision, StepError

_RULE = re.compile(r"^##\s+(?P<id>RN-\d+)\s*(?:[—–-]+\s*(?P<title>.*))?$")
_DEC = re.compile(r"^##\s+(?P<id>DEC-\d+)\s*(?:[—–-]+\s*(?P<title>.*))?$")
_H1_H2 = re.compile(r"^#{1,2}\s")
_FIELD = re.compile(r"^\s*[-*]\s*(?P<key>[^:]+):\s*(?P<value>.*)$")
_QID = re.compile(r"\bPQ-RN-\d+-\d+\b")
_RID = re.compile(r"\bRN-\d+\b")
_QUOTE = re.compile(r"^(?:>\s?)+")


@dataclass
class PrdRule:
    id: str
    title: str
    line: int
    lines: list[tuple[int, str]] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(t for _, t in self.lines).strip()

    @property
    def sha256(self) -> str:
        return hashlib.sha256(f"{self.title}\n{self.text}".encode()).hexdigest()

    def locate(self, excerpt: str) -> int | None:
        """Linha onde o trecho citado começa, ou None se ele não estiver na regra."""
        needle = normalize(excerpt)
        if not needle:
            return None
        if needle in normalize(self.title):
            return self.line
        joined = ""
        starts: list[tuple[int, int]] = []
        for lineno, text in self.lines:
            starts.append((len(joined), lineno))
            joined += normalize(text) + " "
        pos = joined.find(needle)
        if pos < 0:
            return None
        return max(ln for off, ln in starts if off <= pos)


@dataclass(frozen=True)
class PrdDocument:
    path: str
    sha256: str
    rules: tuple[PrdRule, ...]

    def rule(self, rule_id: str) -> PrdRule | None:
        return next((r for r in self.rules if r.id == rule_id), None)


_TYPO = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "–": "-", "—": "-"})


def normalize(text: str) -> str:
    """Forma usada para conferir trechos literais: aspas e travessões tipográficos contam
    como os simples, para a cópia de um trecho não falhar só pela tipografia."""
    text = unicodedata.normalize("NFC", text).replace("**", "").replace("`", "")
    text = text.translate(_TYPO)
    return re.sub(r"\s+", " ", text).strip().lower()


def parse_prd(text: str, path: str) -> PrdDocument:
    rules: list[PrdRule] = []
    current: PrdRule | None = None
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if m := _RULE.match(raw.rstrip()):
            current = PrdRule(m["id"], (m["title"] or "").strip(), lineno)
            rules.append(current)
            continue
        if _H1_H2.match(raw):
            current = None
            continue
        if current is not None and raw.strip():
            # Citações Markdown ("> nota do PO") fazem parte da regra; o marcador não.
            text = _QUOTE.sub("", raw.strip())
            if text:
                current.lines.append((lineno, text))
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return PrdDocument(path=path, sha256=sha, rules=tuple(rules))


_KEYS = {
    "pergunta": "question",
    "regra": "rule",
    "versao": "version",
    "versao da pergunta": "version",
    "responsavel": "owner",
    "data": "date",
    "resposta": "answer",
}


def _key(raw: str) -> str | None:
    k = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode().strip().lower()
    return _KEYS.get(k)


def parse_decisions(text: str) -> tuple[list[PrdDecision], list[StepError]]:
    blocks: list[tuple[str, int, dict[str, str]]] = []
    current: dict[str, str] | None = None
    last_key: str | None = None
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if m := _DEC.match(raw.rstrip()):
            current = {}
            blocks.append((m["id"], lineno, current))
            last_key = None
            continue
        if _H1_H2.match(raw):
            current = None
            continue
        if current is None:
            continue
        if (fm := _FIELD.match(raw)) and (key := _key(fm["key"])):
            current[key] = fm["value"].strip()
            last_key = key
        elif raw.startswith((" ", "\t")) and raw.strip() and last_key:
            current[last_key] = f"{current[last_key]} {raw.strip()}".strip()
    decisions: list[PrdDecision] = []
    errors: list[StepError] = []
    for dec_id, line, f in blocks:
        q = _QID.search(f.get("question", ""))
        r = _RID.search(f.get("rule", "")) or (_RID.search(q.group(0)) if q else None)
        missing = [k for k in ("owner", "answer") if not f.get(k)]
        if missing or not (q or r):
            errors.append(
                StepError(
                    step="prd",
                    code="decisao_incompleta",
                    message=f"{dec_id} (linha {line}) ignorada: falta "
                    + ", ".join({"owner": "Responsável", "answer": "Resposta"}[k] for k in missing)
                    + ("" if q or r else ("; " if missing else "") + "Pergunta ou Regra"),
                )
            )
            continue
        decisions.append(
            PrdDecision(
                id=dec_id,
                question_id=q.group(0) if q else None,
                rule_id=r.group(0) if r else None,
                question_version=(f.get("version") or "").strip().lower() or None,
                owner=f["owner"],
                answer=f["answer"],
                date=f.get("date") or None,
                line=line,
            )
        )
    return decisions, errors
