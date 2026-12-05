"""Human Override CA-045: o modelo de CI consultivo nunca mostra "aprovado com exceções" como
"aprovado". O passo do YAML é extraído e executado com um `sdqe` falso (sem rede, sem IA)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

YML = Path(__file__).resolve().parents[2] / "exemplos" / "ci" / "sdqe-consultivo.yml"


def _find_bash() -> str | None:
    """Um bash que funcione. No Windows, `bash` no PATH pode ser o stub do WSL sem
    distribuição (System32), então o Git Bash vem primeiro e cada candidato é testado."""
    candidates: list[str | None] = []
    if os.name == "nt":
        git = shutil.which("git")
        if git:
            root = Path(git).resolve().parents[1]
            candidates += [str(root / "bin" / "bash.exe"), str(root / "usr" / "bin" / "bash.exe")]
    candidates.append(shutil.which("bash"))
    for cand in candidates:
        if not cand or not Path(cand).exists():
            continue
        probe = subprocess.run([cand, "-c", "exit 0"], capture_output=True, check=False)
        if probe.returncode == 0:
            return cand
    return None


BASH = _find_bash()


def _step_script() -> str:
    text = YML.read_text("utf-8")
    block = text.split("- name: SDQE ciclo (consultivo)", 1)[1].split("- name:", 1)[0]
    body = block.split("run: |", 1)[1]
    return textwrap.dedent(body)


def _run(tmp_path: Path, code: int, status: str | None) -> tuple[str, str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "sdqe"
    if status is not None:
        run_dir = tmp_path / ".sdqe" / "runs" / "20261205T000000Z-aaaaaa"
        run_dir.mkdir(parents=True)
        gate = {"code": code, "status": status, "profile": "padrao", "reasons": []}
        (run_dir / "manifest.json").write_text(json.dumps({"quality_gate": gate}), "utf-8")
    fake.write_text(f"#!/usr/bin/env bash\necho 'saida do sdqe'\nexit {code}\n", "utf-8")
    fake.chmod(0o755)
    out, summary = tmp_path / "out.txt", tmp_path / "summary.md"
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GITHUB_OUTPUT": str(out),
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    assert BASH is not None
    res = subprocess.run(
        [BASH, "-e", "-c", _step_script()],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert res.returncode == 0, res.stderr  # o job nunca barra
    return out.read_text("utf-8"), summary.read_text("utf-8"), res.stdout


@pytest.mark.skipif(BASH is None, reason="bash funcional ausente")
def test_aprovado_com_excecoes_nao_vira_aprovado(tmp_path: Path) -> None:
    out, summary, stdout = _run(tmp_path, 0, "aprovado_com_excecoes")
    assert "codigo=0" in out
    assert "gate=aprovado_com_excecoes" in out
    assert "Resultado real: aprovado com exceções" in summary
    assert "::warning title=SDQE consultivo::aprovado com exceções" in stdout


@pytest.mark.skipif(BASH is None, reason="bash funcional ausente")
def test_aprovado_integral_sem_aviso(tmp_path: Path) -> None:
    out, summary, stdout = _run(tmp_path, 0, "aprovado")
    assert "gate=aprovado\n" in out
    assert "Resultado real: aprovado (código 0)" in summary
    assert "::warning" not in stdout


@pytest.mark.skipif(BASH is None, reason="bash funcional ausente")
def test_reprovado_continua_aviso(tmp_path: Path) -> None:
    out, summary, stdout = _run(tmp_path, 1, "reprovado")
    assert "codigo=1" in out
    assert "reprovado (problemas de qualidade)" in summary
    assert "::warning" in stdout
