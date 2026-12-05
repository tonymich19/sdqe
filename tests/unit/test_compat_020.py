"""REQ-20: compatibilidade da 0.2.0 com o dashboard e com artefatos antigos (AC-180, AC-181)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from sdqe.contracts import AnalysisReport, CoverageReport
from sdqe.contracts.indicators import IndicatorsDocument

DOCS = Path(__file__).resolve().parents[2] / "docs" / "schemas"
# SHA-256 do schema publicado na 0.1.3 (commit 864b61b, base da 0.2.0).
INDICATORS_V1_SHA256 = "0bfeac970ce272b9a75040ddc1573de6e2cdd0938c8291c0caf715c1bbe615b1"


def test_indicators_v1_inalterado() -> None:
    raw = (DOCS / "indicators.v1.schema.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == INDICATORS_V1_SHA256
    assert json.loads(raw)["title"]  # ainda é o documento publicado, legível
    assert "IndicatorsDocument" in IndicatorsDocument.__name__


def test_artefatos_antigos_legiveis() -> None:
    analysis_013 = {
        "schema_version": "1.0",
        "kind": "analysis",
        "generated_at": "2026-12-04T12:00:00Z",
        "spec_path": "spec.md",
        "spec_sha256": "x",
        "requirements_found": ["RF-001"],
        "criteria_found": ["CA-001", "CA-002"],
        "alerts": [],
        "blocked_requirements": [],
        "blocked_criteria": ["CA-002"],
        "semantic_review": "executada",
    }
    a = AnalysisReport.model_validate(analysis_013)
    assert a.blocked_criteria == ["CA-002"]  # mesma leitura: CA-002 sem testes
    assert a.obligations == []
    assert a.intake is None
    assert a.criterion_decisions == []
    coverage_013 = {
        "schema_version": "1.1",
        "kind": "coverage",
        "generated_at": "2026-12-04T12:00:00Z",
        "spec_sha256": "x",
        "requirements": [
            {
                "requirement_id": "RF-001",
                "title": "t",
                "criteria": [
                    {"criterion_id": "CA-001", "text": "a", "status": "coberto"},
                    {"criterion_id": "CA-002", "text": "b", "status": "bloqueado_critical"},
                ],
            }
        ],
        "automatable_total": 1,
        "automatable_with_test": 1,
        "human_review": 0,
        "blocked": 1,
        "uncovered_criteria": [],
        "summary": "1 de 1",
    }
    c = CoverageReport.model_validate(coverage_013)
    statuses = [cc.status for cc in c.requirements[0].criteria]
    assert statuses == ["coberto", "bloqueado_critical"]
    assert c.obligations == []
    assert c.requirements[0].criteria[0].extent is None  # não inventa extensão para o antigo
