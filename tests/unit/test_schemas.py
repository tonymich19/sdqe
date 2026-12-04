"""RNF08: os schemas publicados em docs/schemas correspondem aos contratos do código."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sdqe.contracts import (
    AnalysisReport,
    ClassificationApprovals,
    CoverageReport,
    ExecutionReport,
    GenerationReport,
    ImpactReport,
    ManualExecutionReport,
    MutationReport,
    PrdAnalysisReport,
    RunManifest,
)

DOCS = Path(__file__).resolve().parents[2] / "docs" / "schemas"


@pytest.mark.parametrize(
    ("name", "model"),
    [
        ("analysis", AnalysisReport),
        ("execution", ExecutionReport),
        ("coverage", CoverageReport),
        ("mutation", MutationReport),
        ("generation", GenerationReport),
        ("impact", ImpactReport),
        ("run", RunManifest),
        ("prd-analysis", PrdAnalysisReport),
        ("classification-approvals", ClassificationApprovals),
        ("manual-execution", ManualExecutionReport),
    ],
)
def test_schema_publicado_esta_atualizado(name: str, model: type) -> None:
    published = json.loads((DOCS / f"{name}.v1.schema.json").read_text(encoding="utf-8"))
    published.pop("$id")
    assert published == model.model_json_schema(), "rode scripts/exportar_schemas.py"


# N-06 (M1): todo artefato gravado pelo SDQE tem schema publicado.
NEW_SCHEMAS = [
    "test-quality",
    "spec-mutation",
    "testability",
    "human-records",
    "failure-reviews",
    "traceability",
    "test-approvals",
    "suite-approval",
    "indicators",
]


@pytest.mark.parametrize("name", NEW_SCHEMAS)
def test_n06_schemas_novos_publicados(name: str) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "exportar_schemas", DOCS.parents[1] / "scripts" / "exportar_schemas.py"
    )
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    published = json.loads((DOCS / f"{name}.v1.schema.json").read_text(encoding="utf-8"))
    assert published == mod.schema_for(name), "rode scripts/exportar_schemas.py"


def test_n06_todo_kind_gravado_tem_schema() -> None:
    kinds = {
        "analysis",
        "prd-analysis",
        "generation",
        "execution",
        "manual-execution",
        "coverage",
        "impact",
        "mutation",
        "spec-mutation",
        "test-quality",
        "testability",
        "human-records",
        "run",
    }
    for kind in kinds:
        assert (DOCS / f"{kind}.v1.schema.json").is_file(), kind
