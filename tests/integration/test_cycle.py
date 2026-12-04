"""Fluxo especificação -> alerta -> teste -> resultado, com IA simulada e pytest real.

Cobre RF01-RF05, RNF04 (versões), RNF07 (falhas registradas) e RNF08 (JSON).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from sdqe.cli import main
from sdqe.contracts import CoverageReport, GenerationReport, ImpactReport, RunStatus
from sdqe.llm.claude_cli import LLMError
from sdqe.pipeline import build_context, exit_code, run_cycle, summarize

RF003 = """
## RF-003 — Prazo de entrega

### Descrição
A entrega deve ser rápida.
"""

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
    req_json = prompt.split("REQUISITO:\n", 1)[1].split("\n\nCONTEXTO", 1)[0]
    req = json.loads(req_json)
    code, plan = TESTS[req["id"]]
    criteria: list[dict[str, object]] = [
        {"criterion_id": cid, "automatable": True, "test_names": names} for cid, names in plan
    ]
    for c in req["criterios"]:
        if c["id"] not in {p[0] for p in plan}:
            criteria.append(
                {
                    "criterion_id": c["id"],
                    "automatable": False,
                    "reason": "exige avaliação humana da mensagem",
                    "dependencies": ["pessoa para ler a mensagem"],
                    "manual_script": {
                        "preconditions": ["cliente sem frete grátis"],
                        "steps": ["recusar o frete grátis", "ler a mensagem exibida"],
                        "expected": c["texto"],
                    },
                }
            )
    return {"code": code, "criteria": criteria}


SEMANTIC = {
    "findings": [
        {
            "category": "detalhe_em_aberto",
            "requirement_id": "RF-002",
            "criterion_id": "CA-003",
            "message": "'pelo menos 100' e 'vale 100' usam moedas não informadas.",
        }
    ]
}


def _prepare(root: Path) -> None:
    shutil.rmtree(root / "tests" / "sdqe")
    spec = root / "spec" / "requisitos.md"
    spec.write_text(spec.read_text(encoding="utf-8") + RF003, encoding="utf-8")


def _json(root: Path, ctx_dir: Path, name: str) -> dict[str, object]:
    return json.loads((ctx_dir / f"{name}.json").read_text(encoding="utf-8"))


def test_fluxo_completo_e_reacao_a_mudanca_na_especificacao(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _prepare(app_python)
    llm = fake_llm({"analise_semantica": SEMANTIC, "gerar_testes": gen_handler})

    # Ciclo 1: especificação -> alertas -> testes gerados -> resultados -> cobertura.
    ctx = build_context(app_python, "ciclo", llm=llm)
    manifest = run_cycle(ctx)
    assert manifest.status is RunStatus.COMPLETE, manifest.errors
    analysis = _json(app_python, ctx.run_dir, "analysis")
    assert analysis["blocked_requirements"] == ["RF-003"]
    sev = {(a["code"], a["severity"]) for a in analysis["alerts"]}  # type: ignore[union-attr]
    assert ("REQ_SEM_CRITERIOS", "Critical") in sev
    assert ("DETALHE_EM_ABERTO", "Warning") in sev
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    assert {f.requirement_id: f.status for f in gen.files} == {
        "RF-001": "gerado",
        "RF-002": "gerado",
    }
    assert gen.skipped_blocked == ["RF-003"]
    assert not any("RF-003" in t for t, _ in llm.prompts)  # Critical bloqueia só o RF-003
    generated = (app_python / "tests" / "sdqe" / "test_sdqe_rf_001.py").read_text("utf-8")
    assert generated.startswith("# SDQE-GERADO ")
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert (
        cov.summary
        == "4 de 4 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial); 0 para avaliação humana"
    )
    assert exit_code(ctx, manifest) == 1  # há requisito bloqueado
    m = json.loads((ctx.run_dir / "manifest.json").read_text("utf-8"))
    assert m["kind"] == "run"
    assert m["schema_version"] == "1.1"  # 0.1.3: manifest com quality_gate (M1)
    assert m["quality_gate"]["code"] == 1
    assert re.fullmatch(r"[0-9a-f]{64}", m["inputs"]["spec_sha256"])
    assert re.fullmatch(r"[0-9a-f]{64}", m["inputs"]["app_sha256"])
    assert set(m["artifacts"]) == {
        "analysis",
        "generation",
        "execution",
        "coverage",
        "registros_humanos",
    }
    assert m["steps"]["impact"] == "nao_aplicavel"  # primeiro ciclo
    text = summarize(ctx, manifest)
    assert "[Critical]" in text
    assert "Cobertura automática: 4 de 4" in text

    # Ciclo 2 sem mudanças: nada é regenerado, impacto vazio.
    llm.prompts.clear()
    ctx2 = build_context(app_python, "ciclo", llm=llm)
    run_cycle(ctx2)
    gen2 = ctx2.reports["generation"]
    assert isinstance(gen2, GenerationReport)
    assert {f.status for f in gen2.files} == {"mantido"}
    assert not any(t.startswith("gerar_testes") for t, _ in llm.prompts)
    imp2 = ctx2.reports["impact"]
    assert isinstance(imp2, ImpactReport)
    # Cada ciclo com revisão semântica grava a decisão de cada critério no histórico.
    from sdqe import decision_log

    history = decision_log.read(app_python / ".sdqe" / decision_log.LOG_NAME)
    assert {d.run_id for d in history} == {ctx.run_id, ctx2.run_id}
    assert all(d.status == "estavel" for d in decision_log.divergences(history))
    assert imp2.unchanged

    # Mudança somente na especificação: CA-002 alterado, CA-005 novo.
    spec = app_python / "spec" / "requisitos.md"
    text = (
        spec.read_text("utf-8")
        .replace(
            "- CA-002: Ao reservar 5 unidades de um item com 5 em estoque, a reserva deve ser aceita.",
            "- CA-002: Ao reservar 4 unidades de um item com 5 em estoque, a reserva deve ser aceita.",
        )
        .replace(
            "então o frete é cobrado.",
            "então o frete é cobrado.\n- CA-005: Ao recusar o frete grátis, a mensagem deve ser "
            "clara.",
        )
    )
    spec.write_text(text, encoding="utf-8")
    llm.prompts.clear()
    ctx3 = build_context(app_python, "ciclo", llm=llm)
    run_cycle(ctx3)
    imp = ctx3.reports["impact"]
    assert isinstance(imp, ImpactReport)
    changes = {(c.criterion_id, c.change.value): c for c in imp.criteria}
    assert ("CA-002", "alterado") in changes
    assert changes[("CA-002", "alterado")].tests_to_review == ["tests/sdqe/test_sdqe_rf_001.py"]
    assert ("CA-005", "adicionado") in changes
    assert changes[("CA-005", "adicionado")].coverage_gap is True
    assert imp.previous.spec_sha256 != imp.current.spec_sha256
    regenerated = {t.split(":", 1)[1] for t, _ in llm.prompts if t.startswith("gerar_testes")}
    assert regenerated == {"RF-001", "RF-002"}
    cov3 = ctx3.reports["coverage"]
    assert isinstance(cov3, CoverageReport)
    assert (
        cov3.summary
        == "4 de 4 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial); 1 para avaliação humana"
    )


def test_teste_falho_aparece_no_resultado(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _prepare(app_python)
    (app_python / "app" / "estoque.py").write_text(
        "def reservar(q, e):\n    return q < e\n\n\ndef frete_gratis(v, c):\n"
        "    return c and v >= 100\n",
        encoding="utf-8",
    )
    llm = fake_llm({"analise_semantica": {"findings": []}, "gerar_testes": gen_handler})
    ctx = build_context(app_python, "ciclo", llm=llm)
    manifest = run_cycle(ctx)
    ex = json.loads((ctx.run_dir / "execution.json").read_text("utf-8"))
    failed = [r for r in ex["results"] if r["outcome"] == "falhou"]
    assert [r["criterion_ids"] for r in failed] == [["CA-002"]]
    assert failed[0]["message"]
    assert ex["global_success"] is False
    assert exit_code(ctx, manifest) == 1


def test_teste_gerado_invalido_e_rejeitado_e_restaurado(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _prepare(app_python)
    calls = {"n": 0}

    def bad(prompt: str) -> dict[str, object]:
        calls["n"] += 1
        req = json.loads(prompt.split("REQUISITO:\n", 1)[1].split("\n\nCONTEXTO", 1)[0])
        if req["id"] == "RF-002":
            return gen_handler(prompt)
        return {
            "code": "def test_ca_001_x(:\n    pass\ndef test_ca_002_y(): pass\n",
            "criteria": [
                {"criterion_id": "CA-001", "automatable": True, "test_names": ["test_ca_001_x"]},
                {"criterion_id": "CA-002", "automatable": True, "test_names": ["test_ca_002_y"]},
            ],
        }

    llm = fake_llm({"analise_semantica": {"findings": []}, "gerar_testes": bad})
    ctx = build_context(app_python, "ciclo", llm=llm)
    run_cycle(ctx)
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    st = {f.requirement_id: f for f in gen.files}
    assert st["RF-001"].status == "rejeitado"
    assert "linha 2" in (st["RF-001"].rejection_reason or "")
    assert not (app_python / "tests" / "sdqe" / "test_sdqe_rf_001.py").exists()
    retries = [p for t, p in llm.prompts if t == "gerar_testes:RF-001"]
    assert len(retries) == 2
    assert "inválido" in retries[1]  # o erro volta ao gerador na segunda tentativa
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert cov.uncovered_criteria == ["CA-001", "CA-002"]


def test_plano_que_nao_cita_o_criterio_e_recusado(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _prepare(app_python)

    def wrong(prompt: str) -> dict[str, object]:
        out = gen_handler(prompt)
        out["criteria"][0]["test_names"] = ["test_sem_id"]  # type: ignore[index]
        return out

    llm = fake_llm({"analise_semantica": {"findings": []}, "gerar_testes": wrong})
    ctx = build_context(app_python, "ciclo", llm=llm)
    run_cycle(ctx)
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    assert all(f.status == "rejeitado" for f in gen.files)
    assert "não contém o ID" in (gen.files[0].rejection_reason or "")


def test_arquivo_escrito_por_pessoa_nao_e_sobrescrito(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": {"findings": []}, "gerar_testes": gen_handler})
    original = (app_python / "tests" / "sdqe" / "test_sdqe_rf_001.py").read_text("utf-8")
    ctx = build_context(app_python, "ciclo", llm=llm)
    run_cycle(ctx)
    assert (app_python / "tests" / "sdqe" / "test_sdqe_rf_001.py").read_text("utf-8") == original
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    assert {f.status for f in gen.files} == {"mantido"}


def test_falha_da_ia_deixa_execucao_incompleta_mas_preserva_resultados(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    _prepare(app_python)
    llm = fake_llm(
        {
            "analise_semantica": LLMError("cli_tempo_esgotado", "sem resposta"),
            "gerar_testes": LLMError("cli_tempo_esgotado", "sem resposta"),
        }
    )
    ctx = build_context(app_python, "ciclo", llm=llm)
    manifest = run_cycle(ctx)
    assert manifest.status is RunStatus.INCOMPLETE
    assert {e.code for e in manifest.errors} >= {"cli_tempo_esgotado"}
    assert (ctx.run_dir / "analysis.json").exists()
    assert (ctx.run_dir / "coverage.json").exists()
    assert exit_code(ctx, manifest) == 2


def test_etapa_que_quebra_vira_falhou_e_as_demais_seguem(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm, monkeypatch
) -> None:
    from sdqe.agents import test_executor

    def boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("falha simulada com senha=segredo1234")

    monkeypatch.setattr(test_executor, "execute", boom)
    llm = fake_llm({"analise_semantica": {"findings": []}, "gerar_testes": gen_handler})
    ctx = build_context(app_python, "ciclo", llm=llm)
    manifest = run_cycle(ctx)
    assert manifest.steps["execution"] == "falhou"
    assert manifest.steps["coverage"] == "ok"
    assert manifest.status is RunStatus.INCOMPLETE
    raw = (ctx.run_dir / "manifest.json").read_text("utf-8")
    assert "segredo1234" not in raw  # RNF02: segredos mascarados no JSON


def test_cli_sem_ia_e_impacto(app_python: Path, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    assert main(["--projeto", str(app_python), "ciclo", "--sem-ia"]) == 0
    out = capsys.readouterr().out
    assert "Cobertura automática: 4 de 4 automatizáveis completamente cobertos" in out
    old = tmp_path / "anterior.md"
    old.write_text(
        (app_python / "spec" / "requisitos.md").read_text("utf-8").replace("CA-004", "CA-099"),
        encoding="utf-8",
    )
    main(["--projeto", str(app_python), "impacto", str(old)])
    out = capsys.readouterr().out
    assert "CA-099 removido" in out
    assert "CA-004 adicionado" in out
    assert main(["--projeto", str(tmp_path / "nada"), "ciclo"]) == 2


def test_cli_iniciar(tmp_path: Path) -> None:
    assert main(["--projeto", str(tmp_path), "iniciar", "--integracao", "node-test"]) == 0
    cfg = json.loads((tmp_path / "sdqe.json").read_text("utf-8"))
    assert cfg["adapter"] == "node-test"
    assert main(["--projeto", str(tmp_path), "iniciar", "--integracao", "node-test"]) == 2
