"""Contrato canônico de achados (DEF-ACH-001, AC-223..226): o canal não esconde o crítico.

Problema do motor com severidade Critical (conflito entre fontes, trecho fabricado) chega ao
relatório, ao Quality Gate, aos indicadores e ao analysis.json com severidade e origem.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

from semantica_helpers import critical, spec

from sdqe.contracts import AnalysisReport, SemanticProblem
from sdqe.contracts.achados import PROBLEM_SEVERITY, canonical_findings
from sdqe.pipeline import _quality_reasons
from sdqe.semantica import decide

ROOT = Path(__file__).resolve().parents[2] / "src" / "sdqe"


def _report(problems: list[SemanticProblem], **kw: object) -> AnalysisReport:
    base: dict[str, object] = {
        "spec_path": "spec.md",
        "spec_sha256": "0" * 64,
        "requirements_found": ["RF-001"],
        "criteria_found": ["CA-001"],
        "alerts": [],
        "blocked_requirements": [],
        "semantic_review": "executada",
        "semantic_problems": problems,
    }
    base.update(kw)
    return AnalysisReport.model_validate(base)


CONFLITO = SemanticProblem(
    code="conflito_entre_fontes",
    criterion_id="CA-001",
    obligation_id="OB-CA-001-00000000",
    message="A fonte openapi diz 'currency: enum [USD]', em conflito com o critério.",
)


def test_problema_de_conflito_vira_achado_critical_com_origem() -> None:
    (f,) = canonical_findings([], [CONFLITO])
    assert (f.origin, f.code, f.severity, f.severity_source) == (
        "problema",
        "conflito_entre_fontes",
        "Critical",
        "tabela",
    )
    assert f.ref == "semantic_problems/0"
    assert f.criterion_id == "CA-001"
    assert f.obligation_id == "OB-CA-001-00000000"


def test_alerta_mantem_severidade_e_codigo_normalizado() -> None:
    al = critical("CA-001", term="rápido")
    (f,) = canonical_findings([al], [])
    assert (f.origin, f.code, f.severity, f.ref) == (
        "alerta",
        "termo_sem_definicao",
        "Critical",
        "AL-001",
    )


def test_codigo_desconhecido_fica_warning_e_diz_que_e_padrao() -> None:
    p = CONFLITO.model_copy(update={"code": "codigo_novo"})
    (f,) = canonical_findings([], [p])
    assert (f.severity, f.severity_source) == ("Warning", "padrao")


def test_tabela_cobre_todo_codigo_de_problema_emitido() -> None:
    codes: set[str] = set()
    for path in ROOT.rglob("*.py"):
        text = path.read_text("utf-8")
        codes |= set(re.findall(r"(?:\.problem|_pending)\(\s*(?:[a-z_]+,\s*)*\"([a-z_]+)\"", text))
        codes |= set(re.findall(r"SemanticProblem\(\s*code=\s*\"([a-z_]+)\"", text))
    assert codes, "nenhum código encontrado: o teste perdeu o alvo"
    assert codes <= set(PROBLEM_SEVERITY), sorted(codes - set(PROBLEM_SEVERITY))


def test_lista_canonica_e_sempre_recalculada() -> None:
    rep = _report([CONFLITO], findings=[])
    assert [f.code for f in rep.findings] == ["conflito_entre_fontes"]
    # Entrada falsa não sobrevive à leitura do arquivo.
    data = rep.model_dump(mode="json")
    data["findings"] = []
    again = AnalysisReport.model_validate(data)
    assert [f.severity for f in again.findings] == ["Critical"]
    copy = rep.model_copy(update={"semantic_problems": []}).with_findings()
    assert copy.findings == []


def test_quality_gate_considera_problema_critical() -> None:
    rep = _report([CONFLITO])
    reasons = _quality_reasons(SimpleNamespace(reports={"analysis": rep}))  # type: ignore[arg-type]
    gate = {r.code: r.items for r in reasons}
    assert gate["achado_critical"] == ["CA-001"]


def test_problema_warning_nao_vira_motivo_critical() -> None:
    p = CONFLITO.model_copy(update={"code": "parte_material_sem_obrigacao"})
    reasons = _quality_reasons(SimpleNamespace(reports={"analysis": _report([p])}))  # type: ignore[arg-type]
    assert "achado_critical" not in {r.code for r in reasons}


def test_motor_registra_conflito_como_problema_e_achado() -> None:
    doc = spec("Pedidos devem ser cobrados em BRL.")
    d = decide(doc, {}, [])
    rep = _report(d.problems, criterion_decisions=d.criteria, obligations=d.obligations)
    # sem conflito declarado, nenhum Critical vindo de problema
    assert not [f for f in rep.findings if f.severity == "Critical"]
