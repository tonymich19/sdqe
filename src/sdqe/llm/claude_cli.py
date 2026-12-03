"""Chamada não interativa ao Claude Code CLI com validação Pydantic.

Escolhas de implementação (validadas em 03/12/2026, ver docs/validacao-integracao-cli.md):

* ``claude -p --output-format json --json-schema <schema>``: o CLI devolve um envelope
  JSON cujo campo ``structured_output`` traz o objeto pedido.
* ``--tools ""``: o modelo não recebe ferramentas, logo não lê nem altera arquivos;
  quem grava arquivos é sempre o Python do SDQE (RNF02).
* ``--no-session-persistence`` e diretório de trabalho temporário vazio, para que a
  chamada não carregue instruções do projeto nem deixe sessão salva.
* O prompt vai pela entrada padrão, já com segredos mascarados.
* Toda resposta passa por ``model_validate`` antes de ser usada.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from sdqe.redaction import redact

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Falha ao obter uma resposta estruturada válida."""

    def __init__(self, code: str, message: str, detail: str | None = None) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.detail = detail


class StructuredLLM(Protocol):
    def ask(self, prompt: str, response_model: type[T], *, task: str) -> T: ...


@dataclass
class CallRecord:
    task: str
    duration_s: float
    ok: bool
    error_code: str | None = None
    cost_usd: float | None = None


@dataclass
class ClaudeCLI:
    executable: str = "claude"
    model: str | None = None
    timeout_s: float = 300.0
    retries: int = 1
    extra_args: list[str] = field(default_factory=list)
    calls: list[CallRecord] = field(default_factory=list)

    def command(self, schema: dict[str, object]) -> list[str]:
        cmd = [
            self.executable,
            "-p",
            "--output-format",
            "json",
            "--no-session-persistence",
            "--tools",
            "",
            "--json-schema",
            json.dumps(schema, ensure_ascii=False),
        ]
        if self.model:
            cmd += ["--model", self.model]
        return cmd + self.extra_args

    def ask(self, prompt: str, response_model: type[T], *, task: str) -> T:
        last: LLMError | None = None
        for _ in range(self.retries + 1):
            start = time.monotonic()
            try:
                value, cost = self._once(prompt, response_model)
            except LLMError as exc:
                self.calls.append(CallRecord(task, time.monotonic() - start, False, exc.code))
                last = exc
                if exc.code in {"cli_nao_encontrado", "cli_argumentos"}:
                    break
                continue
            self.calls.append(CallRecord(task, time.monotonic() - start, True, None, cost))
            return value
        if last is None:  # pragma: no cover - retries >= 0 garante ao menos uma tentativa
            raise LLMError("cli_falhou", "nenhuma tentativa executada")
        raise last

    def _once(self, prompt: str, response_model: type[T]) -> tuple[T, float | None]:
        exe = shutil.which(self.executable)
        if exe is None:
            raise LLMError("cli_nao_encontrado", f"executável '{self.executable}' não está no PATH")
        cmd = self.command(response_model.model_json_schema())
        cmd[0] = exe
        with tempfile.TemporaryDirectory(prefix="sdqe-llm-") as cwd:
            try:
                proc = subprocess.run(
                    cmd,
                    input=redact(prompt),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=self.timeout_s,
                    cwd=cwd,
                    env=os.environ.copy(),
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise LLMError(
                    "cli_tempo_esgotado", f"sem resposta em {self.timeout_s:.0f}s"
                ) from exc
        return parse_cli_output(proc.returncode, proc.stdout, proc.stderr, response_model)


def parse_cli_output(
    returncode: int, stdout: str, stderr: str, response_model: type[T]
) -> tuple[T, float | None]:
    """Converte a saída do CLI em um modelo validado ou levanta :class:`LLMError`."""
    out = stdout.strip()
    try:
        envelope = json.loads(out) if out else None
    except json.JSONDecodeError as exc:
        raise LLMError(
            "cli_saida_nao_json",
            f"saída não é JSON (código {returncode})",
            redact(out[:2000] or stderr[:2000]),
        ) from exc
    if not isinstance(envelope, dict):
        if returncode != 0:
            raise LLMError(
                "cli_argumentos" if "error:" in stderr.lower() else "cli_falhou",
                f"CLI terminou com código {returncode}",
                redact(stderr[:2000]),
            )
        raise LLMError("cli_envelope_inesperado", "envelope JSON não é objeto", redact(out[:2000]))
    cost = envelope.get("total_cost_usd")
    cost_f = float(cost) if isinstance(cost, int | float) else None
    if envelope.get("is_error") or returncode != 0:
        raise LLMError(
            "cli_erro_reportado",
            f"CLI reportou erro (subtype={envelope.get('subtype')}, código {returncode})",
            redact(str(envelope.get("result") or stderr)[:2000]),
        )
    payload = envelope.get("structured_output")
    if payload is None:
        # Sem saída estruturada: tenta interpretar o texto do resultado como JSON.
        text = envelope.get("result")
        try:
            payload = json.loads(text) if isinstance(text, str) else None
        except json.JSONDecodeError:
            payload = None
        if payload is None:
            raise LLMError(
                "cli_sem_saida_estruturada",
                "resposta sem structured_output",
                redact(str(text)[:2000]),
            )
    try:
        return response_model.model_validate(payload), cost_f
    except ValidationError as exc:
        raise LLMError(
            "resposta_invalida",
            f"resposta não passou na validação Pydantic ({exc.error_count()} erro(s))",
            redact(str(exc)[:2000]),
        ) from exc
