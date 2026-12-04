"""Integração genérica por comando (``"adapter": "comando"``).

Serve para qualquer linguagem cujo executor de testes grave JUnit XML: Gradle/Maven
(Kotlin, Java), Dart, .NET, Go (com conversor), Jest/Vitest, pytest etc. Tudo vem do
bloco ``command`` do ``sdqe.json``; nenhuma regra de linguagem fica no núcleo.

Escolhas de implementação:

* O comando é uma lista de argumentos. O marcador ``{tests}`` vira os caminhos de teste
  (um argumento por caminho); sem o marcador, o comando decide o que roda.
* Os relatórios são lidos dos padrões ``junit_reports``. Só contam arquivos gravados
  depois do início do comando, para nunca ler um relatório antigo.
* A geração de testes copia o estilo de um teste de exemplo do próprio projeto
  (``example_test``). O *que* esperar continua vindo só dos critérios de aceite.
* A mutação usa o analisador léxico da família C (Kotlin, Java, Dart, Go, C#, TS) ou
  ``python``; com ``nenhuma``, a etapa declara que não há suporte e fica fora do score.
"""

from __future__ import annotations

import fnmatch
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.adapters.base import CommandResult, TechAdapter, parse_junit, run_command
from sdqe.contracts import ExecutionReport, StepError, TestOutcome, TestResult
from sdqe.redaction import redact

MAX_EXAMPLE_CHARS = 8000
DEFAULT_TEST_GLOBS = [
    "**/test/**",
    "**/tests/**",
    "test/**",
    "tests/**",
    "*Test.*",
    "*Tests.*",
    "*_test.*",
    "test_*",
    "*.test.*",
    "*.spec.*",
]


_LITERAL = re.compile(r"""'([^'\n]{8,})'|"([^"\n]{8,})"|`([^`\n]{8,})`""")


def _string_literals(text: str) -> set[str]:
    return {next(g for g in m.groups() if g) for m in _LITERAL.finditer(text)}


def _report_stamps(root: Path, patterns: list[str]) -> dict[Path, int]:
    """Marca os relatórios que já existiam: só conta o que o executor gravou nesta chamada."""
    return {p: p.stat().st_mtime_ns for pat in patterns for p in root.glob(pat) if p.is_file()}


class CommandConfig(BaseModel):
    """Bloco ``command`` do ``sdqe.json`` (usado só com ``"adapter": "comando"``)."""

    model_config = ConfigDict(extra="forbid")
    language: str = Field(description="nome da linguagem, só para orientar a geração")
    run: list[str] = Field(min_length=1, description="comando de teste; '{tests}' = caminhos")
    junit_reports: list[str] = Field(min_length=1, description="padrões glob dos JUnit XML")
    source_suffixes: list[str] = Field(min_length=1)
    test_file: str = Field(
        description="nome do arquivo gerado; '{id}' = rf001, '{Id}' = Rf001, '{ID}' = RF-001"
    )
    test_globs: list[str] = Field(default_factory=lambda: list(DEFAULT_TEST_GLOBS))
    example_test: str | None = None
    guidance: str | None = None
    syntax_check: list[str] | None = Field(
        default=None, description="comando opcional de checagem; '{file}' = arquivo"
    )
    comment_prefix: str = "//"
    mutation: Literal["familia-c", "python", "nenhuma"] = "familia-c"
    ignore_dirs: list[str] = Field(
        default_factory=lambda: ["build", ".gradle", "target", ".dart_tool"],
        description="pastas de build que não entram nas cópias usadas na mutação",
    )


def _ids(requirement_id: str) -> dict[str, str]:
    compact = requirement_id.replace("-", "").lower()
    return {"id": compact, "Id": compact[:1].upper() + compact[1:], "ID": requirement_id}


def _matches(rel: str, patterns: list[str]) -> bool:
    name = rel.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(name, p) for p in patterns)


class CommandAdapter(TechAdapter):
    name = "comando"
    language = "familia-c"
    source_suffixes: tuple[str, ...] = ()

    def __init__(
        self,
        executable: str | None = None,
        timeout_s: float = 300.0,
        config: CommandConfig | None = None,
    ) -> None:
        if config is None:
            raise ValueError("a integração 'comando' exige o bloco 'command' no sdqe.json")
        self.config = config
        self.language = config.mutation
        self.source_suffixes = tuple(config.source_suffixes)
        self.project_root: Path | None = None
        super().__init__(executable=executable, timeout_s=timeout_s)

    @staticmethod
    def default_executable() -> str:
        return ""

    def comment_prefix(self) -> str:
        return self.config.comment_prefix

    def ignored_dirs(self) -> set[str]:
        return set(self.config.ignore_dirs)

    def test_file_name(self, requirement_id: str) -> str:
        return self.config.test_file.format(**_ids(requirement_id))

    def is_test_file(self, path: Path) -> bool:
        return _matches(path.as_posix(), self.config.test_globs)

    def generation_guidance(self) -> str:
        parts = [
            f"Linguagem: {self.config.language}. Gere UM arquivo de teste completo e compilável "
            "nessa linguagem, com o framework de teste que o projeto já usa.",
            "O nome de cada teste DEVE conter o ID do critério, ex.: 'CA-001 recusa valor' "
            "(onde a linguagem aceita) ou ca_001_recusa_valor / CA_001_recusaValor.",
            "Não use rede externa, não leia variáveis de ambiente, não grave arquivos.",
        ]
        if self.config.guidance:
            parts.append(self.config.guidance)
        example = self._example()
        if example:
            parts.append(
                "Siga o estilo, os imports, as anotações e a organização deste teste existente "
                f"do projeto ({self.config.example_test}); use-o só como modelo de forma, "
                f"nunca como fonte de valores esperados:\n{example}"
            )
        return "\n".join(parts)

    def _example(self) -> str | None:
        if not self.config.example_test or self.project_root is None:
            return None
        path = self.project_root / self.config.example_test
        if not path.is_file():
            return None
        return redact(path.read_text(encoding="utf-8")[:MAX_EXAMPLE_CHARS])

    def check_syntax(self, path: Path) -> str | None:
        if not self.config.syntax_check:
            return None  # a compilação é verificada pelo próprio executor
        cmd = [a.replace("{file}", str(path)) for a in self.config.syntax_check]
        res = run_command(cmd, path.parent, 120)
        if res.exit_code == 0:
            return None
        return (res.stderr or res.stdout).strip()[-1000:] or "erro de sintaxe"

    def test_command(self, test_paths: list[str], junit_path: Path) -> list[str]:
        out: list[str] = []
        for arg in self.config.run:
            if arg == "{tests}":
                out += test_paths
            else:
                out.append(arg)
        return out

    def _execute(
        self, project_root: Path, test_paths: list[str]
    ) -> tuple[list[str], CommandResult, list[TestResult], list[StepError]]:
        cmd = self.test_command(test_paths, Path())
        before = _report_stamps(project_root, self.config.junit_reports)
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
        reports = sorted(
            {
                p
                for pattern in self.config.junit_reports
                for p in project_root.glob(pattern)
                if p.is_file() and before.get(p) != p.stat().st_mtime_ns
            }
        )
        for rep in reports:
            try:
                results += parse_junit(rep.read_text(encoding="utf-8"))
            except ET.ParseError as exc:
                errors.append(
                    StepError(step="execucao", code="junit_invalido", message=f"{rep.name}: {exc}")
                )
        if not reports and not res.timed_out:
            errors.append(
                StepError(
                    step="execucao",
                    code="executor_sem_relatorio",
                    message="o executor de testes não produziu relatório JUnit novo",
                    detail=redact((res.stdout + "\n" + res.stderr)[-3000:]),
                )
            )
        return cmd, res, results, errors

    def collect(self, project_root: Path, test_file: Path) -> tuple[list[str], str | None]:
        rel = test_file.relative_to(project_root).as_posix()
        _cmd, res, results, errors = self._execute(project_root, [rel])
        stem = test_file.stem
        text = test_file.read_text(encoding="utf-8") if test_file.is_file() else ""
        # Um caso é do arquivo quando o relatório aponta o arquivo/classe ou quando o nome
        # do caso aparece no código do arquivo (executores que não informam a origem).
        titles = _string_literals(text)
        mine = [
            r.name
            for r in results
            if stem in r.test_id
            or (r.file is not None and r.file.endswith(test_file.name))
            or (r.name and r.name in text)
            # Executores como jest-junit juntam describe + título no nome do caso.
            or (r.name and any(r.name.endswith(t) for t in titles))
        ]
        if mine:
            return mine, None
        detail = errors[0].detail if errors and errors[0].detail else None
        msg = detail or (res.stdout + "\n" + res.stderr)[-3000:]
        return [], f"nenhum teste de {test_file.name} foi executado. Saída:\n{msg}"

    def run(self, project_root: Path, test_paths: list[str]) -> ExecutionReport:
        cmd, res, results, errors = self._execute(project_root, test_paths)
        if not results and not errors:
            errors.append(
                StepError(
                    step="execucao", code="nenhum_teste", message="nenhum teste foi executado"
                )
            )
        passed = all(r.outcome is TestOutcome.PASSED for r in results)
        if results and passed and res.exit_code not in (0, None) and not res.timed_out:
            errors.append(
                StepError(
                    step="execucao",
                    code="executor_saiu_com_erro",
                    message=(
                        f"todos os casos passaram, mas o executor saiu com código {res.exit_code}"
                    ),
                    detail=redact((res.stdout + "\n" + res.stderr)[-3000:]),
                )
            )
        ok = bool(results) and not errors and passed
        return ExecutionReport(
            adapter=self.name,
            command=[Path(cmd[0]).name, *cmd[1:]],
            exit_code=res.exit_code,
            results=results,
            expected_files=test_paths,
            global_success=ok,
            errors=errors,
        )
