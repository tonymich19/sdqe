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
