"""AC-002 e AC-190: regressões que só tinham validação manual ganham teste automatizado.

HIST-012 (instalador mostra a autenticação sem segredo), D-16 (dica de ``llm.env_extra``),
HIST-027 / AC-190 (ZIP reprodutível com BUILD). Instalação limpa, reinstalação e Quickstart
(HIST-013, HIST-028) precisam de rede para o pip: validação real em ``evidence/m6/``.
Resíduos em ``~/.claude/projects`` (HIST-008) só com o CLI real: ``tests/integration/
test_live_cli.py::test_ciclo_real_nao_deixa_residuos``.
"""

from __future__ import annotations

# ruff: noqa: S607 - git, bash e zip vêm do PATH do ambiente de teste
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from test_isolamento import Eco, _cli, _fake

from sdqe import instalacao
from sdqe.llm.claude_cli import LLMError

ROOT = Path(__file__).resolve().parents[2]

# ------------------------------------------------------------------ HIST-012


STATUS_COM_DADOS = {
    "loggedIn": True,
    "authMethod": "claude.ai",
    "email": "pessoa@exemplo.invalid",
    "orgName": "Organização Fictícia",
    "orgId": "org-0000-fict",
    "apiKey": "sk-ant-fict0123456789abcdef",
    "token": "tok-fict-0123456789",
}


def test_instalador_mostra_autenticacao_sem_segredo() -> None:
    lines = instalacao.auth_lines(json.dumps(STATUS_COM_DADOS))
    text = "\n".join(lines)
    assert "Autenticado: sim (método: claude.ai)" in text
    for value in ("pessoa@exemplo", "Fictícia", "org-0000", "sk-ant", "tok-fict"):
        assert value not in text


def test_instalador_sem_login_sugere_o_comando() -> None:
    text = "\n".join(instalacao.auth_lines(json.dumps({"loggedIn": False})))
    assert "Autenticado: não" in text
    assert "claude auth login" in text


@pytest.mark.parametrize("raw", ["", "não é json", "[1, 2]"])
def test_instalador_status_ilegivel(raw: str) -> None:
    assert instalacao.auth_lines(raw) == ["Autenticação: não foi possível ler `claude auth status`"]


def test_instalador_avisa_versao_nao_validada() -> None:
    assert instalacao.version_warning("9.9.9 (Claude Code)") is not None
    assert instalacao.version_warning("") is not None
    assert instalacao.version_warning("2.1.336 (Claude Code)") is None


def test_instalador_usa_o_modulo(tmp_path: Path) -> None:
    script = (ROOT / "scripts" / "instalar.sh").read_text("utf-8")
    assert "-m sdqe.instalacao auth" in script
    assert "-m sdqe.instalacao versao" in script
    out = subprocess.run(
        [sys.executable, "-m", "sdqe.instalacao", "auth"],
        input=json.dumps(STATUS_COM_DADOS),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "Autenticado: sim" in out
    assert "pessoa@exemplo" not in out


# ------------------------------------------------------------------ D-16


def test_falha_de_autenticacao_com_env_extra_aponta_a_chave(tmp_path: Path) -> None:
    exe, _ = _fake(tmp_path, "auth_vaza")
    cli = _cli(exe, env_extra=["ANTHROPIC_API_KEY"])
    with pytest.raises(LLMError) as exc:
        cli.ask("dado", Eco, task="t")
    assert exc.value.code == "cli_autenticacao"
    assert "llm.env_extra" in exc.value.message
    assert "sk-ant-segredo" not in exc.value.message + (exc.value.detail or "")


# ------------------------------------------------------------------ AC-190 / HIST-027


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.skipif(
    shutil.which("zip") is None or shutil.which("git") is None, reason="zip e git necessários"
)
def test_empacotamento_reprodutivel(tmp_path: Path) -> None:
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(ROOT), str(clone)], check=True)
    zips = []
    for n in (1, 2):
        out = tmp_path / f"dist{n}"
        subprocess.run(
            ["bash", "scripts/empacotar.sh", str(out)], cwd=clone, check=True, capture_output=True
        )
        (z,) = out.glob("sdqe-*.zip")
        zips.append(z)
        line = (out / f"{z.name}.sha256").read_text("utf-8").split()
        assert line == [_sha(z), z.name]
    assert _sha(zips[0]) == _sha(zips[1])
    with zipfile.ZipFile(zips[0]) as zf:
        names = zf.namelist()
        build = next(n for n in names if n.endswith("src/sdqe/BUILD"))
        commit = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=clone,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        assert commit in zf.read(build).decode("utf-8")
        assert not any("/.git/" in n or n.endswith(".env") for n in names)


def test_empacotamento_recusa_arvore_suja(tmp_path: Path) -> None:
    if shutil.which("git") is None:
        pytest.skip("git necessário")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(ROOT), str(clone)], check=True)
    (clone / "README.md").write_text("alterado\n", "utf-8")
    res = subprocess.run(
        ["bash", "scripts/empacotar.sh", str(tmp_path / "d")],
        cwd=clone,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 2
    assert "não commitadas" in res.stderr


# ------------------------------------------------------------------ OBS-WIN-01


def test_atalho_cmd_do_windows_nao_e_chamado(tmp_path: Path) -> None:
    shim = tmp_path / "claude.cmd"
    shim.write_text("@echo off\n", "utf-8")
    shim.chmod(0o755)
    cli = _cli(str(shim))
    with pytest.raises(LLMError) as exc:
        cli.ask("dado", Eco, task="t")
    assert exc.value.code == "cli_shim_windows"
    assert "claude.exe" in exc.value.message
