"""Tabela campo -> fonte do detalhe dos itens (indicators 1.1, M4.0: RF-011 a RF-017).

A mesma tabela serve ao cálculo e ao ``--verificar``: cada campo de ``detail`` é a projeção de
um campo do objeto de origem do seu papel (``role``), e cada papel tem a própria evidência
(artefato e ponteiro). O detalhe nunca depende da posição das evidências do item.

Projeção: ``None`` copia o valor; um dict ``{chave: subprojeção}`` copia só essas chaves (num
objeto, ou em cada objeto de uma lista), na ordem da tabela. Uma chave que não existe no objeto
de origem não é inventada: o campo fica ausente e entra em ``unavailable_fields``.
"""

from __future__ import annotations

import re
from typing import Any

Proj = dict[str, Any] | None

ABSENT: Any = object()
STATUS_KEYS: dict[str | None, str] = {
    "Killed": "killed",
    "Survived": "survived",
    "Invalid": "invalid",
    "Equivalent": "equivalent",
    "Indeterminado": "indeterminate",
    "Não medido": "not_measured",
    None: "unclassified",
}
EXCERPT_MAX = 500

_INPUTS = {
    k: None
    for k in (
        "spec_path",
        "spec_sha256",
        "app_sha256",
        "tests_sha256",
        "git_commit",
        "prd_sha256",
        "label",
        "config_sha256",
        "approvals_sha256",
        "test_approvals_sha256",
        "suite_approval_sha256",
        "manual_results_sha256",
        "failure_reviews_sha256",
        "equivalences_sha256",
        "spec_equivalences_sha256",
        "traceability_sha256",
        "spec_mutants_sha256",
        "prd_decisions_sha256",
    )
}


def _keys(*names: str) -> dict[str, Any]:
    return dict.fromkeys(names)


_CRITERION_ROLES: dict[str, list[tuple[str, tuple[str, ...], Proj]]] = {
    "requisito": [
        ("requirement_id", ("requirement_id",), None),
        ("requirement_title", ("title",), None),
    ],
    "criterio": [
        ("text", ("text",), None),
        ("status", ("status",), None),
        ("kind", ("kind",), None),
        ("open_parts", ("open_parts",), None),
        ("note", ("note",), None),
        ("extent", ("extent",), None),
        ("maturity", ("maturity",), None),
        ("exception", ("exception",), None),
        ("tests", ("tests",), _keys("test_id", "name", "file", "outcome")),
        (
            "manual_result",
            ("manual_result",),
            _keys("status", "path", "observed", "executed_by", "executed_at"),
        ),
    ],
}

# type -> papel -> [(campo, caminho no objeto de origem, projeção)]
FIELDS: dict[str, dict[str, list[tuple[str, tuple[str, ...], Proj]]]] = {
    "alerta": {
        "alerta": [
            ("code", ("code",), None),
            ("source", ("source",), None),
            ("message", ("message",), None),
            ("requirement_id", ("location", "requirement_id"), None),
            ("criterion_id", ("location", "criterion_id"), None),
            ("line", ("location", "line"), None),
            ("suggestion", ("suggestion",), None),
            ("term", ("term",), None),
            (
                "reclassification",
                ("severity_reclassification",),
                _keys("original", "to", "by", "on", "origin", "confirmed_by"),
            ),
        ]
    },
    "problema": {
        "problema": [
            ("code", ("code",), None),
            ("criterion_id", ("criterion_id",), None),
            ("obligation_id", ("obligation_id",), None),
            ("message", ("message",), None),
        ]
    },
    "criterio": _CRITERION_ROLES,
    "criterio_conformidade": _CRITERION_ROLES,
    "teste": {
        "resultado": [
            ("name", ("name",), None),
            ("file", ("file",), None),
            ("outcome", ("outcome",), None),
            ("message", ("message",), None),
            ("duration_s", ("duration_s",), None),
            ("criterion_ids", ("criterion_ids",), None),
        ],
        "qualidade": [
            (
                "quality",
                (),
                {"level": None, "defects": _keys("code", "detail"), "detects_violation": None},
            )
        ],
    },
    "mutante_codigo": {
        "mutante": [
            ("operator", ("family",), None),
            ("file", ("file",), None),
            ("line", ("line",), None),
            ("column", ("column",), None),
            ("original", ("original",), None),
            ("replacement", ("replacement",), None),
            ("killing_tests", ("killing_tests",), None),
            ("equivalence_justification", ("equivalence_justification",), None),
            ("duration_s", ("duration_s",), None),
        ]
    },
    "mutante_spec": {
        "mutante": [
            ("requirement_id", ("mutant", "requirement_id"), None),
            ("criterion_id", ("mutant", "criterion_id"), None),
            ("operator", ("mutant", "operator"), None),
            ("original_text", ("mutant", "original_text"), None),
            ("mutated_text", ("mutant", "mutated_text"), None),
            ("rationale", ("mutant", "rationale"), None),
            ("invalid_reason", ("invalid_reason",), None),
            ("relevant_tests", ("relevant_tests",), None),
            ("killing_tests", ("killing_tests",), None),
            ("needs_human_review", ("needs_human_review",), None),
            ("equivalence_justification", ("equivalence_justification",), None),
            ("ai_equivalence_claim", ("ai_equivalence_claim",), None),
            ("implementation_origin", ("implementation_origin",), None),
        ]
    },
    "impacto": {
        "impacto": [
            ("previous", ("previous",), _INPUTS),
            ("current", ("current",), _INPUTS),
            ("requirements", ("requirements",), None),
            ("criteria", ("criteria",), None),
            ("tests_to_review", ("tests_to_review",), None),
            ("unchanged", ("unchanged",), None),
            ("prd_rules_changed", ("prd_rules_changed",), None),
            ("criteria_to_revalidate", ("criteria_to_revalidate",), None),
        ]
    },
    "contexto_gate": {
        "manifest": [("risk_gate", ("risk_gate",), None)],
        "cobertura": [("exceptions", ("exception_criteria",), None)],
    },
}

# Listas de entradas (registros humanos): cada entrada tem a própria evidência e used_for_state.
ENTRIES: dict[str, dict[str, Proj]] = {
    "criterio_conformidade": {
        "traceability": _keys(
            "test", "criteria", "coverage", "origin", "author", "valid", "invalid_reasons"
        ),
        "failure_reviews": _keys(
            "item",
            "kind",
            "confirmed_origin",
            "reviewed_by",
            "reviewed_at",
            "valid",
            "invalid_reasons",
        ),
    }
}
META = frozenset({"type", "sources", "unavailable_fields"})


def resolve(data: Any, pointer: str) -> Any:
    """Valor apontado por um JSON Pointer (RFC 6901) ou ``ABSENT``."""
    if pointer == "":
        return data
    if not pointer.startswith("/"):
        return ABSENT
    node = data
    for raw in pointer[1:].split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            return ABSENT
    return node


def get_path(obj: Any, path: tuple[str, ...]) -> Any:
    node = obj
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return ABSENT
        node = node[key]
    return node


def project(value: Any, proj: Proj) -> Any:
    if proj is None or value is None:
        return value
    if isinstance(value, list):
        return [project(v, proj) for v in value]
    if isinstance(value, dict):
        return {k: project(value[k], sub) for k, sub in proj.items() if k in value}
    return value


def build(
    dtype: str, sources: dict[str, tuple[str, Any] | None], **entries: list[dict[str, Any]] | None
) -> dict[str, Any]:
    """Detalhe de ``dtype``: ``sources`` dá, por papel, (id da evidência, objeto de origem) ou
    None quando o papel não tem fonte; ``entries`` dá as listas de entradas já montadas (None =
    indisponível)."""
    out: dict[str, Any] = {"type": dtype, "sources": [], "unavailable_fields": []}
    for role, fields in FIELDS[dtype].items():
        src = sources.get(role)
        copied: list[str] = []
        for name, path, proj in fields:
            value = ABSENT if src is None else get_path(src[1], path)
            if value is ABSENT:
                out["unavailable_fields"].append(name)
            else:
                out[name] = project(value, proj)
                copied.append(name)
        if src is not None:
            out["sources"].append({"role": role, "evidence": [src[0]], "fields": copied})
    for name in ENTRIES.get(dtype, {}):
        value = entries.get(name)
        if value is None:
            out["unavailable_fields"].append(name)
        else:
            out[name] = value
    return out


def entry(eid: str, obj: dict[str, Any], dtype: str, name: str, used: bool) -> dict[str, Any]:
    return {"evidence": [eid], "used_for_state": used, **project(obj, ENTRIES[dtype][name])}


# ------------------------------------------------------------------ trechos (excerpt)

_EXCERPTS: list[tuple[str, re.Pattern[str], tuple[str, ...]]] = [
    ("coverage", re.compile(r"^/requirements/\d+/criteria/\d+$"), ("text",)),
    ("execution", re.compile(r"^/results/\d+$"), ("message",)),
    ("mutation", re.compile(r"^/mutants/\d+$"), ("original",)),
    ("spec_mutation", re.compile(r"^/mutants/\d+$"), ("mutant", "original_text")),
]


def excerpt_path(kind: str, pointer: str) -> tuple[str, ...] | None:
    for k, pattern, path in _EXCERPTS:
        if k == kind and pattern.match(pointer):
            return path
    return None


def excerpt_for(kind: str, pointed: Any, pointer: str) -> str | None:
    path = excerpt_path(kind, pointer)
    if path is None or pointed is ABSENT:
        return None
    value = get_path(pointed, path)
    if not isinstance(value, str):
        return None
    return value if len(value) <= EXCERPT_MAX else value[:EXCERPT_MAX] + "…"
