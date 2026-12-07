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


# Human Override (D-HO-07, aprovada pelo Tony em 05/12/2026, HO-001): a única mudança autorizada
# no indicators.v1 é o status "aprovado_com_excecoes" do gate (e a descrição dele).
GATE_DESC_OLD = (
    '"description": "Gate calculado pelo núcleo, pela mesma função que define o código de saída '
    '(N-01).",'
)
GATE_DESC_NEW = (
    '"description": "Gate calculado pelo núcleo, pela mesma função que define o código de saída '
    "(N-01).\\n\\n``aprovado`` é aprovação integral. ``aprovado_com_excecoes`` (código 0, só no "
    "perfil padrão)\\né aprovação com exceções humanas autorizadas: nunca equivale a ``aprovado`` "
    '(D-HO-07).",'
)


# M4.0 (D-M40-04, aprovada pelo Tony em 06/12/2026 20:35 UTC): o schema publicado passa a aceitar
# a versão 1.1, aditiva. A cópia congelada do schema 1.0 continua sendo a da 0.1.3 + Human Override.
FROZEN_10 = DOCS.parents[1] / "tests" / "fixtures" / "schemas-indicators-1.0"


def test_indicators_v1_inalterado() -> None:
    """Fora a mudança autorizada do Human Override, o schema 1.0 é byte a byte o da 0.1.3."""
    text = (FROZEN_10 / "indicators.v1.schema.json").read_text("utf-8")
    assert GATE_DESC_NEW in text
    assert '            "aprovado_com_excecoes",\n' in text
    old = text.replace(GATE_DESC_NEW, GATE_DESC_OLD).replace(
        '            "aprovado_com_excecoes",\n', ""
    )
    raw = old.encode("utf-8")
    assert hashlib.sha256(raw).hexdigest() == INDICATORS_V1_SHA256
    assert json.loads(raw)["title"]  # ainda é o documento publicado, legível
    assert "IndicatorsDocument" in IndicatorsDocument.__name__
    published = json.loads((DOCS / "indicators.v1.schema.json").read_text("utf-8"))
    assert published["properties"]["schema_version"]["enum"] == ["1.0", "1.1"]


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
