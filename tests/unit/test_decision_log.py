"""Histórico de decisões: chave completa, sem votação, instabilidade explícita."""

from __future__ import annotations

from pathlib import Path

from sdqe import decision_log as dl
from sdqe.contracts import AnalysisReport
from sdqe.contracts.models import Alert, Location, Severity
from sdqe.spec.parser import parse_text

SPEC = """## RF-001 — Busca

### Descrição
Busca.

### Critérios de aceite
- CA-001: Quando busca, então a lista aparece rapidamente.
- CA-002: Quando busca 'x', então 3 itens aparecem.
"""


def _report(blocked: bool, term: str = "rapidamente") -> AnalysisReport:
    doc = parse_text(SPEC).document
    alerts = (
        [
            Alert(
                id="A-1",
                severity=Severity.CRITICAL,
                code="TERMO_SEM_DEFINICAO",
                message="m",
                location=Location(line=7, requirement_id="RF-001", criterion_id="CA-001"),
                source="semantica",
                term=term,
            )
        ]
        if blocked
        else []
    )
    return AnalysisReport(
        spec_path="s",
        spec_sha256=doc.sha256,
        requirements_found=["RF-001"],
        criteria_found=["CA-001", "CA-002"],
        alerts=alerts,
        blocked_requirements=[],
        blocked_criteria=["CA-001"] if blocked else [],
        semantic_review="executada",
    )


def _decisions(run: str, blocked: bool, prompt: str = "p1") -> list[dl.CriterionDecision]:
    return dl.decisions_from(
        _report(blocked),
        parse_text(SPEC).document,
        run_id=run,
        prompt_version=prompt,
        model="m",
        config_sha256="c",
    )


def test_mesmas_entradas_com_decisoes_diferentes_ficam_instaveis_sem_votacao(
    tmp_path: Path,
) -> None:
    log = tmp_path / dl.LOG_NAME
    dl.append(log, _decisions("r1", True))
    dl.append(log, _decisions("r2", True))
    dl.append(log, _decisions("r3", False))
    history = dl.read(log)
    assert len(history) == 6  # nada é sobrescrito
    divs = {d.criterion_id: d for d in dl.divergences(history)}
    assert divs["CA-001"].status == "instavel"
    assert divs["CA-001"].fields["bloqueado"] == {"True": 2, "False": 1}
    assert divs["CA-001"].run_ids == ["r1", "r2", "r3"]
    assert divs["CA-002"].status == "estavel"
    text = dl.summarize(list(divs.values()))
    assert "1 instável(is)" in text
    assert "bloqueado: True ×2; False ×1" in text


def test_prompt_diferente_e_outra_chave_e_nao_conta_como_instabilidade() -> None:
    history = _decisions("r1", True, "p1") + _decisions("r2", False, "p2")
    divs = [d for d in dl.divergences(history) if d.criterion_id == "CA-001"]
    assert len(divs) == 2
    assert all(d.status == "estavel" and d.runs == 1 for d in divs)


def test_versao_do_prompt_acompanha_o_texto() -> None:
    from sdqe.agents import spec_analyzer

    assert len(spec_analyzer.PROMPT_VERSION) == 12
    assert dl.sha(spec_analyzer.PROMPT)[:12] == spec_analyzer.PROMPT_VERSION  # type: ignore[index]
