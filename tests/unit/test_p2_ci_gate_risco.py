"""P2 CA-P2-040: o modelo de CI com gate por risco bloqueia com código 1 ou 2, publica o resumo
por requisito e não muda o modelo consultivo. O passo do YAML roda com um `sdqe` falso."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest
from test_ci_consultivo import BASH

ROOT = Path(__file__).resolve().parents[2]
YML = ROOT / "exemplos" / "ci" / "sdqe-gate-risco.yml"


def _step() -> str:
    block = YML.read_text("utf-8").split("- name: SDQE ciclo (gate por risco)", 1)[1]
    return textwrap.dedent(block.split("- name:", 1)[0].split("run: |", 1)[1])


def _run(tmp_path: Path, code: int, status: str, risk: dict[str, object] | None):  # type: ignore[no-untyped-def]
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    run_dir = tmp_path / ".sdqe" / "runs" / "20261205T000000Z-aaaaaa"
    run_dir.mkdir(parents=True)
    gate = {"code": code, "status": status, "profile": "padrao", "reasons": []}
    (run_dir / "manifest.json").write_text(
        json.dumps({"quality_gate": gate, "risk_gate": risk}), "utf-8"
    )
    fake = bin_dir / "sdqe"
    fake.write_text(f'#!/usr/bin/env bash\necho "args: $*"\nexit {code}\n', "utf-8")
    fake.chmod(0o755)
    summary = tmp_path / "summary.md"
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GITHUB_OUTPUT": str(tmp_path / "out.txt"),
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    assert BASH is not None
    res = subprocess.run(
        [BASH, "-e", "-c", _step()],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return res, summary.read_text("utf-8")


RISK = {
    "levels": ["n"],
    "requirements": [
        {
            "requirement_id": "RF-001",
            "level": "n",
            "required": ["testes_oficiais"],
            "met": [],
            "missing": ["testes_oficiais"],
            "manual_validation": "necessaria",
        },
        {
            "requirement_id": "RF-002",
            "level": None,
            "required": [],
            "met": [],
            "missing": [],
            "manual_validation": "necessaria",
        },
    ],
}


@pytest.mark.skipif(BASH is None, reason="bash funcional ausente")
@pytest.mark.parametrize(("code", "status"), [(1, "reprovado"), (2, "incompleto")])
def test_ca_p2_040_bloqueia(tmp_path: Path, code: int, status: str) -> None:
    res, summary = _run(tmp_path, code, status, RISK)
    assert res.returncode == 1
    assert "args: ciclo --sem-ia --gate-risco" in summary
    assert "| RF-001 | n | testes_oficiais | necessaria |" in summary
    assert "| RF-002 | sem nível | nada | necessaria |" in summary
    assert "::error" in res.stdout


@pytest.mark.skipif(BASH is None, reason="bash funcional ausente")
def test_ca_p2_040_aprovado_passa(tmp_path: Path) -> None:
    res, summary = _run(tmp_path, 0, "aprovado", None)
    assert res.returncode == 0, res.stderr
    assert "aprovado pelo gate (código 0)" in summary


def test_ca_p2_040_consultivo_inalterado() -> None:
    import hashlib

    got = hashlib.sha256((ROOT / "exemplos" / "ci" / "sdqe-consultivo.yml").read_bytes())
    git = shutil.which("git")
    if git is None:
        pytest.skip("git indisponível")
    out = subprocess.run(
        [git, "show", "22c82eb:exemplos/ci/sdqe-consultivo.yml"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if out.returncode != 0:
        pytest.skip("histórico do git indisponível")
    assert got.hexdigest() == hashlib.sha256(out.stdout).hexdigest()
