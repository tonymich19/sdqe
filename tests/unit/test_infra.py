"""Contratos, saída do Claude CLI, mascaramento de segredos e confinamento ao projeto."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

import pytest
from pydantic import BaseModel, ValidationError

from sdqe.contracts import ExecutionReport, TestOutcome, TestResult
from sdqe.llm.claude_cli import ClaudeCLI, LLMError, parse_cli_output
from sdqe.project import ConfigError, Project, ProjectConfig
from sdqe.redaction import MASK, redact, redact_obj


class Eco(BaseModel):
    status: Literal["ok"]


def _env(**kw: object) -> str:
    base = {"type": "result", "subtype": "success", "is_error": False, "result": ""}
    base.update(kw)
    return json.dumps(base)


def test_cli_saida_estruturada_valida() -> None:
    value, cost = parse_cli_output(
        0, _env(structured_output={"status": "ok"}, total_cost_usd=0.01), "", Eco
    )
    assert value.status == "ok"
    assert cost == 0.01


def test_cli_fallback_para_result_texto() -> None:
    value, _ = parse_cli_output(0, _env(result='{"status": "ok"}'), "", Eco)
    assert value.status == "ok"


@pytest.mark.parametrize(
    ("code", "stdout", "stderr", "expected"),
    [
        (0, "isto não é json", "", "cli_saida_nao_json"),
        (1, "", "error: unknown option", "cli_argumentos"),
        (1, "", "boom", "cli_falhou"),
        (0, "[1, 2]", "", "cli_envelope_inesperado"),
        # Observado na etapa 2: is_error=true com subtype=success e código 1.
        (
            1,
            _env(is_error=True, result="There's an issue with the selected model"),
            "",
            "cli_modelo_inexistente",
        ),
        (1, _env(is_error=True, result="algo inesperado"), "", "cli_erro_reportado"),
        (
            1,
            _env(is_error=True, result="Not logged in. Please run /login"),
            "",
            "cli_autenticacao",
        ),
        (0, _env(result="texto livre"), "", "cli_sem_saida_estruturada"),
        (0, _env(structured_output={"status": "outro"}), "", "resposta_invalida"),
    ],
)
def test_cli_erros_mapeados(code: int, stdout: str, stderr: str, expected: str) -> None:
    with pytest.raises(LLMError) as exc:
        parse_cli_output(code, stdout, stderr, Eco)
    assert exc.value.code == expected


def test_cli_comando_sem_ferramentas_e_sem_sessao() -> None:
    cmd = ClaudeCLI(model="m").command({"type": "object"})
    assert cmd[:2] == ["claude", "-p"]
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "--no-session-persistence" in cmd
    assert cmd[cmd.index("--model") + 1] == "m"


def test_cli_ausente_nao_repete() -> None:
    cli = ClaudeCLI(executable="nao-existe-sdqe", retries=3)
    with pytest.raises(LLMError) as exc:
        cli.ask("x", Eco, task="t")
    assert exc.value.code == "cli_nao_encontrado"
    assert len(cli.calls) == 1


def test_mascara_segredos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MEU_API_TOKEN", "valor-super-secreto-123")
    text = (
        "token sk-abcdefghijklmnopqrstuvwx e ghp_abcdefghijklmnopqrstuvwxyz123456 "
        "senha=hunter2222 Authorization: Bearer abc.def.ghijklmnop "
        "env valor-super-secreto-123 AKIAABCDEFGHIJKLMNOP"
    )
    out = redact(text)
    for secret in [
        "sk-abcdef",
        "ghp_abc",
        "hunter2222",
        "abc.def.ghijklmnop",
        "valor-super-secreto-123",
        "AKIAABCDEFGHIJKLMNOP",
    ]:
        assert secret not in out
    assert out.count(MASK) >= 6
    assert redact_obj({"a": ["senha: segredo123"], "n": 1}) == {"a": [f"senha:{MASK}"], "n": 1}


def test_mensagem_obrigatoria_para_falha_e_regra_de_sucesso_global() -> None:
    with pytest.raises(ValidationError):
        TestResult(test_id="t", name="t", outcome=TestOutcome.FAILED)
    ok = TestResult(test_id="t", name="t", outcome=TestOutcome.PASSED)
    bad = TestResult(test_id="u", name="u", outcome=TestOutcome.ERROR, message="import falhou")
    with pytest.raises(ValidationError):
        ExecutionReport(
            adapter="x", command=[], exit_code=1, results=[ok, bad], global_success=True
        )
    with pytest.raises(ValidationError):
        ExecutionReport(adapter="x", command=[], exit_code=0, results=[], global_success=True)
    rep = ExecutionReport(adapter="x", command=[], exit_code=0, results=[ok], global_success=True)
    data = json.loads(rep.model_dump_json())
    assert data["schema_version"] == "1.0"
    assert data["kind"] == "execution"


def test_caminhos_fora_do_projeto_sao_recusados(tmp_path: Path) -> None:
    cfg = ProjectConfig(
        spec="../fora.md",
        adapter="python-pytest",
        source_paths=["app"],
        generated_tests_dir="tests/sdqe",
    )
    with pytest.raises(ConfigError):
        Project(tmp_path, cfg)


def test_config_invalida(tmp_path: Path) -> None:
    (tmp_path / "sdqe.json").write_text('{"spec": "a.md"}', encoding="utf-8")
    with pytest.raises(ConfigError):
        Project.load(tmp_path)
    with pytest.raises(ConfigError):
        Project.load(tmp_path / "nao-existe")


def test_ambiente_restrito_remove_segredos_e_mantem_o_resto() -> None:
    from sdqe.adapters.base import restricted_env

    env = restricted_env(
        {
            "PATH": "/bin",
            "ANTHROPIC_API_KEY": "x",
            "GH_TOKEN": "y",
            "HOME": "/h",
            "DB_PASSWORD": "z",
        }
    )
    assert env == {"PATH": "/bin", "HOME": "/h"}
