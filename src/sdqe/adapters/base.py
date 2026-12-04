"""Interface das integrações por tecnologia (decisão redefinida: uma integração por
tecnologia, resultados no mesmo formato). A forma da interface é escolha de implementação.

O núcleo só conversa com :class:`TechAdapter`. Uma nova tecnologia entra registrando
uma nova classe em :data:`REGISTRY`, sem mudar o núcleo (RNF01).
"""

from __future__ import annotations

import copy
import os
import re
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from sdqe.contracts import ExecutionReport, StepError, TestOutcome, TestResult
from sdqe.redaction import redact

_CA_IN_NAME = re.compile(r"CA[-_ ]?(\d+)", re.I)


def criterion_ids_in(text: str) -> list[str]:
    """Extrai IDs de critério de um nome de teste (``test_ca_001_x`` -> ``CA-001``)."""
    out: list[str] = []
    for m in _CA_IN_NAME.finditer(text):
        cid = f"CA-{m.group(1)}"
        if cid not in out:
            out.append(cid)
    return out


@dataclass(frozen=True)
class CommandResult:
    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool
    duration_s: float


SECRET_ENV = re.compile(
    r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH|SESSION|COOKIE|ANTHROPIC|OPENAI|GITHUB|"
    r"GH_|AWS_|AZURE|GOOGLE|GCP|SSH)",
    re.IGNORECASE,
)


def restricted_env(base: dict[str, str] | None = None) -> dict[str, str]:
    """Ambiente sem variáveis com nome de segredo, para rodar código não confiável."""
    src = dict(os.environ if base is None else base)
    return {k: v for k, v in src.items() if not SECRET_ENV.search(k)}


def run_command(
    cmd: list[str], cwd: Path, timeout_s: float, env: dict[str, str] | None = None
) -> CommandResult:
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout_s, check=False, env=env
        )
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return CommandResult(None, out, "", True, time.monotonic() - start)
    except FileNotFoundError as exc:
        return CommandResult(None, "", str(exc), False, time.monotonic() - start)
    return CommandResult(proc.returncode, proc.stdout, proc.stderr, False, time.monotonic() - start)


def parse_junit(xml_text: str, file_level_names: set[str] | None = None) -> list[TestResult]:
    """Lê JUnit XML (pytest e node:test) e devolve resultados padronizados."""
    root = ET.fromstring(xml_text)  # noqa: S314
    results: list[TestResult] = []
    file_level_names = file_level_names or set()
    for case in root.iter("testcase"):
        name = case.get("name", "")
        classname = case.get("classname", "")
        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")
        outcome = TestOutcome.PASSED
        message: str | None = None
        if failure is not None or case.get("failure"):
            outcome = TestOutcome.FAILED
            message = (failure.get("message") if failure is not None else None) or case.get(
                "failure"
            )
            body = (failure.text or "").strip() if failure is not None else ""
            message = message or body or "falhou"
        if error is not None:
            outcome = TestOutcome.ERROR
            message = (error.get("message") or "") + "\n" + (error.text or "").strip()
        if skipped is not None:
            outcome = TestOutcome.ERROR
            message = "teste ignorado pelo executor: " + (skipped.get("message") or "")
        if name in file_level_names:
            # node:test reporta o arquivo inteiro como um caso quando ele não carrega.
            outcome = TestOutcome.ERROR if outcome is not TestOutcome.PASSED else outcome
            message = "o arquivo de teste não carregou: " + (message or "")
        test_id = f"{classname}::{name}" if classname else name
        results.append(
            TestResult(
                test_id=test_id,
                name=name,
                file=case.get("file"),
                outcome=outcome,
                message=redact(message.strip())[:4000] if message else None,
                criterion_ids=criterion_ids_in(name) or criterion_ids_in(classname),
                duration_s=float(case.get("time") or 0) or None,
            )
        )
    return results


class TechAdapter(ABC):
    name: ClassVar[str]
    #: Analisador léxico da mutação: ``python``, ``typescript``/``familia-c`` ou ``nenhuma``.
    language: str
    source_suffixes: tuple[str, ...]

    def __init__(self, executable: str | None = None, timeout_s: float = 300.0) -> None:
        self.executable = executable or self.default_executable()
        self.timeout_s = timeout_s
        self.project_root: Path | None = None
        #: Ambiente dos subprocessos; ``None`` herda o do SDQE.
        self.env: dict[str, str] | None = None

    def with_restricted_env(self) -> TechAdapter:
        """Cópia da integração que roda sem variáveis de segredo (código não confiável)."""
        clone = copy.copy(self)
        clone.env = restricted_env()
        return clone

    def with_timeout(self, timeout_s: float) -> TechAdapter:
        """Cópia da integração com outro tempo limite (usada na mutação)."""
        clone = copy.copy(self)
        clone.timeout_s = timeout_s
        return clone

    def comment_prefix(self) -> str:
        return "#" if self.language == "python" else "//"

    def ignored_dirs(self) -> set[str]:
        """Pastas extras que não entram nas cópias temporárias (ex.: saída de build)."""
        return set()

    @staticmethod
    @abstractmethod
    def default_executable() -> str: ...

    @abstractmethod
    def test_file_name(self, requirement_id: str) -> str: ...

    @abstractmethod
    def is_test_file(self, path: Path) -> bool: ...

    @abstractmethod
    def generation_guidance(self) -> str:
        """Instruções de framework de teste passadas ao gerador."""

    @abstractmethod
    def check_syntax(self, path: Path) -> str | None:
        """Devolve ``None`` se o arquivo é sintaticamente válido, ou a mensagem de erro."""

    @abstractmethod
    def collect(self, project_root: Path, test_file: Path) -> tuple[list[str], str | None]:
        """Lista os testes que o executor reconhece no arquivo (RF02.3)."""

    @abstractmethod
    def test_command(self, test_paths: list[str], junit_path: Path) -> list[str]: ...

    def file_level_names(self, test_paths: list[str]) -> set[str]:
        return set()

    def expand_paths(self, project_root: Path, test_paths: list[str]) -> list[str]:
        """Converte diretórios em arquivos quando o executor exigir (padrão: não converte)."""
        return test_paths

    def run(self, project_root: Path, test_paths: list[str]) -> ExecutionReport:
        """Executa os testes e devolve um :class:`ExecutionReport` (RF03)."""
        test_paths = self.expand_paths(project_root, test_paths)
        with tempfile.TemporaryDirectory(prefix="sdqe-run-") as tmp:
            junit = Path(tmp) / "junit.xml"
            cmd = self.test_command(test_paths, junit)
            res = run_command(cmd, project_root, self.timeout_s, self.env)
            errors: list[StepError] = []
            results: list[TestResult] = []
            if res.timed_out:
                errors.append(
                    StepError(
                        step="execucao",
                        code="tempo_esgotado",
                        message=f"testes não terminaram em {self.timeout_s:.0f}s",
                    )
                )
            if junit.exists() and junit.stat().st_size:
                try:
                    results = parse_junit(
                        junit.read_text(encoding="utf-8"), self.file_level_names(test_paths)
                    )
                except ET.ParseError as exc:
                    errors.append(
                        StepError(step="execucao", code="junit_invalido", message=str(exc))
                    )
            elif not res.timed_out:
                errors.append(
                    StepError(
                        step="execucao",
                        code="executor_sem_relatorio",
                        message="o executor de testes não produziu relatório",
                        detail=redact((res.stderr or res.stdout)[-3000:]),
                    )
                )
        if not results and not errors:
            errors.append(
                StepError(
                    step="execucao", code="nenhum_teste", message="nenhum teste foi executado"
                )
            )
        ok = bool(results) and not errors and all(r.outcome is TestOutcome.PASSED for r in results)
        return ExecutionReport(
            adapter=self.name,
            command=[Path(cmd[0]).name, *cmd[1:]],
            exit_code=res.exit_code,
            results=results,
            expected_files=test_paths,
            global_success=ok,
            errors=errors,
        )
