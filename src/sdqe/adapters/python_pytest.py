"""Integração Python (pytest), pensada para a aplicação FastAPI de cadastro."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sdqe.adapters.base import TechAdapter, run_command


class PythonPytestAdapter(TechAdapter):
    name = "python-pytest"
    language = "python"
    source_suffixes = (".py",)

    @staticmethod
    def default_executable() -> str:
        return sys.executable

    def test_file_name(self, requirement_id: str) -> str:
        return f"test_sdqe_{requirement_id.lower().replace('-', '_')}.py"

    def is_test_file(self, path: Path) -> bool:
        n = path.name
        return (
            n.startswith("test_")
            or n.endswith("_test.py")
            or n == "conftest.py"
            or any(p in {"tests", "test"} for p in path.parts)
        )

    def generation_guidance(self) -> str:
        return (
            "Framework: pytest (Python). Gere UM arquivo Python com funções de teste de nível "
            "de módulo. O nome de cada função DEVE começar com 'test_' seguido do ID do critério "
            "em minúsculas com sublinhado, ex.: test_ca_001_recusa_valor_invalido. Use apenas "
            "assert simples. Para APIs FastAPI, use fastapi.testclient.TestClient se o contexto "
            "indicar. Não use rede externa, não leia variáveis de ambiente, não grave arquivos."
        )

    def check_syntax(self, path: Path) -> str | None:
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as exc:
            return f"linha {exc.lineno}: {exc.msg}"
        return None

    def _pytest(self) -> list[str]:
        return [self.executable, "-m", "pytest", "-p", "no:cacheprovider", "-o", "addopts="]

    def collect(self, project_root: Path, test_file: Path) -> tuple[list[str], str | None]:
        res = run_command(
            [*self._pytest(), "--collect-only", "-q", str(test_file)], project_root, self.timeout_s
        )
        ids = [ln.strip() for ln in res.stdout.splitlines() if re.match(r"^\S+::\S+", ln.strip())]
        if res.exit_code not in (0, None) or not ids:
            return ids, (res.stdout + res.stderr)[-2000:] or "nenhum teste reconhecido"
        return ids, None

    def test_command(self, test_paths: list[str], junit_path: Path) -> list[str]:
        return [
            *self._pytest(),
            "--continue-on-collection-errors",
            f"--junitxml={junit_path}",
            "-q",
            *test_paths,
        ]
