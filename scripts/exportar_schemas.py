"""Exporta os JSON Schemas dos contratos v1.0 para docs/schemas/ (RNF08)."""

from __future__ import annotations

import json
from pathlib import Path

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
from sdqe.project import ProjectConfig

OUT = Path(__file__).resolve().parent.parent / "docs" / "schemas"
MODELS = {
    "run": RunManifest,
    "prd-analysis": PrdAnalysisReport,
    "classification-approvals": ClassificationApprovals,
    "manual-execution": ManualExecutionReport,
    "analysis": AnalysisReport,
    "generation": GenerationReport,
    "execution": ExecutionReport,
    "coverage": CoverageReport,
    "impact": ImpactReport,
    "mutation": MutationReport,
    "sdqe-config": ProjectConfig,
}

OUT.mkdir(parents=True, exist_ok=True)
for name, model in MODELS.items():
    schema = model.model_json_schema()
    schema["$id"] = f"sdqe/{name}/1.0"
    (OUT / f"{name}.v1.schema.json").write_text(
        json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(OUT / f"{name}.v1.schema.json")
