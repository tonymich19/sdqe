"""Exporta os JSON Schemas dos contratos para docs/schemas/ (RNF08, N-06 do M1).

``schema_for(nome)`` devolve o schema publicado de um contrato; o teste
``tests/unit/test_schemas.py`` compara o que está em docs/schemas com essa função.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from sdqe.agents.testability import TestabilityReport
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
from sdqe.contracts.indicators import indicators_json_schema
from sdqe.contracts.reviews import FailureReviewsFile, HumanRecordsReport
from sdqe.contracts.spec_mutation import SpecMutationReport, SuiteApproval, TraceabilityFile
from sdqe.contracts.test_quality import TestApprovalsFile, TestQualityReport
from sdqe.project import ProjectConfig
from sdqe.test_spec import TestSpecApprovals, TestSpecDocument, TestSpecRunReport
from sdqe.test_spec.recomendacoes import RecommendationsReport

OUT = Path(__file__).resolve().parent.parent / "docs" / "schemas"
MODELS: dict[str, type[BaseModel]] = {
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
    # N-06 (0.1.3): artefatos que já eram gravados e não tinham schema publicado.
    "test-quality": TestQualityReport,
    "spec-mutation": SpecMutationReport,
    "testability": TestabilityReport,
    "human-records": HumanRecordsReport,
    "failure-reviews": FailureReviewsFile,
    "traceability": TraceabilityFile,
    "test-approvals": TestApprovalsFile,
    "suite-approval": SuiteApproval,
    # P1 (Test Specification e recomendações, D-TS-02/03/05).
    "test-spec": TestSpecDocument,
    "test-spec-approvals": TestSpecApprovals,
    "test-spec-run": TestSpecRunReport,
    "recommendations": RecommendationsReport,
}


def schema_for(name: str) -> dict[str, Any]:
    if name == "indicators":
        return indicators_json_schema()
    schema = MODELS[name].model_json_schema()
    schema["$id"] = f"sdqe/{name}/1.0"
    return schema


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in [*MODELS, "indicators"]:
        path = OUT / f"{name}.v1.schema.json"
        path.write_text(
            json.dumps(schema_for(name), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(path)


if __name__ == "__main__":
    main()
