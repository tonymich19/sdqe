"""v0.1.2: regressões de estados das etapas, métricas de IA e mensagens (TDD).

Cada teste reproduz um defeito encontrado na inspeção da 0.1.1. O CLI falso de
``test_isolamento`` simula sessão isolada, violação, versão não validada e falha de login.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from test_isolamento import _fake, _sent, _with_cli

from sdqe.cli import main
from sdqe.contracts import CoverageReport, RunManifest
from sdqe.llm import isolamento

pytestmark = pytest.mark.filterwarnings("ignore")


def _manifest(app: Path) -> RunManifest:
    run = json.loads((app / ".sdqe" / "ultima-execucao.json").read_text("utf-8"))
    return RunManifest.model_validate_json((app / run["dir"] / "manifest.json").read_text("utf-8"))


def _coverage(app: Path) -> CoverageReport:
    run = json.loads((app / ".sdqe" / "ultima-execucao.json").read_text("utf-8"))
    return CoverageReport.model_validate_json(
        (app / run["dir"] / "coverage.json").read_text("utf-8")
    )


def _app(
    app_python: Path, tmp_path: Path, mode: str, version: str = "2.1.336"
) -> tuple[Path, Path]:
    exe, log = _fake(tmp_path, mode, version=version)
    _with_cli(app_python, exe)
    return app_python, log


# ------------------------------------------------------------------ 1. estados


def test_geracao_toda_bloqueada_nao_e_ok(app_python: Path, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    app, log = _app(app_python, tmp_path, "ok", version="2.1.281")
    shutil.rmtree(app / "tests" / "sdqe")
    assert main(["--projeto", str(app), "ciclo"]) == 2
    m = _manifest(app)
    assert m.status.value == "incompleta"
    assert m.steps["generation"] == "bloqueado"
    assert m.steps["analysis_semantic"] == "bloqueado"
    assert m.steps["execution"] == "bloqueado"  # nada para executar: não é sucesso
    assert m.steps["impact"] == "nao_aplicavel"  # primeiro ciclo
    out = capsys.readouterr().out
    assert "Execução: 0/0 passaram" not in out
    assert "Critérios sem teste" not in out
    assert "Cobertura: não medida" in out
    assert "Testes RF-001: rejeitado (" in out  # sem espaço duplo
    assert "revisão semântica bloqueada" in out
    assert _sent(log) == []


def test_geracao_toda_rejeitada_por_falha_real_e_falhou(app_python: Path, tmp_path: Path) -> None:
    # O CLI falso responde {"status": "ok"}: o gerador recusa (schema), com sessões reais.
    app, _ = _app(app_python, tmp_path, "ok")
    shutil.rmtree(app / "tests" / "sdqe")
    assert main(["--projeto", str(app), "ciclo"]) == 2
    m = _manifest(app)
    assert m.steps["generation"] == "falhou"
    assert m.llm is not None
    assert m.llm.sessions_opened > 0
    assert m.llm.calls_made > 0


def test_execucao_sem_nenhum_teste_falhou(app_python: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    for f in (app_python / "tests" / "sdqe").glob("*.py"):
        f.unlink()
    assert main(["--projeto", str(app_python), "ciclo", "--sem-ia"]) == 2
    m = _manifest(app_python)
    assert m.steps["execution"] == "falhou"
    assert m.steps["generation"] == "pulado"
    assert m.steps["analysis_semantic"] == "pulado"
    out = capsys.readouterr().out
    assert "Execução: nenhum teste executado" in out
    cov = _coverage(app_python)
    assert cov.measured is False
    assert cov.uncovered_criteria == []
    assert {cc.status for rc in cov.requirements for cc in rc.criteria} == {"nao_medido"}


def test_estados_e_codigo_de_saida_coerentes(app_python: Path) -> None:
    assert main(["--projeto", str(app_python), "ciclo", "--sem-ia"]) == 0
    m = _manifest(app_python)
    assert m.status.value == "completa"
    assert set(m.steps.values()) <= {"ok", "pulado", "nao_aplicavel"}
    assert m.steps["impact"] == "nao_aplicavel"
    assert main(["--projeto", str(app_python), "ciclo", "--sem-ia"]) == 0
    assert _manifest(app_python).steps["impact"] == "ok"  # segundo ciclo compara


# ------------------------------------------------------------------ 2. métricas de IA


def test_metricas_com_bloqueio_preventivo_ficam_zeradas(app_python: Path, tmp_path: Path) -> None:
    app, _ = _app(app_python, tmp_path, "ok", version="2.1.281")
    shutil.rmtree(app / "tests" / "sdqe")
    main(["--projeto", str(app), "ciclo"])
    llm = _manifest(app).llm
    assert llm is not None
    assert llm.requests == 3  # análise + 2 requisitos
    assert llm.preventive_blocks == 3
    assert llm.attempts == 0
    assert llm.sessions_opened == 0
    assert llm.calls_made == 0
    assert llm.probes == 0
    assert llm.failures == 0  # bloqueio não é falha de chamada
    assert llm.tokens == {}


def test_metricas_violacao_na_sonda_abre_sessao_sem_chamada(
    app_python: Path, tmp_path: Path, capsys
) -> None:  # type: ignore[no-untyped-def]
    app, _ = _app(app_python, tmp_path, "violada_sonda")
    main(["--projeto", str(app), "analisar"])
    llm = _manifest(app).llm
    assert llm is not None
    assert (llm.requests, llm.attempts, llm.sessions_opened, llm.probes, llm.calls_made) == (
        1,
        1,
        1,
        1,
        0,
    )
    assert llm.preventive_blocks == 0
    out = capsys.readouterr().out
    assert "1 solicitação" in out
    assert "0 chamada(s) com dados do projeto" in out


def test_metricas_sessao_isolada(tmp_path: Path) -> None:
    from pydantic import BaseModel

    from sdqe.llm import registro

    class Eco(BaseModel):
        status: str

    exe, _ = _fake(tmp_path, "ok")
    from sdqe.llm.claude_cli import ClaudeCLI

    cli = ClaudeCLI(executable=exe, timeout_s=30, parent_env={"PATH": "/usr/bin:/bin"})
    cli.ask("dado", Eco, task="t")
    s = registro.usage_summary(cli, {0: "analysis"})
    assert s is not None
    assert (s.requests, s.attempts, s.sessions_opened, s.probes, s.calls_made, s.failures) == (
        1,
        1,
        1,
        1,
        1,
        0,
    )
    assert s.by_step["analysis"]["chamadas"] == 1


# ------------------------------------------------------------------ 4. observabilidade


def test_diagnosticar_sem_duplicacao_e_sem_corte(app_python: Path, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    app, _ = _app(app_python, tmp_path, "ok", version="2.1.281")
    assert main(["--projeto", str(app), "diagnosticar"]) == 1  # bloqueada, não erro de uso
    out = capsys.readouterr().out
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    assert len(lines) == len(set(lines)), out
    assert "Nenhum dado foi enviado." in out
    assert "Rode `sdqe diagnosticar`" not in out


def test_diagnosticar_violacao_sem_auto_referencia(
    app_python: Path, tmp_path: Path, capsys
) -> None:  # type: ignore[no-untyped-def]
    app, _ = _app(app_python, tmp_path, "violada_sonda")
    assert main(["--projeto", str(app), "diagnosticar"]) == 1
    out = capsys.readouterr().out
    assert "Rode `sdqe diagnosticar`" not in out
    assert out.count("conexao_mcp") == 1
    assert "isolamento do Claude CLI violada" not in out  # concordância


def test_console_de_isolamento_sem_corte(app_python: Path, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    app, _ = _app(app_python, tmp_path, "ok", version="2.1.281")
    main(["--projeto", str(app), "analisar"])
    out = capsys.readouterr().out
    iso = out[out.index("Isolamento da IA") :]
    assert "Nenhum dado foi enviado." in iso.split("\n  Diagnóstico")[0]


def test_mensagens_do_console_sao_sanitizadas(app_python: Path, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    app, _ = _app(app_python, tmp_path, "auth_vaza")
    main(["--projeto", str(app), "analisar"])
    out = capsys.readouterr().out
    assert "cli_autenticacao" in out
    assert "sk-ant-segredo" not in out
    assert "claude auth login" in out


def test_demos_fixam_o_modelo() -> None:
    root = Path(__file__).resolve().parents[2] / "exemplos"
    for cfg in root.glob("*/sdqe.json"):
        data = json.loads(cfg.read_text("utf-8"))
        assert data["llm"]["model"] == "opus", cfg


def test_build_empacotado_no_pacote() -> None:
    import tomllib

    py = tomllib.loads((Path(__file__).resolve().parents[2] / "pyproject.toml").read_text("utf-8"))
    assert "BUILD" in py["tool"]["setuptools"]["package-data"]["sdqe"]


def test_build_lido_do_arquivo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from sdqe import build_info

    (tmp_path / "BUILD").write_text("v0.1.2 abc123 2026-12-04\n", encoding="utf-8")
    monkeypatch.setattr(build_info, "PACKAGE_DIR", tmp_path)
    build_info.build_id.cache_clear()
    try:
        assert build_info.build_id() == "v0.1.2 abc123 2026-12-04"
    finally:
        build_info.build_id.cache_clear()


def test_sonda_versao_nao_validada_nao_abre_sessao(tmp_path: Path) -> None:
    from pydantic import BaseModel

    from sdqe.llm.claude_cli import ClaudeCLI, LLMError

    class Eco(BaseModel):
        status: str

    exe, log = _fake(tmp_path, "ok", version="9.9.9")
    cli = ClaudeCLI(executable=exe, timeout_s=30, parent_env={"PATH": "/usr/bin:/bin"})
    with pytest.raises(LLMError):
        cli.ask("dado", Eco, task="t")
    rec = cli.calls[-1]
    assert rec.preventive
    assert not rec.session_opened
    assert not rec.prompt_sent
    assert _sent(log) == []
    assert frozenset({"2.1.336"}) == isolamento.VALIDATED_CLI_VERSIONS


# ------------------------------------------------------------------ 5. cobertura e governança


def test_qualificada_nao_e_oficial_no_gate(app_python: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    p = str(app_python)
    assert main(["--projeto", p, "qualificar", "--repeticoes", "1"]) in (0, 1)
    capsys.readouterr()
    assert main(["--projeto", p, "ciclo", "--sem-ia"]) == 0
    out = capsys.readouterr().out
    cov = _coverage(app_python)
    assert cov.origin_counts["qualificada"] > 0
    assert "qualificados pelo SDQE" in out
    assert cov.suite == "experimental"
    assert main(["--projeto", p, "ciclo", "--sem-ia", "--exigir-oficial"]) == 1


def test_qualificacao_perde_valor_se_o_teste_muda(app_python: Path) -> None:
    p = str(app_python)
    main(["--projeto", p, "qualificar", "--repeticoes", "1"])
    for f in (app_python / "tests" / "sdqe").glob("test_*.py"):
        f.write_text(f.read_text("utf-8") + "\n# alterado\n", encoding="utf-8")
    main(["--projeto", p, "ciclo", "--sem-ia"])
    assert _coverage(app_python).origin_counts.get("qualificada", 0) == 0


def test_gate_nao_aceita_cobertura_nao_medida(app_python: Path) -> None:
    assert (
        main(
            [
                "--projeto",
                str(app_python),
                "ciclo",
                "--sem-ia",
                "--sem-execucao",
                "--exigir-oficial",
            ]
        )
        == 1
    )


# ------------------------------------------------------------------ 3. embutidos do CLI

_LOG_BASE = (
    "[DEBUG] claude.ai connectors disabled\n"
    "[DEBUG] hooks module cc-plugin-agents-md@builtin loaded (native, environment 1, tier "
    "builtin); events: session.start,prompt.context\n"
    "[DEBUG] Registered 0 hooks from 4 plugins\n"
    "[DEBUG] Loaded 0 unique skills (0 unconditional)\n"
    "[DEBUG] hooks module cc-plugin-agents-md@builtin prompt.context settled in 2.2ms\n"
)


def test_agents_md_embutido_com_memoria_de_projeto_desligada_e_aceito() -> None:
    log = (
        _LOG_BASE
        + "[DEBUG] $.fs.ancestors (cc-plugin-agents-md): project memory is off or waits for trust\n"
    )
    bad, unsure = isolamento.inspect_debug(log)
    assert bad == []
    assert [f.code for f in unsure if f.code.startswith("contexto")] == []


def test_agents_md_embutido_sem_confirmar_memoria_desligada_e_inconclusivo() -> None:
    bad, unsure = isolamento.inspect_debug(_LOG_BASE)
    assert bad == []
    assert "contexto_de_projeto_nao_confirmado" in [f.code for f in unsure]


def test_revisao_semantica_bloqueada_aparece_como_bloqueada(
    app_python: Path, tmp_path: Path, capsys
) -> None:  # type: ignore[no-untyped-def]
    app, _ = _app(app_python, tmp_path, "ok", version="2.1.281")
    main(["--projeto", str(app), "analisar"])
    out = capsys.readouterr().out
    assert "revisão semântica bloqueada (nenhum dado do projeto enviado)" in out
    assert "revisão semântica falhou" not in out


def test_benchmark_nao_conta_bloqueio_preventivo_como_chamada(
    app_python: Path, tmp_path: Path
) -> None:
    from sdqe import benchmark
    from sdqe.llm.claude_cli import ClaudeCLI
    from sdqe.project import Project

    exe, _ = _fake(tmp_path, "ok", version="2.1.281")
    cli = ClaudeCLI(executable=exe, timeout_s=30, parent_env={"PATH": "/usr/bin:/bin"})
    out = benchmark._one(Project.load(app_python), 0, cli)
    assert out.llm_calls == 0
    assert out.invalid_json == 0


def test_evidencia_de_sobrevivente_da_mutacao_da_spec_sem_corte() -> None:
    from types import SimpleNamespace

    from sdqe.pipeline import _spec_mutation_lines

    longa = "a spec original não decide o caso " * 10 + "FIM-DA-EVIDENCIA"
    m = SimpleNamespace(
        suite="experimental",
        score_display="N/A",
        killed=0,
        survived=1,
        invalid=0,
        equivalent=0,
        indeterminate=0,
        not_measured=0,
        unclassified=0,
        originals_intact=True,
        suite_note="nota",
        survivor_proposals=[
            SimpleNamespace(mutant_id="SM-1", status="lacuna_na_spec", file=None, evidence=longa)
        ],
        mutants=[],
    )
    assert any(ln.endswith("FIM-DA-EVIDENCIA") for ln in _spec_mutation_lines(m))  # type: ignore[arg-type]
