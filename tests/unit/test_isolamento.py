"""Isolamento do agente de IA (P-01): perfil, ambiente, detectores e sonda na mesma sessão.

O CLI real não é chamado aqui: um executável falso fala o protocolo stream-json e escreve o
log de depuração. Os trechos de log em ``tests/fixtures/isolamento`` vêm do laboratório.
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

import pytest
from pydantic import BaseModel

from sdqe.contracts import RunManifest
from sdqe.llm import isolamento, registro
from sdqe.llm.claude_cli import ClaudeCLI, LLMError, diagnose, from_config
from sdqe.project import LLMConfig

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "isolamento"
CLEAN_INIT = {
    "type": "system",
    "subtype": "init",
    "tools": ["StructuredOutput"],
    "mcp_servers": [],
    "skills": [],
    "slash_commands": [],
    "plugins": [{"name": "agents-md", "path": "builtin"}],
    "model": "claude-teste-1",
}

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="CLI falso usa shebang")


class Eco(BaseModel):
    status: str


# ------------------------------------------------------------------ detectores


def test_log_limpo_nao_tem_achados() -> None:
    bad, unsure = isolamento.inspect_debug((FIX / "limpo.log").read_text(encoding="utf-8"))
    assert bad == []
    assert unsure == []


def test_log_violado_aponta_mcp_hooks_e_skills() -> None:
    bad, _ = isolamento.inspect_debug((FIX / "violado.log").read_text(encoding="utf-8"))
    codes = {f.code: f.detail for f in bad}
    assert codes["conexao_mcp"] == "canario_projeto, canario_usuario"
    assert "SessionStart" in codes["hook_nao_autorizado"]
    assert "UserPromptSubmit" in codes["hook_nao_autorizado"]
    assert "skills_carregadas_log" in codes


def test_falso_positivo_mcp_server_not_added() -> None:
    text = "x Artifacts MCP server not added: remote_session\nx [claudeai-mcp] Disabled via env\n"
    assert isolamento.inspect_debug(text) == ([], [])


def test_log_vazio_ou_sem_registro_e_inconclusivo() -> None:
    assert isolamento.inspect_debug("")[1][0].code == "log_vazio"
    _, unsure = isolamento.inspect_debug("qualquer linha\n")
    assert unsure[0].code == "conectores_claudeai_sem_registro"
    bad, _ = isolamento.inspect_debug("[claudeai-mcp] Fetching connectors\n")
    assert bad[0].code == "conectores_claudeai"


@pytest.mark.parametrize(
    ("line", "code"),
    [
        ("[AdvisorTool] Server-side tool enabled", "advisor"),
        ("Registered 2 hooks from 1 plugins", "hook_de_plugin"),
        ("hooks module meu-plugin@local loaded (native)", "modulo_de_hooks_nao_embutido"),
    ],
)
def test_outros_achados(line: str, code: str) -> None:
    bad, _ = isolamento.inspect_debug(f"[claudeai-mcp] Disabled via env var\n{line}\n")
    assert [f.code for f in bad] == [code]


def test_init_com_ferramentas_e_mcp_viola() -> None:
    init = dict(
        CLEAN_INIT,
        tools=["Bash", "mcp__x__y"],
        mcp_servers=[{"name": "x"}],
        skills=["a"],
        slash_commands=["/a"],
        memory_paths=["/m"],
        plugins=[{"name": "p", "path": "/home/p"}],
    )
    codes = [f.code for f in isolamento.inspect_init(init)]
    assert codes == [
        "ferramentas_extras",
        "servidores_mcp",
        "skills_carregadas",
        "slash_commands",
        "memoria_automatica",
        "plugins_nao_embutidos",
    ]
    assert isolamento.inspect_init(CLEAN_INIT) == []
    assert isolamento.inspect_init(None) == []


def test_sessao_sem_init_e_inconclusiva() -> None:
    log = (FIX / "limpo.log").read_text(encoding="utf-8")
    check = isolamento.inspect_session([], log, expected_turns=1)
    assert check.verdict == "inconclusiva"
    assert "init_ausente" in check.describe()
    assert isolamento.inspect_session([CLEAN_INIT], log, expected_turns=1).ok


# ------------------------------------------------------------------ ambiente e perfil


def test_ambiente_minimo_sem_segredos_do_host() -> None:
    parent = {
        "PATH": "/bin",
        "HOME": "/h",
        "LC_ALL": "C",
        "GITHUB_TOKEN": "segredo",
        "CLAUDE_CODE_USE_BEDROCK": "1",
        "ENABLE_CLAUDEAI_MCP_SERVERS": "true",
        "ANTHROPIC_BASE_URL": "https://proxy.exemplo",
    }
    env = isolamento.build_env(parent, ["ANTHROPIC_BASE_URL"])
    assert "GITHUB_TOKEN" not in env
    assert "CLAUDE_CODE_USE_BEDROCK" not in env  # só com env_extra
    assert env["ANTHROPIC_BASE_URL"] == "https://proxy.exemplo"
    assert env["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"  # o valor do host é sobrescrito
    assert env["LC_ALL"] == "C"
    assert "segredo" not in json.dumps(isolamento.env_names(env))


@pytest.mark.parametrize(
    "name", ["ENABLE_CLAUDEAI_MCP_SERVERS", "CLAUDE_CONFIG_DIR", "GITHUB_TOKEN", "CLAUDECODE"]
)
def test_env_extra_nao_reintroduz_variaveis(name: str) -> None:
    with pytest.raises(isolamento.IsolationConfigError):
        isolamento.build_env({}, [name])
    with pytest.raises(ValueError, match=name):
        LLMConfig(env_extra=[name])


def test_perfil_tem_as_flags_validadas() -> None:
    args = isolamento.profile_args(schema_json="{}", debug_file="/d", model="m")
    for flag in (
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--setting-sources",
        "--debug-file",
    ):
        assert flag in args
    assert args[args.index("--tools") + 1] == ""
    assert args[args.index("--disallowed-tools") + 1] == "mcp__*"
    assert args[-2:] == ["--model", "m"]
    assert "--bare" not in args  # OAuth continua o padrão
    assert "<schema>" not in registro.PROFILE_FLAGS


def test_versao() -> None:
    assert isolamento.parse_version("2.1.336 (Claude Code)") == "2.1.336"
    assert isolamento.parse_version("sem versão") is None
    assert isolamento.cli_version("/caminho/que/nao/existe", {}) is None
    assert isolamento.policy_refusal(
        "Error: You cannot use --strict-mcp-config when an enterprise MCP config is present"
    )


# ------------------------------------------------------------------ CLI falso

FAKE = r"""#!{python}
import json, sys
MODE = {mode!r}
LOG = {log!r}
args = sys.argv[1:]
if args == ["--version"]:
    print({version!r} + " (Claude Code)")
    sys.exit(0)
if MODE == "politica":
    sys.stderr.write("Error: You cannot use --strict-mcp-config when an enterprise MCP "
                     "config is present\n")
    sys.exit(1)
debug = args[args.index("--debug-file") + 1]
clean = open({limpo!r}, encoding="utf-8").read()
dirty = open({violado!r}, encoding="utf-8").read()
with open(debug, "w", encoding="utf-8") as fh:
    fh.write(dirty if MODE == "violada_sonda" else clean)
init = {init!r}
turn = 0
for line in sys.stdin:
    msg = json.loads(line)
    turn += 1
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(msg["message"]["content"] + "\n")
    if MODE == "violada_resposta" and turn == 2:
        with open(debug, "a", encoding="utf-8") as fh:
            fh.write(dirty)
    if MODE == "sem_init" and turn == 1:
        pass
    else:
        print(json.dumps(init), flush=True)
    if MODE == "auth":
        res = {{"type": "result", "subtype": "success", "is_error": True,
                "result": "Not logged in. Please run /login"}}
    elif MODE == "auth_vaza":
        res = {{"type": "result", "subtype": "success", "is_error": True,
                "result": "Failed to authenticate. OAuth token sk-ant-segredo0123456789abcdef expired"}}
    else:
        res = {{"type": "result", "subtype": "success", "is_error": False,
                "structured_output": {{"status": "ok"}}, "total_cost_usd": 0.002,
                "modelUsage": {{"claude-teste-1": {{"inputTokens": 10, "outputTokens": 5,
                  "cacheReadInputTokens": 100, "cacheCreationInputTokens": 3,
                  "costUSD": 0.002, "costBasis": "list"}}}}}}
    print(json.dumps(res), flush=True)
"""


def _fake(tmp_path: Path, mode: str, version: str = "2.1.336") -> tuple[str, Path]:
    exe = tmp_path / f"claude-{mode}"
    log = tmp_path / f"recebido-{mode}.txt"
    exe.write_text(
        FAKE.format(
            python=sys.executable,
            mode=mode,
            log=str(log),
            version=version,
            limpo=str(FIX / "limpo.log"),
            violado=str(FIX / "violado.log"),
            init=CLEAN_INIT,
        ),
        encoding="utf-8",
    )
    exe.chmod(0o755)
    return str(exe), log


def _cli(exe: str, **kw: object) -> ClaudeCLI:
    return ClaudeCLI(executable=exe, timeout_s=30, parent_env={"PATH": "/usr/bin:/bin"}, **kw)  # type: ignore[arg-type]


def _sent(log: Path) -> list[str]:
    return log.read_text(encoding="utf-8").splitlines() if log.is_file() else []


def test_sessao_isolada_envia_sonda_e_depois_o_prompt(tmp_path: Path) -> None:
    exe, log = _fake(tmp_path, "ok")
    cli = _cli(exe, model="sonnet")
    assert cli.ask("DADO-DO-PROJETO", Eco, task="t").status == "ok"
    assert _sent(log) == [isolamento.PROBE_PROMPT, "DADO-DO-PROJETO"]
    rec = cli.calls[-1]
    assert rec.ok
    assert rec.isolation == "isolada"
    assert rec.cli_version == "2.1.336"
    assert rec.model_init == "claude-teste-1"
    assert rec.models["claude-teste-1"].cache_read_tokens == 100
    assert "GITHUB_TOKEN" not in cli.last_env_names
    summary = registro.usage_summary(cli, {0: "analysis"})
    assert summary is not None
    assert summary.models_effective == ["claude-teste-1"]
    assert summary.model_requested == "sonnet"
    assert summary.by_step["analysis"]["chamadas"] == 1
    iso = registro.isolation_summary(cli)
    assert iso.verdict == "isolada"
    text = "\n".join(registro.console_lines(summary, iso))
    assert "não é garantia absoluta" in text
    assert "tokens entrada 113, saída 5" in text


def test_violacao_na_sonda_nao_envia_dados_e_bloqueia(tmp_path: Path) -> None:
    exe, log = _fake(tmp_path, "violada_sonda")
    cli = _cli(exe)
    with pytest.raises(LLMError) as exc:
        cli.ask("DADO-DO-PROJETO", Eco, task="t")
    assert exc.value.code == "isolamento_violado"
    assert "nenhum dado do projeto foi enviado" in exc.value.message
    assert _sent(log) == [isolamento.PROBE_PROMPT]
    assert len(cli.calls) == 1  # sem nova tentativa
    with pytest.raises(LLMError):
        cli.ask("OUTRO-DADO", Eco, task="t2")
    assert _sent(log) == [isolamento.PROBE_PROMPT]  # bloqueio pegajoso
    assert cli.calls[-1].attempt == 0
    iso = registro.isolation_summary(cli)
    assert iso.verdict == "violada"
    assert any(f["code"] == "conexao_mcp" for f in iso.findings)
    lines = registro.console_lines(None, iso)
    assert any("VIOLADA" in ln for ln in lines)
    assert any("sdqe diagnosticar" in ln for ln in lines)


def test_violacao_na_resposta_descarta_resultado(tmp_path: Path) -> None:
    exe, _ = _fake(tmp_path, "violada_resposta")
    cli = _cli(exe)
    with pytest.raises(LLMError) as exc:
        cli.ask("dado", Eco, task="t")
    assert exc.value.code == "isolamento_violado"
    assert "resposta foi descartada" in exc.value.message


def test_sem_init_na_sonda_e_inconclusivo(tmp_path: Path) -> None:
    exe, log = _fake(tmp_path, "sem_init")
    cli = _cli(exe)
    with pytest.raises(LLMError) as exc:
        cli.ask("DADO-DO-PROJETO", Eco, task="t")
    assert exc.value.code == "isolamento_inconclusivo"
    assert "DADO-DO-PROJETO" not in _sent(log)
    assert registro.isolation_summary(cli).verdict == "inconclusiva"


def test_politica_da_organizacao_para_a_ia(tmp_path: Path) -> None:
    exe, log = _fake(tmp_path, "politica")
    cli = _cli(exe)
    with pytest.raises(LLMError) as exc:
        cli.ask("DADO-DO-PROJETO", Eco, task="t")
    assert exc.value.code == "isolamento_politica_organizacao"
    assert "não contorna" in exc.value.message
    assert _sent(log) == []
    assert registro.isolation_summary(cli).verdict == "bloqueada"


@pytest.mark.parametrize("version", ["2.1.281", "9.9.9"])
def test_versao_nao_validada_nao_chama_a_ia(tmp_path: Path, version: str) -> None:
    exe, log = _fake(tmp_path, "ok", version=version)
    cli = _cli(exe)
    with pytest.raises(LLMError) as exc:
        cli.ask("DADO-DO-PROJETO", Eco, task="t")
    assert exc.value.code == "cli_versao_nao_validada"
    assert _sent(log) == []
    assert registro.isolation_summary(cli).verdict == "bloqueada"


def test_erro_de_autenticacao_e_acionavel(tmp_path: Path) -> None:
    exe, _ = _fake(tmp_path, "auth")
    cli = _cli(exe)
    with pytest.raises(LLMError) as exc:
        cli.ask("dado", Eco, task="t")
    assert exc.value.code == "cli_autenticacao"
    assert "claude auth login" in exc.value.message
    assert len(cli.calls) == 1


def test_diagnostico_usa_so_dado_sintetico(tmp_path: Path) -> None:
    exe, log = _fake(tmp_path, "ok")
    keep = tmp_path / "diag" / "debug.log"
    rec, err = diagnose(_cli(exe), keep)
    assert err is None
    assert rec.isolation == "isolada"
    assert set(_sent(log)) == {isolamento.PROBE_PROMPT}
    assert keep.is_file()
    assert (keep.stat().st_mode & 0o777) == 0o600
    assert registro.isolation_summary_from(rec, err).verdict == "isolada"
    exe2, _ = _fake(tmp_path, "violada_sonda")
    rec2, err2 = diagnose(_cli(exe2))
    assert err2 is not None
    assert registro.isolation_summary_from(rec2, err2).verdict == "violada"


def test_from_config_e_resumo_sem_ia() -> None:
    cli = from_config(LLMConfig(timeout_s=10, env_extra=["ANTHROPIC_BASE_URL"], executable="x"))
    assert cli.env_extra == ["ANTHROPIC_BASE_URL"]
    assert cli.executable == "x"
    assert registro.usage_summary(object(), {}) is None
    assert registro.isolation_summary(None).verdict == "nao_usada"
    assert registro.console_lines(None, None) == []


def test_manifest_aceita_os_novos_blocos() -> None:
    schema = RunManifest.model_json_schema()
    for key in ("llm", "ai_isolation", "test_isolation", "sdqe_build"):
        assert key in schema["properties"]
    assert "não é sandbox" in textwrap.dedent(json.dumps(schema, ensure_ascii=False))


# ------------------------------------------------------------------ comandos


def _with_cli(app: Path, exe: str) -> None:
    cfg_path = app / "sdqe.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["llm"] = {"executable": exe, "timeout_s": 30}
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")


def test_comando_diagnosticar(app_python: Path, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    from sdqe.cli import main

    exe, log = _fake(tmp_path, "ok")
    _with_cli(app_python, exe)
    assert main(["--projeto", str(app_python), "diagnosticar"]) == 0
    out = capsys.readouterr().out
    assert "Resultado: isolada" in out
    assert "Variáveis repassadas (só nomes): " in out
    assert "PATH" in out.split("Variáveis repassadas (só nomes): ")[1].splitlines()[0]
    assert "não é garantia absoluta" in out
    assert set(_sent(log)) == {isolamento.PROBE_PROMPT}
    bad, _ = _fake(tmp_path, "violada_sonda")
    _with_cli(app_python, bad)
    keep = tmp_path / "log" / "d.log"
    assert main(["--projeto", str(app_python), "diagnosticar", "--guardar-log", str(keep)]) == 1
    out = capsys.readouterr().out
    assert "Resultado: violada" in out
    assert "trate como sensível" in out
    assert main(["--projeto", str(app_python), "diagnosticar", "--avisar"]) == 0
    assert "só informativo" in capsys.readouterr().out
    _with_cli(app_python, str(tmp_path / "nao-existe"))
    assert main(["--projeto", str(app_python), "diagnosticar"]) == 2


def test_ciclo_com_isolamento_violado_para_a_ia_e_segue_sem_ela(  # type: ignore[no-untyped-def]
    app_python: Path, tmp_path: Path, capsys
) -> None:
    from sdqe.cli import main

    exe, log = _fake(tmp_path, "violada_sonda")
    _with_cli(app_python, exe)
    assert main(["--projeto", str(app_python), "analisar"]) == 2
    out = capsys.readouterr().out
    assert "Isolamento da IA (Claude CLI 2.1.336): VIOLADA" in out
    assert "Etapas não concluídas: analysis (parcial), analysis_semantic (bloqueado)" in out
    assert "isolamento_violado" in out
    assert "Cobertura: não medida" in out
    assert _sent(log) == [isolamento.PROBE_PROMPT]  # nenhum texto da spec saiu
    run = json.loads((app_python / ".sdqe" / "ultima-execucao.json").read_text("utf-8"))
    manifest = RunManifest.model_validate_json(
        (app_python / run["dir"] / "manifest.json").read_text("utf-8")
    )
    assert manifest.steps["analysis"] == "parcial"
    assert manifest.steps["analysis_semantic"] == "bloqueado"  # parou na sonda, antes dos dados
    assert manifest.ai_isolation is not None
    assert manifest.ai_isolation.verdict == "violada"
    assert manifest.llm is not None
    assert manifest.llm.failures >= 1
    assert manifest.llm.calls_detail[0].step == "analysis"
    assert manifest.test_isolation.mechanism == "restricted_env"
    assert manifest.sdqe_build
