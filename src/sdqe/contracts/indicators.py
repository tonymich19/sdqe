"""Contrato ``indicators.v1``: documento produzido por ``sdqe indicadores`` (M1).

Regras do contrato que um schema simples não expressa ficam em ``rule_violations`` e no
``allOf`` do schema exportado (``indicators_json_schema``):

* availability ``ausente``, ``invalido`` ou ``nao_aplicavel`` exige classification null;
* availability ``incompleto`` nunca tem classification ``adequado``;
* availability ``ausente`` exige freshness null;
* métrica com valor exige ao menos uma evidência (sem pontuação sem evidência).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.contracts.models import QualityGate

Classification = Literal["adequado", "atencao", "critico"]
Availability = Literal["disponivel", "ausente", "incompleto", "invalido", "nao_aplicavel"]
Freshness = Literal["atual", "desatualizado"]
DataOriginDoc = Literal["real", "simulado", "nao_declarada"]
INDICATOR_IDS = (
    "specification_quality",
    "requirement_coverage",
    "specification_compliance",
    "test_pass_rate",
    "code_mutation_score",
    "specification_mutation_score",
    "quality_gate",
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Reason(_Strict):
    code: str
    message: str
    items: list[str] = []
    evidence: list[str] = []


class Bounds(_Strict):
    low: float
    high: float


class Metric(_Strict):
    name: str
    label: str
    value: float | None
    numerator: int | None
    denominator: int | None
    unit: Literal["percent"] = "percent"
    display: str
    inferred: bool = False
    bounds: Bounds | None = None
    evidence: list[str] = []


class Item(_Strict):
    id: str
    kind: Literal["criterio", "requisito", "teste", "mutante", "alerta"]
    state: str
    origin: str | None = None
    evidence_level: Literal["experimental", "revisada"] | None = None
    probable_origin: str | None = None
    confirmed_origin: str | None = None
    inferred_fields: list[str] = []
    equivalence_claim_pending: bool | None = None
    reasons: list[str] = []
    limitations: list[str] = []
    evidence: list[str] = []


class Complementary(_Strict):
    run_id: str
    artifact: str
    purpose: str
    hashes_checked: list[str]
    evidence: list[str] = []


class Source(_Strict):
    run_id: str
    command: str
    artifacts: list[str]
    complementary: list[Complementary] = []


class LatestAttempt(_Strict):
    run_id: str
    finished_at: str | None
    run_status: Literal["completa", "incompleta"]
    artifact_availability: Literal["disponivel", "ausente", "incompleto", "invalido"]
    mismatched_inputs: list[str] = []


class Resolution(_Strict):
    kind: Literal["revalidado", "especificacao_alterada", "misto"]
    run_id: str
    items: list[str]
    evidence: list[str] = []


class CriticalRecord(_Strict):
    run_id: str
    finished_at: str | None
    items: list[str]
    resolved: bool
    resolution: Resolution | None = None


class Indicator(_Strict):
    id: str
    label: str
    classification: Classification | None
    availability: Availability
    availability_reason: Reason | None = None
    freshness: Freshness | None
    required_inputs: list[str]
    mismatched_inputs: list[str] = []
    data_origin: DataOriginDoc | None = None
    source: Source | None = None
    metric: Metric
    secondary_metrics: list[Metric] = []
    counts: dict[str, int] = {}
    items: list[Item] = []
    reasons: list[Reason] = []
    limitations: list[str] = []
    latest_attempt: LatestAttempt | None = None
    critical_history: list[CriticalRecord] = []
    gate: QualityGate | None = Field(default=None, description="só no indicador quality_gate")


class Indicators(_Strict):
    specification_quality: Indicator
    requirement_coverage: Indicator
    specification_compliance: Indicator
    test_pass_rate: Indicator
    code_mutation_score: Indicator
    specification_mutation_score: Indicator
    quality_gate: Indicator


class RunRef(_Strict):
    run_id: str
    command: str
    finished_at: str | None
    status: Literal["completa", "incompleta"]
    format: str = Field(description="sdqe_version do manifest: define o formato dos artefatos")
    data_origin: DataOriginDoc
    inputs: dict[str, str | None]


class ArtifactRef(_Strict):
    id: str = Field(description="<run_id>/<kind>")
    run_id: str
    kind: str
    path: str
    sha256: str


class Evidence(_Strict):
    id: str
    artifact: str
    pointer: str
    line: int | None = None
    excerpt: str | None = None


class Reference(_Strict):
    source: Literal["projeto", "execucao_base"]
    run_id: str | None = None
    inputs: dict[str, str | None]


class Attempt(_Strict):
    indicator: str
    run_id: str


class Temporal(_Strict):
    consistent: bool
    stale: list[str]


class Completeness(_Strict):
    complete: bool
    missing: list[str]
    incomplete: list[str]
    invalid: list[str]


class UnresolvedCritical(_Strict):
    indicator: str
    run_id: str
    items: list[str]


class QualitySummary(_Strict):
    counts: dict[str, int]
    unresolved_critical: list[UnresolvedCritical]


class Snapshot(_Strict):
    temporal: Temporal
    completeness: Completeness
    quality: QualitySummary
    newer_failed_attempts: list[Attempt]


class Generator(_Strict):
    name: Literal["sdqe"] = "sdqe"
    version: str


class ProjectInfo(_Strict):
    data_origin: DataOriginDoc


class IndicatorsDocument(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    kind: Literal["indicators"] = "indicators"
    indicators_version: Literal["indicators.v1"] = "indicators.v1"
    generator: Generator
    project: ProjectInfo
    as_of: str | None = Field(description="maior finished_at das execuções usadas")
    reference: Reference
    runs: list[RunRef]
    artifacts: list[ArtifactRef]
    evidence: list[Evidence]
    indicators: Indicators
    snapshot: Snapshot


def dump(doc: IndicatorsDocument) -> dict[str, Any]:
    """JSON do documento; ``gate`` só aparece no indicador quality_gate com gate gravado."""
    data = doc.model_dump(mode="json")
    for ind in data["indicators"].values():
        if ind.get("gate") is None:
            ind.pop("gate", None)
    return data


def rule_violations(data: dict[str, Any]) -> list[tuple[str, str]]:
    """(JSON Pointer, mensagem) para cada regra do contrato violada."""
    out: list[tuple[str, str]] = []
    for name, ind in sorted((data.get("indicators") or {}).items()):
        base = f"/indicators/{name}"
        av, cl = ind.get("availability"), ind.get("classification")
        if av in ("ausente", "invalido", "nao_aplicavel") and cl is not None:
            out.append((f"{base}/classification", f"availability {av} exige classification null"))
        if av == "incompleto" and cl == "adequado":
            out.append((f"{base}/classification", "availability incompleto não admite adequado"))
        if av == "ausente" and ind.get("freshness") is not None:
            out.append((f"{base}/freshness", "availability ausente exige freshness null"))
        metrics = [("metric", ind.get("metric") or {})] + [
            (f"secondary_metrics/{i}", m) for i, m in enumerate(ind.get("secondary_metrics") or [])
        ]
        for path, m in metrics:
            if m.get("value") is not None and not m.get("evidence"):
                out.append((f"{base}/{path}/evidence", "métrica com valor exige evidência"))
    return out


_METRIC_RULE = {
    "if": {"properties": {"value": {"type": "number"}}, "required": ["value"]},
    "then": {"properties": {"evidence": {"minItems": 1}}, "required": ["evidence"]},
}
_INDICATOR_RULES = [
    {
        "if": {
            "properties": {"availability": {"enum": ["ausente", "invalido", "nao_aplicavel"]}},
            "required": ["availability"],
        },
        "then": {"properties": {"classification": {"type": "null"}}},
    },
    {
        "if": {
            "properties": {"availability": {"const": "incompleto"}},
            "required": ["availability"],
        },
        "then": {"properties": {"classification": {"not": {"const": "adequado"}}}},
    },
    {
        "if": {"properties": {"availability": {"const": "ausente"}}, "required": ["availability"]},
        "then": {"properties": {"freshness": {"type": "null"}}},
    },
]


def indicators_json_schema() -> dict[str, Any]:
    schema = IndicatorsDocument.model_json_schema()
    defs = schema["$defs"]
    defs["Metric"]["allOf"] = [_METRIC_RULE]
    defs["Indicator"]["allOf"] = _INDICATOR_RULES
    schema["$id"] = "sdqe/indicators/1.0"
    return schema
