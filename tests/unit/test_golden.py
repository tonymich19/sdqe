"""Golden Dataset: regras do formato e do placar, e regressão dos casos aprovados."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from sdqe.golden import GoldenFile, load, run_golden

DATASET = Path(__file__).resolve().parents[2] / "golden" / "casos.json"


def _data() -> dict:
    return json.loads(DATASET.read_text(encoding="utf-8"))


def test_casos_aprovados_do_repositorio_passam_na_divisao_de_desenvolvimento() -> None:
    report = run_golden(load(DATASET), None)
    assert report.splits == ["desenvolvimento"]
    assert not report.held_out_used
    assert all(r.split == "desenvolvimento" for r in report.results)
    assert report.scored_total > 0
    assert report.scored_passed == report.scored_total


def test_casos_com_ia_nao_passam_sem_ia_e_pendentes_nao_contam(fake_llm) -> None:
    report = run_golden(load(DATASET), None, include_held_out=True)
    semantic = [r for r in report.results if r.agent == "analise_semantica"]
    assert semantic
    assert all(r.outcome == "nao_executado" for r in semantic)
    assert report.scored_total == sum(
        1 for r in report.results if r.approval == "aprovado" and r.outcome != "nao_executado"
    )


def test_aprovacao_exige_quem_e_quando_e_politica_exige_aprovacao() -> None:
    data = _data()
    bad = copy.deepcopy(data)
    bad["cases"][0]["approval"] = {"state": "aprovado", "source": "x"}
    with pytest.raises(ValidationError, match="quem aprovou"):
        GoldenFile.model_validate(bad)
    bad = copy.deepcopy(data)
    case = next(c for c in bad["cases"] if c["origin"] == "politica_aprovada")
    case["approval"] = {"state": "pendente", "source": "x"}
    with pytest.raises(ValidationError, match="política aprovada"):
        GoldenFile.model_validate(bad)
    bad = copy.deepcopy(data)
    bad["cases"].append(bad["cases"][0])
    with pytest.raises(ValidationError, match="repetidos"):
        GoldenFile.model_validate(bad)


def test_caso_que_falha_aparece_como_falhou_sem_parar_os_outros() -> None:
    data = _data()
    case = next(c for c in data["cases"] if c["agent"] == "score_mutacao")
    case["expected"] = {"display": "99.9%"}
    report = run_golden(GoldenFile.model_validate(data), None, include_held_out=True)
    failed = [r for r in report.results if r.outcome == "falhou"]
    assert [r.id for r in failed] == [case["id"]]
    assert report.scored_passed == report.scored_total - 1


def test_ia_simulada_roda_os_casos_semanticos(fake_llm) -> None:
    report = run_golden(load(DATASET), fake_llm({"analise_semantica": {"findings": []}}))
    semantic = [r for r in report.results if r.agent == "analise_semantica"]
    assert all(r.outcome in ("passou", "falhou") for r in semantic)


def test_cli_golden(capsys, tmp_path: Path) -> None:
    from sdqe.cli import main

    out = tmp_path / "golden.json"
    assert main(["golden", "--arquivo", str(DATASET), "--saida", str(out)]) == 0
    assert "Casos aprovados:" in capsys.readouterr().out
    assert json.loads(out.read_text(encoding="utf-8"))["kind"] == "golden"


def test_aprovacao_nao_vale_para_outra_versao_do_caso() -> None:
    """[04/12] Aprovação vinculada à versão: caso alterado volta a pendente."""
    from sdqe.golden import GoldenCase

    raw = {
        "id": "GD-900",
        "version": 2,
        "agent": "operador_spec",
        "input": {"operator": "limite", "text": "até 10 itens"},
        "evidence": "e",
        "expected": {"contains": ["até 11 itens"]},
        "justification": "justificativa longa",
        "origin": "tecnico_objetivo",
        "approval": {
            "state": "aprovado",
            "by": "Pessoa",
            "on": "2026-12-04",
            "source": "s",
            "approved_version": 1,
        },
        "split": "desenvolvimento",
    }
    assert GoldenCase.model_validate(raw).effective_approval() == "pendente"
    raw["approval"]["approved_version"] = 2  # type: ignore[index]
    assert GoldenCase.model_validate(raw).effective_approval() == "aprovado"
