"""Experimento: ``sdqe ciclo --sem-analise-semantica`` (cenário B do benchmark de 07/12).

Spec do experimento: docs/experimentos/semantica-opcional/DEPENDENCY-ANALYSIS.md (NS-01..NS-08).
Desliga só a análise, a decomposição e a revisão semânticas por IA (e a comparação semântica com
o PRD, que roda dentro da mesma etapa). Geração de testes por IA, execução, cobertura,
rastreabilidade, mutação e impacto continuam. Nada é simulado: as dimensões semânticas ficam
"não avaliadas", nunca aprovadas.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from sdqe.cli import main
from sdqe.contracts import RunStatus
from sdqe.pipeline import build_context, run_cycle, summarize

SEMANTIC_DIMS = ["analise_semantica", "decomposicao_semantica", "revisao_semantica"]

TESTS = {
    "RF-001": (
        "from app.estoque import reservar\n\n\n"
        "def test_ca_001_recusa():\n    assert reservar(6, 5) is False\n\n\n"
        "def test_ca_002_aceita():\n    assert reservar(5, 5) is True\n",
        [("CA-001", ["test_ca_001_recusa"]), ("CA-002", ["test_ca_002_aceita"])],
    ),
    "RF-002": (
        "from app.estoque import frete_gratis\n\n\n"
        "def test_ca_003_gratis():\n    assert frete_gratis(100, True) is True\n\n\n"
        "def test_ca_004_cobrado():\n    assert frete_gratis(150, False) is False\n",
        [("CA-003", ["test_ca_003_gratis"]), ("CA-004", ["test_ca_004_cobrado"])],
    ),
}


def gen_handler(prompt: str) -> dict[str, object]:
    req = json.loads(prompt.split("REQUISITO:\n", 1)[1].split("\n\nCONTEXTO", 1)[0])
    code, plan = TESTS[req["id"]]
    return {
        "code": code,
        "criteria": [
            {"criterion_id": cid, "automatable": True, "test_names": names} for cid, names in plan
        ],
    }


def _fresh(root: Path) -> Path:
    shutil.rmtree(root / "tests" / "sdqe")
    return root


def _run(root: Path, llm: object, **kw: bool):  # type: ignore[no-untyped-def]
    ctx = build_context(root, "ciclo", llm=llm)  # type: ignore[arg-type]
    ctx.semantic_disabled = True
    return ctx, run_cycle(ctx, **kw)


def test_ns01_nenhuma_chamada_semantica_e_geracao_continua(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"gerar_testes": gen_handler})  # sem roteiro semântico: chamada falharia
    ctx, manifest = _run(_fresh(app_python), llm)
    tasks = [t for t, _ in llm.prompts]
    assert tasks
    assert all(t.startswith("gerar_testes:") for t in tasks), tasks
    assert manifest.status is RunStatus.COMPLETE, manifest.errors
    assert manifest.steps["analysis"] == "ok"
    assert manifest.steps["analysis_semantic"] == "pulado"
    assert manifest.steps["generation"] == "ok"
    assert manifest.steps["execution"] == "ok"
    a = json.loads((ctx.run_dir / "analysis.json").read_text("utf-8"))
    assert a["semantic_review"] == "nao_executada"  # contrato 1.3 preservado
    # NS-02: o critério de aceitação inteiro é a unidade (uma obrigação implícita por critério)
    per_crit = {o["criterion_id"] for o in a["obligations"]}
    assert len(a["obligations"]) == len(per_crit) == 4
    assert all(o["implicit"] and o["testability"] == "indeterminada" for o in a["obligations"])
    cov = json.loads((ctx.run_dir / "coverage.json").read_text("utf-8"))
    assert cov["measured"] is True


def test_ns03_gate_declara_dimensoes_nao_avaliadas(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _ctx, manifest = _run(_fresh(app_python), fake_llm({"gerar_testes": gen_handler}))
    gate = manifest.quality_gate
    assert gate is not None
    dim = [r for r in gate.reasons if r.code == "dimensao_nao_avaliada"]
    assert len(dim) == 1
    assert dim[0].artifact == "dimensoes.json"
    assert dim[0].items == sorted(SEMANTIC_DIMS)
    assert gate.status != "aprovado"  # nunca aprovação integral sem a dimensão semântica


def test_ns04_artefato_dimensoes_lista_avaliadas_e_nao_avaliadas(
    app_python: Path,
    fake_llm,  # type: ignore[no-untyped-def]
) -> None:
    ctx, manifest = _run(_fresh(app_python), fake_llm({"gerar_testes": gen_handler}))
    assert "dimensoes" in manifest.artifacts
    d = json.loads((ctx.run_dir / "dimensoes.json").read_text("utf-8"))
    assert d["kind"] == "dimensions"
    assert d["mode"] == "sem_analise_semantica"
    state = {x["id"]: x["state"] for x in d["dimensions"]}
    for k in SEMANTIC_DIMS:
        assert state[k] == "nao_avaliada"
    assert state["comparacao_semantica_prd"] == "nao_aplicavel"  # projeto sem PRD
    for k in ("validacao_estrutural", "geracao_testes", "execucao_testes", "cobertura_criterios"):
        assert state[k] == "avaliada", k
    assert state["rastreabilidade"] == "avaliada"
    assert state["mutacao_codigo"] == "nao_solicitada"
    assert state["impacto_mudanca"] == "nao_aplicavel"  # primeiro ciclo
    reasons = {x["id"]: x["reason"] for x in d["dimensions"]}
    assert "--sem-analise-semantica" in reasons["analise_semantica"]


def test_ns05_resumo_mostra_dimensoes(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    ctx, manifest = _run(_fresh(app_python), fake_llm({"gerar_testes": gen_handler}))
    text = summarize(ctx, manifest)
    assert "Modo experimental: análise semântica desativada" in text
    assert "Dimensões não avaliadas: analise_semantica, decomposicao_semantica" in text


def test_ns06_perfil_oficial_reprova_dimensao_nao_avaliada(
    app_python: Path,
    fake_llm,  # type: ignore[no-untyped-def]
) -> None:
    ctx = build_context(
        _fresh(app_python),
        "ciclo",
        llm=fake_llm({"gerar_testes": gen_handler}),
        require_official=True,
    )
    ctx.semantic_disabled = True
    gate = run_cycle(ctx).quality_gate
    assert gate is not None
    assert gate.code == 1
    assert "dimensao_nao_avaliada" in {r.code for r in gate.reasons}


def test_ns07_padrao_inalterado(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"gerar_testes": gen_handler, "analise_semantica": {"findings": []}})
    ctx = build_context(_fresh(app_python), "ciclo", llm=llm)
    manifest = run_cycle(ctx)
    assert any(t == "analise_semantica" for t, _ in llm.prompts)
    assert "dimensoes" not in manifest.artifacts
    assert manifest.quality_gate is not None
    assert "dimensao_nao_avaliada" not in {r.code for r in manifest.quality_gate.reasons}
    assert "Modo experimental" not in summarize(ctx, manifest)


def test_ns08_cli_flag_e_exclusiva_com_sem_ia(app_python: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--projeto", str(app_python), "ciclo", "--sem-ia", "--sem-analise-semantica"])
    assert exc.value.code == 2


def test_ns08_cli_liga_o_modo(app_python: Path, fake_llm, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"gerar_testes": gen_handler})
    monkeypatch.setattr("sdqe.pipeline.from_config", lambda _cfg: llm)
    code = main(["--projeto", str(_fresh(app_python)), "ciclo", "--sem-analise-semantica"])
    assert code in (0, 1)
    assert [t for t, _ in llm.prompts]
    assert all(t.startswith("gerar_testes:") for t, _ in llm.prompts)
    last = json.loads((app_python / ".sdqe" / "ultima-execucao.json").read_text("utf-8"))
    m = json.loads((app_python / last["dir"] / "manifest.json").read_text("utf-8"))
    assert "dimensao_nao_avaliada" in {r["code"] for r in m["quality_gate"]["reasons"]}


def test_ns09_indicadores_nao_aprovam_qualidade_semantica(
    app_python: Path,
    fake_llm,  # type: ignore[no-untyped-def]
    monkeypatch,
) -> None:
    llm = fake_llm({"gerar_testes": gen_handler})
    monkeypatch.setattr("sdqe.pipeline.from_config", lambda _cfg: llm)
    main(["--projeto", str(_fresh(app_python)), "ciclo", "--sem-analise-semantica"])
    assert main(["--projeto", str(app_python), "indicadores"]) == 0
    doc = json.loads(
        (app_python / ".sdqe" / "indicadores" / "indicators.v1.json").read_text("utf-8")
    )
    sq = doc["indicators"]["specification_quality"]
    assert sq["classification"] != "adequado"
    codes = {r["code"] for r in sq["reasons"]}
    assert "somente_estrutural" in codes
    qg = doc["indicators"]["quality_gate"]
    assert "dimensao_nao_avaliada" in {r["code"] for r in qg["gate"]["reasons"]}
