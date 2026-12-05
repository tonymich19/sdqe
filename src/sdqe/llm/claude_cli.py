"""Chamada não interativa ao Claude Code CLI, isolada e verificada, com validação Pydantic.

v0.1.1 (investigação V1–V11, ``docs/validacao-isolamento-cli.md``):

* Cada :meth:`ClaudeCLI.ask` abre **uma sessão** do CLI com o perfil de isolamento de
  :mod:`sdqe.llm.isolamento` (ambiente por lista de permissão, flags fixas, travas).
* A **primeira mensagem é uma sonda sintética**, sem dado do projeto. O SDQE confere o
  evento ``init`` e o log de depuração. Só se a sessão estiver isolada a segunda mensagem,
  com o prompt real (segredos mascarados), é enviada **na mesma sessão** — não há cache de
  aprovação entre chamadas.
* Depois da resposta, o ``init`` do segundo turno e o log completo são conferidos de novo;
  qualquer mudança descarta o resultado.
* Violação, resultado inconclusivo, versão do CLI não validada ou política da organização
  que impeça o isolamento **interrompem esta e as próximas chamadas** da mesma instância.
* O log de depuração é sensível: fica num diretório temporário privado e é apagado no fim;
  só contagens e códigos saem dele.
* Toda resposta passa por ``model_validate`` antes de ser usada; ``is_error`` e o código de
  saída, não ``subtype``, indicam erro (etapa 2, 03/12/2026).
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from sdqe.llm import isolamento
from sdqe.project import LLMConfig
from sdqe.redaction import redact

T = TypeVar("T", bound=BaseModel)

ISOLATION_CODES = {
    "isolamento_violado",
    "isolamento_inconclusivo",
    "isolamento_politica_organizacao",
    "isolamento_configuracao",
    "cli_versao_nao_validada",
    "cli_versao_desconhecida",
}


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
class ModelUsage:
    """Uso por modelo informado pelo CLI (``result.modelUsage``)."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    cost_usd: float | None = None
    cost_basis: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "cache_creation_tokens": self.cache_creation_tokens,
            "cost_usd": self.cost_usd,
            "cost_basis": self.cost_basis,
        }


@dataclass
class CallRecord:
    task: str
    duration_s: float
    ok: bool
    error_code: str | None = None
    cost_usd: float | None = None
    attempt: int = 1
    model_requested: str | None = None
    model_init: str | None = None
    models: dict[str, ModelUsage] = field(default_factory=dict)
    isolation: str | None = None
    isolation_findings: list[dict[str, str]] = field(default_factory=list)
    cli_version: str | None = None
    request: int = 0  # número da solicitação (uma por ``ask``)
    preventive: bool = False  # bloqueada antes de abrir sessão do CLI
    session_opened: bool = False
    probe_sent: bool = False
    prompt_sent: bool = False  # texto do projeto enviado ao modelo

    def as_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "request": self.request,
            "preventive": self.preventive,
            "session_opened": self.session_opened,
            "probe_sent": self.probe_sent,
            "prompt_sent": self.prompt_sent,
            "attempt": self.attempt,
            "ok": self.ok,
            "error_code": self.error_code,
            "duration_s": round(self.duration_s, 3),
            "cost_usd": self.cost_usd,
            "model_requested": self.model_requested,
            "model_init": self.model_init,
            "models": {k: v.as_dict() for k, v in self.models.items()},
            "isolation": self.isolation,
            "isolation_findings": self.isolation_findings,
            "cli_version": self.cli_version,
        }


@dataclass
class _Outcome:
    value: BaseModel
    cost: float | None
    models: dict[str, ModelUsage]
    model_init: str | None


# ------------------------------------------------------------------ erros do CLI

_ERROR_PATTERNS: list[tuple[tuple[str, ...], str, str]] = [
    (
        (
            "failed to authenticate",
            "oauth",
            "authentication_error",
            "invalid api key",
            "not logged in",
            "please run /login",
            "401",
        ),
        "cli_autenticacao",
        "falha de autenticação do Claude CLI; rode `claude auth login` (ou `claude` e /login) "
        "ou, se o sdqe.json repassa uma chave em `llm.env_extra`, confira essa chave",
    ),
    (
        ("issue with the selected model", "model not found", "not_found_error", "does not exist"),
        "cli_modelo_inexistente",
        "modelo não disponível para esta conta; ajuste `llm.model` no sdqe.json ou remova-o",
    ),
    (
        ("usage limit", "rate limit", "rate_limit", "429", "limit reached", "overloaded"),
        "cli_limite_uso",
        "limite de uso ou sobrecarga do serviço; tente de novo mais tarde",
    ),
    (
        ("budget",),
        "cli_orcamento_excedido",
        "orçamento da chamada excedido",
    ),
]


def classify_cli_error(text: str, returncode: int, subtype: object) -> tuple[str, str]:
    """Mapeia a mensagem do CLI para um código e uma mensagem acionável (P-06)."""
    low = (text or "").lower()
    for needles, code, msg in _ERROR_PATTERNS:
        if any(n in low for n in needles):
            return code, msg
    return "cli_erro_reportado", f"CLI reportou erro (subtype={subtype}, código {returncode})"


def _usage(envelope: Mapping[str, Any]) -> dict[str, ModelUsage]:
    out: dict[str, ModelUsage] = {}
    mu = envelope.get("modelUsage")
    if not isinstance(mu, dict):
        return out
    for name, u in mu.items():
        if not isinstance(u, dict):
            continue
        cost = u.get("costUSD")
        out[str(name)] = ModelUsage(
            input_tokens=int(u.get("inputTokens") or 0),
            output_tokens=int(u.get("outputTokens") or 0),
            cache_read_tokens=int(u.get("cacheReadInputTokens") or 0),
            cache_creation_tokens=int(u.get("cacheCreationInputTokens") or 0),
            cost_usd=float(cost) if isinstance(cost, int | float) else None,
            cost_basis=str(u["costBasis"]) if u.get("costBasis") else None,
        )
    return out


def _parse_envelope(
    returncode: int, envelope: Mapping[str, Any], stderr: str, response_model: type[T]
) -> tuple[T, float | None]:
    cost = envelope.get("total_cost_usd")
    cost_f = float(cost) if isinstance(cost, int | float) else None
    if envelope.get("is_error") or returncode != 0:
        text = str(envelope.get("result") or stderr)
        code, msg = classify_cli_error(text, returncode, envelope.get("subtype"))
        raise LLMError(code, msg, redact(text[:2000]))
    payload = envelope.get("structured_output")
    if payload is None:
        # Sem saída estruturada: tenta interpretar o texto do resultado como JSON.
        raw = envelope.get("result")
        try:
            payload = json.loads(raw) if isinstance(raw, str) else None
        except json.JSONDecodeError:
            payload = None
        if payload is None:
            raise LLMError(
                "cli_sem_saida_estruturada",
                "resposta sem structured_output",
                redact(str(raw)[:2000]),
            )
    try:
        return response_model.model_validate(payload), cost_f
    except ValidationError as exc:
        raise LLMError(
            "resposta_invalida",
            f"resposta não passou na validação Pydantic ({exc.error_count()} erro(s))",
            redact(str(exc)[:2000]),
        ) from exc


def parse_cli_output(
    returncode: int, stdout: str, stderr: str, response_model: type[T]
) -> tuple[T, float | None]:
    """Converte a saída ``--output-format json`` em um modelo validado ou :class:`LLMError`."""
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
            code, msg = classify_cli_error(stderr, returncode, None)
            if code == "cli_erro_reportado":
                code = "cli_argumentos" if "error:" in stderr.lower() else "cli_falhou"
                msg = f"CLI terminou com código {returncode}"
            raise LLMError(code, msg, redact(stderr[:2000]))
        raise LLMError("cli_envelope_inesperado", "envelope JSON não é objeto", redact(out[:2000]))
    return _parse_envelope(returncode, envelope, stderr, response_model)


# ------------------------------------------------------------------ sessão isolada


class _Session:
    """Processo ``claude`` em modo stream-json, lido por uma thread (funciona no Windows)."""

    def __init__(self, cmd: list[str], cwd: Path, env: dict[str, str], deadline: float) -> None:
        self.deadline = deadline
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            cwd=cwd,
            env=env,
        )
        self.events: queue.Queue[dict[str, Any] | None] = queue.Queue()
        self.stderr_lines: list[str] = []
        threading.Thread(target=self._read_out, daemon=True).start()
        threading.Thread(target=self._read_err, daemon=True).start()

    def _read_out(self) -> None:
        assert self.proc.stdout is not None  # noqa: S101 - PIPE acima
        for raw in self.proc.stdout:
            line = raw.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                ev = {"type": "_texto", "text": line[:500]}
            if isinstance(ev, dict):
                self.events.put(ev)
        self.events.put(None)

    def _read_err(self) -> None:
        assert self.proc.stderr is not None  # noqa: S101 - PIPE acima
        for line in self.proc.stderr:
            if len(self.stderr_lines) < 200:
                self.stderr_lines.append(line)

    @property
    def stderr(self) -> str:
        return "".join(self.stderr_lines)

    def send(self, text: str) -> None:
        assert self.proc.stdin is not None  # noqa: S101 - PIPE acima
        msg = {"type": "user", "message": {"role": "user", "content": text}}
        self.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def turn(self) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """Lê eventos até o ``result`` do turno: (init, result). ``result`` None = fim."""
        init: dict[str, Any] | None = None
        while True:
            left = self.deadline - time.monotonic()
            if left <= 0:
                raise subprocess.TimeoutExpired("claude", 0)
            try:
                ev = self.events.get(timeout=left)
            except queue.Empty as exc:
                raise subprocess.TimeoutExpired("claude", 0) from exc
            if ev is None:
                return init, None
            if ev.get("type") == "system" and ev.get("subtype") == "init":
                init = ev
            elif ev.get("type") == "result":
                return init, ev

    def close(self) -> int | None:
        try:
            if self.proc.stdin and not self.proc.stdin.closed:
                self.proc.stdin.close()
        except OSError:
            pass
        try:
            return self.proc.wait(timeout=max(1.0, min(15.0, self.deadline - time.monotonic())))
        except subprocess.TimeoutExpired:
            self.kill()
            return None

    def kill(self) -> None:
        try:
            self.proc.kill()
            self.proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass


def _read_debug(path: Path, wait_for: str | None = None, wait_s: float = 2.0) -> str:
    end = time.monotonic() + wait_s
    while True:
        text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        if wait_for is None or wait_for in text or time.monotonic() >= end:
            return text
        time.sleep(0.1)


def windows_shim(path: str) -> bool:
    """Atalho .cmd/.bat do npm no Windows (OBS-WIN-01)."""
    return path.lower().endswith((".cmd", ".bat"))


@dataclass
class ClaudeCLI:
    executable: str = "claude"
    model: str | None = None
    timeout_s: float = 300.0
    retries: int = 1
    env_extra: list[str] = field(default_factory=list)
    parent_env: Mapping[str, str] | None = None
    validated_versions: frozenset[str] = isolamento.VALIDATED_CLI_VERSIONS
    calls: list[CallRecord] = field(default_factory=list)
    blocked: LLMError | None = None
    last_cli_version: str | None = None
    last_env_names: list[str] = field(default_factory=list)
    requests: int = 0
    debug_copy: Path | None = None  # só para `sdqe diagnosticar`: o log pode ser sensível

    def command(self, schema: dict[str, object], debug_file: str = "<debug>") -> list[str]:
        return [
            self.executable,
            *isolamento.profile_args(
                schema_json=json.dumps(schema, ensure_ascii=False),
                debug_file=debug_file,
                model=self.model,
            ),
        ]

    def ask(self, prompt: str, response_model: type[T], *, task: str) -> T:
        self.requests += 1
        if self.blocked is not None:
            # Isolamento já falhou nesta execução: nenhuma chamada nova à IA.
            self.calls.append(
                CallRecord(
                    task,
                    0.0,
                    False,
                    self.blocked.code,
                    attempt=0,
                    request=self.requests,
                    preventive=True,
                    cli_version=self.last_cli_version,
                )
            )
            raise self.blocked
        last: LLMError | None = None
        for attempt in range(1, self.retries + 2):
            start = time.monotonic()
            rec = CallRecord(
                task,
                0.0,
                False,
                attempt=attempt,
                model_requested=self.model,
                request=self.requests,
            )
            try:
                out = self._once(prompt, response_model, rec)
            except LLMError as exc:
                rec.duration_s = time.monotonic() - start
                rec.error_code = exc.code
                self.calls.append(rec)
                last = exc
                if exc.code in ISOLATION_CODES:
                    self.blocked = exc
                    break
                if exc.code in {"cli_nao_encontrado", "cli_argumentos", "cli_autenticacao"}:
                    break
                continue
            rec.duration_s = time.monotonic() - start
            rec.ok = True
            rec.cost_usd = out.cost
            rec.models = out.models
            rec.model_init = out.model_init
            self.calls.append(rec)
            return out.value  # type: ignore[return-value]
        if last is None:  # pragma: no cover - retries >= 0 garante ao menos uma tentativa
            raise LLMError("cli_falhou", "nenhuma tentativa executada")
        raise last

    # -------------------------------------------------------------- uma sessão

    def _prepare(self, rec: CallRecord) -> tuple[str, dict[str, str]]:
        exe = shutil.which(self.executable)
        if exe is None:
            raise LLMError("cli_nao_encontrado", f"executável '{self.executable}' não está no PATH")
        if windows_shim(exe):
            # OBS-WIN-01: o cmd.exe limita a linha a 8191 caracteres e o perfil de isolamento
            # (schema, prompt de sistema) não cabe. Nada é enviado.
            raise LLMError(
                "cli_shim_windows",
                f"o executável '{exe}' é um atalho .cmd/.bat do Windows, que corta linhas longas; "
                "aponte `llm.executable` para o claude.exe da mesma instalação "
                "(node_modules/@anthropic-ai/claude-code/bin/claude.exe)",
            )
        parent = self.parent_env if self.parent_env is not None else os.environ
        try:
            env = isolamento.build_env(parent, self.env_extra)
        except isolamento.IsolationConfigError as exc:
            raise LLMError("isolamento_configuracao", str(exc)) from exc
        self.last_env_names = isolamento.env_names(env)
        version = isolamento.cli_version(exe, env)
        rec.cli_version = version
        self.last_cli_version = version
        if version is None:
            raise LLMError(
                "cli_versao_desconhecida",
                "não foi possível ler a versão do Claude CLI; nenhuma chamada à IA foi feita",
            )
        if version not in self.validated_versions:
            ok = ", ".join(sorted(self.validated_versions))
            raise LLMError(
                "cli_versao_nao_validada",
                f"Claude CLI {version} ainda não foi validado para isolamento (validadas: {ok}). "
                "Instale uma versão validada (ex.: `claude install 2.1.336`) ou valide a nova "
                "com scripts/laboratorio-isolamento/. Nenhum dado foi enviado.",
            )
        return exe, env

    def _once(self, prompt: str, response_model: type[T], rec: CallRecord) -> _Outcome:
        try:
            exe, env = self._prepare(rec)
        except LLMError:
            rec.preventive = True  # nada foi aberto: versão, configuração ou CLI ausente
            raise
        schema = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
        with tempfile.TemporaryDirectory(prefix="sdqe-llm-") as tmp:
            base = Path(tmp)
            os.chmod(base, 0o700)
            cwd = base / "vazio"
            cwd.mkdir()
            debug = base / "debug.log"
            cmd = [
                exe,
                *isolamento.profile_args(
                    schema_json=schema, debug_file=str(debug), model=self.model
                ),
            ]
            deadline = time.monotonic() + self.timeout_s
            try:
                sess = _Session(cmd, cwd, env, deadline)
            except OSError as exc:
                raise LLMError("cli_falhou", f"não foi possível iniciar o CLI: {exc}") from exc
            rec.session_opened = True
            try:
                return self._converse(sess, debug, prompt, response_model, rec)
            except subprocess.TimeoutExpired as exc:
                raise LLMError(
                    "cli_tempo_esgotado", f"sem resposta em {self.timeout_s:.0f}s"
                ) from exc
            finally:
                sess.kill()
                if self.debug_copy is not None and debug.is_file():
                    self.debug_copy.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(debug, self.debug_copy)
                    os.chmod(self.debug_copy, 0o600)

    def _isolation_error(self, check: isolamento.SessionCheck, stage: str) -> LLMError:
        code = "isolamento_violado" if check.verdict == "violada" else "isolamento_inconclusivo"
        if stage == "sonda":
            what = "nenhum dado do projeto foi enviado"
        else:
            what = (
                "detectado depois do envio desta chamada; a resposta foi descartada e nenhuma "
                "outra chamada à IA será feita nesta execução"
            )
        verdict = "violado" if check.verdict == "violada" else "inconclusivo"
        return LLMError(
            code, f"isolamento do Claude CLI {verdict} na {stage}: {what}.", check.describe()
        )

    def _converse(
        self,
        sess: _Session,
        debug: Path,
        prompt: str,
        response_model: type[T],
        rec: CallRecord,
    ) -> _Outcome:
        # 1) sonda sintética
        sess.send(isolamento.PROBE_PROMPT)
        rec.probe_sent = True
        init1, res1 = sess.turn()
        if res1 is None:
            code = sess.close()
            if isolamento.policy_refusal(sess.stderr):
                # O CLI recusou o perfil ao iniciar: nenhuma sessão efetiva, nada lido.
                rec.session_opened = rec.probe_sent = False
                rec.preventive = True
                raise LLMError(
                    "isolamento_politica_organizacao",
                    "a política da organização impõe servidores MCP e o CLI recusa o modo "
                    "isolado (--strict-mcp-config). O SDQE não contorna a política: as chamadas "
                    "à IA foram interrompidas. Fale com o administrador do Claude Code.",
                    redact(sess.stderr[:500]),
                )
            text = sess.stderr
            err, msg = classify_cli_error(text, code or 1, None)
            if err == "cli_erro_reportado":
                err, msg = "cli_falhou", f"CLI terminou sem resposta (código {code})"
            raise LLMError(err, msg, redact(text[:2000]))
        if res1.get("is_error"):
            text = str(res1.get("result") or sess.stderr)
            err, msg = classify_cli_error(text, 1, res1.get("subtype"))
            raise LLMError(err, msg, redact(text[:2000]))
        check1 = isolamento.inspect_session(
            [init1] if init1 else [],
            _read_debug(debug, wait_for="[claudeai-mcp]"),
            expected_turns=1,
        )
        rec.isolation = check1.verdict
        rec.isolation_findings = [f.as_dict() for f in check1.findings]
        if not check1.ok:
            raise self._isolation_error(check1, "sonda")
        # 2) prompt real, na mesma sessão
        sess.send(redact(prompt))
        rec.prompt_sent = True
        init2, res2 = sess.turn()
        code = sess.close()
        if res2 is None:
            err, msg = classify_cli_error(sess.stderr, code or 1, None)
            if err == "cli_erro_reportado":
                err, msg = "cli_falhou", f"CLI terminou sem resposta (código {code})"
            raise LLMError(err, msg, redact(sess.stderr[:2000]))
        check2 = isolamento.inspect_session(
            [i for i in (init1, init2) if i], _read_debug(debug), expected_turns=2
        )
        rec.isolation = check2.verdict
        rec.isolation_findings = [f.as_dict() for f in check2.findings]
        if not check2.ok:
            raise self._isolation_error(check2, "resposta")
        value, cost = _parse_envelope(0, res2, sess.stderr, response_model)
        model_init = (init2 or init1 or {}).get("model")
        return _Outcome(value, cost, _usage(res2), str(model_init) if model_init else None)


def from_config(cfg: LLMConfig) -> ClaudeCLI:
    """Cliente com a configuração ``llm`` do projeto."""
    return ClaudeCLI(
        executable=cfg.executable,
        model=cfg.model,
        timeout_s=cfg.timeout_s,
        env_extra=list(cfg.env_extra),
    )


def diagnose(cli: ClaudeCLI, debug_copy: Path | None = None) -> tuple[CallRecord, LLMError | None]:
    """Roda só a sonda (nenhum dado do projeto) e devolve o registro e o erro, se houver."""

    class _Eco(BaseModel):
        status: str

    probe = ClaudeCLI(
        executable=cli.executable,
        model=cli.model,
        timeout_s=cli.timeout_s,
        retries=0,
        env_extra=list(cli.env_extra),
        parent_env=cli.parent_env,
        validated_versions=cli.validated_versions,
        debug_copy=debug_copy,
    )
    err: LLMError | None = None
    try:
        probe.ask(isolamento.PROBE_PROMPT, _Eco, task="diagnostico")
    except LLMError as exc:
        err = exc
    cli.last_env_names = probe.last_env_names
    cli.last_cli_version = probe.last_cli_version
    return probe.calls[-1], err
