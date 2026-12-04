"""Classificação documental (REQ-03, SEM-008).

Escolhas de implementação (DEC registradas em ``docs/releases/0.2.0/DECISIONS.md``):

* A sugestão é determinística, por marcadores estruturais; a IA não classifica.
* O tipo declarado pela pessoa sempre prevalece. A sugestão e os marcadores ficam registrados,
  para mostrar quando a pessoa corrigiu a classificação.
* Mais de uma família de marcadores de tipos diferentes (ex.: história + critérios + checklist)
  sugere ``hybrid``; nenhum marcador sugere ``unknown``. A sugestão é um ponto de partida, não
  uma prova.
* Cada tipo tem um perfil de análise. Checklist de processo, plano de teste, relato de suporte e
  documento desconhecido não recebem verificações de comportamento funcional e nunca liberam
  geração de testes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal, get_args

DocumentType = Literal[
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
]
DOCUMENT_TYPES: tuple[str, ...] = get_args(DocumentType)


@dataclass(frozen=True)
class AnalysisProfile:
    functional_checks: bool  # resultado ausente, termo sem definição etc. por critério
    may_release: bool  # pode haver obrigação liberada para geração de testes
    per_section: bool = False  # híbrido: cada seção é classificada à parte


_FUNCTIONAL = AnalysisProfile(functional_checks=True, may_release=True)
_NON_FUNCTIONAL = AnalysisProfile(functional_checks=False, may_release=False)
PROFILES: dict[str, AnalysisProfile] = {
    "functional_spec": _FUNCTIONAL,
    "user_story": _FUNCTIONAL,
    "api_spec": _FUNCTIONAL,
    "gherkin": _FUNCTIONAL,
    "manual_test_case": _FUNCTIONAL,
    # O PRD é analisado pelo fluxo próprio (`sdqe prd`): perguntas antes da spec, sem testes.
    "prd": AnalysisProfile(functional_checks=True, may_release=False),
    "test_plan": _NON_FUNCTIONAL,
    "process_checklist": _NON_FUNCTIONAL,
    "support_report": _NON_FUNCTIONAL,
    "unknown": _NON_FUNCTIONAL,
    "hybrid": AnalysisProfile(functional_checks=True, may_release=True, per_section=True),
}

_M = re.MULTILINE | re.IGNORECASE
# (tipo, nome do marcador, expressão). A ordem não decide: todos os marcadores são coletados.
_MARKERS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("functional_spec", "cabecalho_rf", re.compile(r"^#{1,6}\s*RF-?\d+", _M)),
    ("functional_spec", "criterio_ca", re.compile(r"^\s*[-*]?\s*\**CA-\d+", _M)),
    ("gherkin", "feature", re.compile(r"^\s*(Feature|Funcionalidade|Característica):", _M)),
    ("gherkin", "scenario", re.compile(r"^\s*(Scenario|Cenário|Scenario Outline):", _M)),
    ("api_spec", "openapi", re.compile(r"^\s*[\"']?(openapi|swagger)[\"']?\s*:", _M)),
    (
        "manual_test_case",
        "tabela_passo_resultado",
        re.compile(r"^\|.*\b(passo|step)\b.*\b(resultado esperado|expected result)\b.*\|", _M),
    ),
    ("process_checklist", "caixa_de_selecao", re.compile(r"^\s*[-*]\s*\[[ xX]\]\s+\S", _M)),
    (
        "user_story",
        "como_quero",
        re.compile(r"\b(como|as an?)\b[^.\n]{1,80}\b(quero|eu quero|I want)\b", _M),
    ),
    ("test_plan", "plano_de_teste", re.compile(r"^#{1,6}.*\b(plano de teste|test plan)\b", _M)),
    ("prd", "prd", re.compile(r"^#{1,6}.*\b(PRD|product requirements?)\b", _M)),
    ("prd", "regra_rn", re.compile(r"^\s*[-*]?\s*\**RN-\d+", _M)),
    (
        "support_report",
        "relato_de_suporte",
        re.compile(r"\b(passos para reproduzir|steps to reproduce|chamado|incidente)\b", _M),
    ),
)
_MIN_CHECKBOXES = 2


@dataclass(frozen=True)
class Classification:
    effective: str
    suggested: str
    declared: str | None
    markers: list[str]

    @property
    def corrected_by_person(self) -> bool:
        return self.declared is not None


def profile(doc_type: str) -> AnalysisProfile:
    if doc_type not in PROFILES:
        raise ValueError(f"tipo de documento desconhecido: {doc_type!r}")
    return PROFILES[doc_type]


def suggest_type(text: str) -> tuple[str, list[str]]:
    """Tipo sugerido e os marcadores encontrados (``tipo:marcador``)."""
    found: dict[str, list[str]] = {}
    for doc_type, name, pattern in _MARKERS:
        hits = pattern.findall(text)
        if not hits:
            continue
        if name == "caixa_de_selecao" and len(hits) < _MIN_CHECKBOXES:
            continue
        found.setdefault(doc_type, []).append(name)
    markers = [f"{t}:{m}" for t, names in found.items() for m in names]
    families = set(found)
    # O plano de teste costuma citar casos e o PRD costuma citar critérios: não é híbrido.
    if "test_plan" in families:
        families = {"test_plan"}
    # Spec com estrutura RF + CA completa é spec funcional, mesmo citando o PRD de origem
    # ("Origem no PRD", RN-xxx): a citação é rastreabilidade. PRD que só cita critérios
    # (sem cabeçalhos RF) continua PRD.
    if "prd" in families and families - {"prd"} <= {"functional_spec"}:
        rf_ca = {"cabecalho_rf", "criterio_ca"} <= set(found.get("functional_spec", []))
        families = {"functional_spec"} if rf_ca else {"prd"}
    if not families:
        return "unknown", []
    if len(families) == 1:
        return next(iter(families)), markers
    return "hybrid", markers


def classify(text: str, declared: str | None = None) -> Classification:
    """Classificação com o tipo declarado pela pessoa prevalecendo sobre a sugestão."""
    if declared is not None and declared not in PROFILES:
        raise ValueError(
            f"tipo de documento inválido: {declared!r}; use um de: {', '.join(DOCUMENT_TYPES)}"
        )
    suggested, markers = suggest_type(text)
    return Classification(
        effective=declared or suggested,
        suggested=suggested,
        declared=declared,
        markers=markers,
    )
