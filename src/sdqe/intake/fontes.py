"""Registro explícito de fontes (REQ-05, SEM-007, SEM-012).

Regras (as que dependem da decisão HD-03 estão marcadas):

* Toda fonte usada pela análise está registrada com id, caminho, tipo, finalidade, autoridade e
  SHA-256. Fonte não registrada não é usada.
* Só arquivos dentro da raiz do projeto: URL, caminho fora da raiz, link simbólico ou arquivo
  inexistente são recusados (nenhuma busca externa).
* No máximo uma fonte ``define_comportamento`` (a especificação aprovada).
* Implementação só tem autoridade ``localizacao``: ajuda a achar interface e mecanismo de teste,
  nunca resultado esperado.
* Autoridade padrão é ``contexto`` (decisão humana de 04/12/2026 14:37 UTC: documento de
  projeto não resolve ambiguidade automaticamente). ``esclarece`` só vale se declarada pela
  pessoa e, até a decisão HD-03, não é usada pela análise.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SourceType = Literal[
    "functional_spec",
    "prd",
    "user_story",
    "api_spec",
    "gherkin",
    "manual_test_case",
    "test_plan",
    "process_checklist",
    "support_report",
    "hybrid",
    "unknown",
    "glossary",
    "app_context",
    "api_contract",
    "business_decisions",
    "implementation",
]
Authority = Literal["define_comportamento", "esclarece", "contexto", "localizacao"]


class SourceError(Exception):
    pass


class SourceDecl(BaseModel):
    """Fonte como a pessoa declara no ``sdqe.json`` (``sources[]``)."""

    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[A-Za-z0-9_.-]{1,64}$")
    path: str = Field(min_length=1)
    type: SourceType
    purpose: str = Field(min_length=1)
    authority: Authority = "contexto"


class Source(SourceDecl):
    sha256: str


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", text).strip()


def _resolve(root: Path, decl: SourceDecl) -> Path:
    if re.match(r"^[a-z][a-z0-9+.-]*://", decl.path, re.I):
        raise SourceError(f"fonte {decl.id}: URL não é aceita como fonte ({decl.path})")
    raw = Path(decl.path)
    if raw.is_absolute():
        raise SourceError(f"fonte {decl.id}: use caminho relativo à raiz do projeto")
    candidate = root / raw
    if candidate.is_symlink():
        raise SourceError(f"fonte {decl.id}: link simbólico não é lido ({decl.path})")
    resolved = candidate.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise SourceError(f"fonte {decl.id}: caminho fora do projeto ({decl.path})")
    if not resolved.is_file():
        raise SourceError(f"fonte {decl.id}: arquivo não encontrado ({decl.path})")
    return resolved


@dataclass(frozen=True)
class SourceRegistry:
    root: Path
    sources: tuple[Source, ...]

    def get(self, source_id: str) -> Source | None:
        return next((s for s in self.sources if s.id == source_id), None)

    def require(self, source_id: str) -> Source:
        src = self.get(source_id)
        if src is None:
            raise SourceError(f"fonte {source_id} não registrada: não pode ser usada")
        return src

    def can_define_expected(self, source_id: str) -> bool:
        src = self.get(source_id)
        return src is not None and src.authority == "define_comportamento"

    def can_clarify(self, source_id: str) -> bool:
        src = self.get(source_id)
        return src is not None and src.authority in {"define_comportamento", "esclarece"}

    def read(self, source_id: str) -> str:
        return (self.root / self.require(source_id).path).read_text("utf-8")

    def find_excerpt(self, source_id: str, excerpt: str) -> int | None:
        """Linha (1-based) onde o trecho aparece literalmente, com espaços normalizados."""
        src = self.get(source_id)
        if src is None or not _norm(excerpt):
            return None
        text = (self.root / src.path).read_text("utf-8")
        lines = text.splitlines()
        target = _norm(excerpt)
        for i in range(len(lines)):
            # O trecho pode atravessar quebras de linha: compara a partir de cada linha.
            if target in _norm(" ".join(lines[i:])) and target not in _norm(
                " ".join(lines[i + 1 :])
            ):
                return i + 1
        return None


def register_sources(root: Path, decls: list[SourceDecl]) -> SourceRegistry:
    seen: set[str] = set()
    defining = [d.id for d in decls if d.authority == "define_comportamento"]
    if len(defining) > 1:
        raise SourceError(
            "só uma fonte pode ter autoridade define_comportamento (a especificação aprovada): "
            + ", ".join(defining)
        )
    out: list[Source] = []
    for d in decls:
        if d.id in seen:
            raise SourceError(f"id de fonte repetido: {d.id}")
        seen.add(d.id)
        if d.type == "implementation" and d.authority != "localizacao":
            raise SourceError(
                f"fonte {d.id}: implementação só pode ter autoridade localizacao; "
                "ela nunca define resultado esperado"
            )
        path = _resolve(root, d)
        out.append(Source(**d.model_dump(), sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    return SourceRegistry(root=root, sources=tuple(out))
