"""Integração genérica por comando: execução, coleta, geração guiada por exemplo e mutação.

O executor real usado aqui é o ``node --test`` chamado como comando qualquer, para provar
que o núcleo não depende de regras de linguagem. As apps são fixtures simuladas.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

from sdqe.adapters import CommandAdapter, CommandConfig, get_adapter
from sdqe.contracts import MutationStatus, TestOutcome
from sdqe.mutation.engine import run_mutations
from sdqe.mutation.operators import mutations_for
from sdqe.pipeline import build_context
from sdqe.project import ConfigError, Project

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")


def _node_command(**extra: object) -> dict[str, object]:
    cfg: dict[str, object] = {
        "language": "TypeScript",
        "run": [
            "node",
            "--test",
            "--test-reporter=junit",
            "--test-reporter-destination=relatorios/junit.xml",
            "test/**/*.test.ts",
        ],
        "junit_reports": ["relatorios/*.xml"],
        "source_suffixes": [".ts"],
        "test_file": "sdqe-{id}.test.ts",
        "example_test": "test/sdqe/sdqe-rf-001.test.ts",
    }
    cfg.update(extra)
    return cfg


def _as_command_project(app: Path, **extra: object) -> Project:
    cfg = json.loads((app / "sdqe.json").read_text(encoding="utf-8"))
    cfg["adapter"] = "comando"
    cfg["command"] = _node_command(**extra)
    (app / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    (app / "relatorios").mkdir(exist_ok=True)
    return Project.load(app)


def test_config_exige_bloco_command(tmp_path: Path) -> None:
    (tmp_path / "sdqe.json").write_text(
        json.dumps(
            {
                "spec": "s.md",
                "adapter": "comando",
                "source_paths": ["src"],
                "generated_tests_dir": "t",
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="command"):
        Project.load(tmp_path)
    with pytest.raises(ValueError, match="command"):
        get_adapter("comando")


def test_nomes_e_arquivos_de_teste() -> None:
    cfg = CommandConfig.model_validate(
        {
            "language": "Kotlin",
            "run": ["sh", "./gradlew", "test"],
            "junit_reports": ["build/test-results/test/*.xml"],
            "source_suffixes": [".kt"],
            "test_file": "Sdqe{Id}Test.kt",
            "guidance": "Use kotlin.test.",
        }
    )
    ad = CommandAdapter(config=cfg)
    assert ad.test_file_name("RF-001") == "Sdqe" + "Rf001Test.kt"
    assert ad.is_test_file(Path("src/test/kotlin/a/BTest.kt"))
    assert not ad.is_test_file(Path("src/main/kotlin/a/B.kt"))
    assert ad.comment_prefix() == "//"
    assert "build" in ad.ignored_dirs()
    assert "Kotlin" in ad.generation_guidance()
    assert "kotlin.test" in ad.generation_guidance()
    assert ad.check_syntax(Path("qualquer.kt")) is None
    assert ad.with_timeout(5).timeout_s == 5
    assert ad.timeout_s == 300


def test_sem_relatorio_novo_nao_le_relatorio_antigo(tmp_path: Path) -> None:
    old = tmp_path / "out" / "velho.xml"
    old.parent.mkdir()
    old.write_text('<testsuite><testcase name="CA-001 x"/></testsuite>', encoding="utf-8")
    import os

    os.utime(old, (1, 1))
    cfg = CommandConfig(
        language="qualquer",
        run=[sys.executable, "-c", "print('compilou nada')"],
        junit_reports=["out/*.xml"],
        source_suffixes=[".x"],
        test_file="t_{id}.x",
        syntax_check=[sys.executable, "-c", "import sys; sys.exit(1)", "{file}"],
    )
    ad = CommandAdapter(config=cfg)
    rep = ad.run(tmp_path, ["t"])
    assert rep.results == []
    assert [e.code for e in rep.errors] == ["executor_sem_relatorio"]
    assert "compilou nada" in (rep.errors[0].detail or "")
    f = tmp_path / "t_rf001.x"
    f.write_text("x", encoding="utf-8")
    ids, err = ad.collect(tmp_path, f)
    assert ids == []
    assert err is not None
    assert "compilou nada" in err
    assert ad.check_syntax(f) == "erro de sintaxe"


def test_relatorio_invalido_vira_erro(tmp_path: Path) -> None:
    script = "open('out/r.xml','w').write('<quebrado')"
    (tmp_path / "out").mkdir()
    ad = CommandAdapter(
        config=CommandConfig(
            language="x",
            run=[sys.executable, "-c", script],
            junit_reports=["out/*.xml"],
            source_suffixes=[".x"],
            test_file="t.x",
        )
    )
    rep = ad.run(tmp_path, [])
    assert [e.code for e in rep.errors] == ["junit_invalido"]


@needs_node
def test_executa_coleta_e_orienta_pelo_exemplo(app_ts: Path) -> None:
    project = _as_command_project(app_ts)
    ctx = build_context(app_ts, "ciclo", use_llm=False)
    ad = ctx.adapter
    assert isinstance(ad, CommandAdapter)
    assert ad.test_file_name("RF-001") == "sdqe-rf001.test.ts"
    rep = ad.run(app_ts, project.test_paths)
    by = {r.name: r for r in rep.results}
    assert by["CA-001 recusa acima do estoque"].outcome is TestOutcome.PASSED
    assert by["CA-001 recusa acima do estoque"].criterion_ids == ["CA-001"]
    assert rep.global_success is True
    ids, err = ad.collect(app_ts, app_ts / "test" / "sdqe" / "sdqe-rf-001.test.ts")
    assert err is None
    assert "CA-002 aceita igual ao estoque" in ids
    guidance = ad.generation_guidance()
    assert "node:test" in guidance  # veio do teste de exemplo, não de regra fixa
    assert "nunca como fonte de valores esperados" in guidance


@needs_node
def test_mutacao_generica_familia_c(app_ts: Path) -> None:
    project = _as_command_project(app_ts)
    ad = get_adapter("comando", command=project.config.command)
    rep = run_mutations(project, ad)
    assert rep.reference_passed
    assert rep.originals_intact
    assert rep.killed > 0
    assert any(m.status is MutationStatus.SURVIVED for m in rep.mutants)


def test_mutacao_nao_suportada(app_ts: Path) -> None:
    project = _as_command_project(app_ts, mutation="nenhuma")
    ad = get_adapter("comando", command=project.config.command)
    rep = run_mutations(project, ad)
    assert rep.mutants == []
    assert rep.score is None
    assert [e.code for e in rep.errors] == ["mutacao_nao_suportada"]


def test_lexico_familia_c_ignora_texto_bruto_kotlin() -> None:
    src = (
        'fun f(a: Int): Boolean {\n    val s = """\n  a >= 1 && true\n"""\n'
        "    return a >= 10 && s.isNotEmpty()\n}\n"
    )
    muts = mutations_for("familia-c", src, "F.kt")
    assert {m.line for m in muts} == {5}
    assert {m.family for m in muts} == {"comparador", "logico", "limite_numerico"}
    assert mutations_for("nenhuma", src, "F.kt") == []


def test_cli_iniciar_comando_gera_config_valida(tmp_path: Path) -> None:
    from sdqe.cli import main

    assert main(["--projeto", str(tmp_path), "iniciar", "--integracao", "comando"]) == 0
    project = Project.load(tmp_path)
    assert project.config.command is not None
    assert project.config.command.junit_reports == ["build/test-results/test/*.xml"]


def test_mutar_sai_com_1_quando_a_referencia_falha(app_ts: Path) -> None:
    from sdqe.cli import main

    _as_command_project(app_ts, run=[sys.executable, "-c", "raise SystemExit(1)"])
    assert main(["--projeto", str(app_ts), "mutar"]) == 1


def _cfg(script: str) -> CommandConfig:
    return CommandConfig(
        language="x",
        run=[sys.executable, "-c", script],
        junit_reports=["out/*.xml"],
        source_suffixes=[".x"],
        test_file="t_{id}.x",
    )


def test_relatorio_do_mesmo_segundo_de_outra_chamada_nao_conta(tmp_path: Path) -> None:
    """Bug achado num projeto Node de ensaio: o relatório da coleta anterior, gravado menos de 1 s
    antes, era lido como resultado da execução seguinte, que não rodou nada."""
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "r.xml").write_text(
        '<testsuite><testcase name="CA-001 velho"/></testsuite>', encoding="utf-8"
    )
    rep = CommandAdapter(config=_cfg("print('nenhum teste encontrado')")).run(tmp_path, [])
    assert rep.results == []
    assert [e.code for e in rep.errors] == ["executor_sem_relatorio"]


def test_codigo_de_saida_diferente_de_zero_nao_e_sucesso(tmp_path: Path) -> None:
    (tmp_path / "out").mkdir()
    script = (
        "import sys; open('out/r.xml','w').write("
        "'<testsuite><testcase name=\"CA-001 ok\"/></testsuite>'); sys.exit(1)"
    )
    rep = CommandAdapter(config=_cfg(script)).run(tmp_path, [])
    assert [r.outcome for r in rep.results] == [TestOutcome.PASSED]
    assert [e.code for e in rep.errors] == ["executor_saiu_com_erro"]
    assert rep.global_success is False


def test_coleta_reconhece_nome_com_prefixo_do_describe(tmp_path: Path) -> None:
    """jest-junit grava 'describe + título' no nome do caso, sem o arquivo."""
    (tmp_path / "out").mkdir()
    script = (
        "open('out/r.xml','w').write('<testsuite><testcase classname=\"RF-003 Servico\" "
        'name="RF-003 Servico CA-024 carrega os itens iniciais"/></testsuite>\')'
    )
    f = tmp_path / "t_rf003.x"
    f.write_text("test('CA-024 carrega os itens iniciais', () => {})", encoding="utf-8")
    ids, err = CommandAdapter(config=_cfg(script)).collect(tmp_path, f)
    assert err is None
    assert ids == ["RF-003 Servico CA-024 carrega os itens iniciais"]
