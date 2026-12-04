"""Identificação do build instalado (P-14): versão + commit, para saber o que está rodando.

Ordem: arquivo ``BUILD`` gravado pelo instalador ao lado do pacote; commit do checkout git
quando instalado em modo editável; senão ``desconhecido``.
"""

from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

from sdqe import __version__

PACKAGE_DIR = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def build_id() -> str:
    stamp = PACKAGE_DIR / "BUILD"
    if stamp.is_file():
        text = stamp.read_text(encoding="utf-8").strip()
        if text:
            return text.splitlines()[0][:80]
    cmd = ["git", "-C", str(PACKAGE_DIR), "describe", "--always", "--dirty", "--abbrev=12"]
    try:
        # git do PATH só para identificar o checkout (instalação editável).
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return "desconhecido"
    commit = out.stdout.strip()
    return f"git {commit}" if out.returncode == 0 and commit else "desconhecido"


def version_text() -> str:
    return f"sdqe {__version__} (build {build_id()})"
