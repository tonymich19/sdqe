"""Resumo das chamadas à IA para o manifest e o console (P-05, P-09)."""

from __future__ import annotations

from typing import Any

from sdqe.contracts import AIIsolation, LLMCall, LLMUsageSummary, ModelUsageRecord
from sdqe.llm import isolamento
from sdqe.llm.claude_cli import ISOLATION_CODES, CallRecord, ClaudeCLI, LLMError

PROFILE_FLAGS = [
    a
    for a in isolamento.profile_args(schema_json="<schema>", debug_file="<temp>", model=None)
    if a not in {"<schema>", "<temp>", isolamento.SYSTEM_PROMPT}
]


def _call(rec: CallRecord, step: str | None) -> LLMCall:
    d: dict[str, Any] = rec.as_dict()
    d["models"] = {k: ModelUsageRecord(**v) for k, v in d["models"].items()}
    return LLMCall(step=step, **d)


def usage_summary(cli: Any, steps_of: dict[int, str]) -> LLMUsageSummary | None:
    calls: list[CallRecord] = list(getattr(cli, "calls", []) or [])
    if not calls or not isinstance(calls[0], CallRecord):
        return None
    detail = [_call(c, steps_of.get(i)) for i, c in enumerate(calls)]
    tokens: dict[str, ModelUsageRecord] = {}
    for c in detail:
        for name, u in c.models.items():
            t = tokens.setdefault(name, ModelUsageRecord(cost_basis=u.cost_basis))
            t.input_tokens += u.input_tokens
            t.output_tokens += u.output_tokens
            t.cache_read_tokens += u.cache_read_tokens
            t.cache_creation_tokens += u.cache_creation_tokens
            if u.cost_usd is not None:
                t.cost_usd = (t.cost_usd or 0.0) + u.cost_usd
    costs = [c.cost_usd for c in detail if c.cost_usd is not None]
    by_step: dict[str, dict[str, float | int | None]] = {}
    for c in detail:
        key = c.step or "sem_etapa"
        s = by_step.setdefault(
            key, {"chamadas": 0, "tentativas": 0, "falhas": 0, "duracao_s": 0.0, "custo_usd": None}
        )
        s["tentativas"] = int(s["tentativas"] or 0) + (1 if c.attempt > 0 else 0)
        s["chamadas"] = int(s["chamadas"] or 0) + (1 if c.attempt <= 1 else 0)
        s["falhas"] = int(s["falhas"] or 0) + (0 if c.ok else 1)
        s["duracao_s"] = round(float(s["duracao_s"] or 0.0) + c.duration_s, 3)
        if c.cost_usd is not None:
            s["custo_usd"] = float(s["custo_usd"] or 0.0) + c.cost_usd
    requested = getattr(cli, "model", None)
    return LLMUsageSummary(
        calls=sum(1 for c in detail if c.attempt <= 1),
        attempts=sum(1 for c in detail if c.attempt > 0),
        failures=sum(1 for c in detail if not c.ok),
        duration_s=round(sum(c.duration_s for c in detail), 3),
        model_requested=str(requested) if requested else "padrao_da_conta",
        models_effective=sorted(tokens) or sorted({c.model_init for c in detail if c.model_init}),
        tokens=tokens,
        cost_usd=sum(costs) if costs else None,
        by_step=by_step,
        calls_detail=detail,
    )


def isolation_summary(cli: Any) -> AIIsolation:
    if not isinstance(cli, ClaudeCLI):
        return AIIsolation(verdict="nao_usada")
    sessions = [c for c in cli.calls if c.attempt > 0]
    blocked = cli.blocked
    findings = [f for c in sessions for f in c.isolation_findings]
    if blocked is not None:
        verdict = "violada" if blocked.code == "isolamento_violado" else "bloqueada"
        if blocked.code == "isolamento_inconclusivo":
            verdict = "inconclusiva"
        findings = findings or [{"code": blocked.code, "detail": blocked.message[:300]}]
    elif not sessions:
        verdict = "nao_usada"
    elif any(c.isolation not in (None, "isolada") for c in sessions):
        verdict = "violada"
    elif all(c.isolation == "isolada" for c in sessions if c.ok):
        verdict = "isolada" if any(c.ok for c in sessions) else "inconclusiva"
    else:
        verdict = "inconclusiva"
    if verdict == "nao_usada" and any(c.error_code in ISOLATION_CODES for c in cli.calls):
        verdict = "bloqueada"
    return AIIsolation(
        verdict=verdict,  # type: ignore[arg-type]
        cli_version=cli.last_cli_version,
        validated_versions=sorted(cli.validated_versions),
        profile=PROFILE_FLAGS,
        env_names=list(cli.last_env_names),
        findings=findings,
    )


def isolation_summary_from(rec: CallRecord, err: LLMError | None) -> AIIsolation:
    """Resumo de uma única sessão (diagnóstico)."""
    findings = list(rec.isolation_findings)
    if err is not None and err.code in ISOLATION_CODES:
        verdict = {"isolamento_violado": "violada", "isolamento_inconclusivo": "inconclusiva"}.get(
            err.code, "bloqueada"
        )
        if not findings:
            findings = [{"code": err.code, "detail": (err.detail or err.message)[:300]}]
    elif rec.isolation in ("isolada", "violada", "inconclusiva"):
        verdict = rec.isolation
    else:
        verdict = "inconclusiva"
    return AIIsolation(
        verdict=verdict,  # type: ignore[arg-type]
        cli_version=rec.cli_version,
        validated_versions=sorted(isolamento.VALIDATED_CLI_VERSIONS),
        profile=PROFILE_FLAGS,
        findings=findings,
    )


def console_lines(summary: LLMUsageSummary | None, iso: AIIsolation | None) -> list[str]:
    lines: list[str] = []
    if summary is not None:
        cost = (
            f"US$ {summary.cost_usd:.4f} estimado (preço de tabela)"
            if summary.cost_usd is not None
            else "custo não medido"
        )
        tok_in = sum(
            t.input_tokens + t.cache_read_tokens + t.cache_creation_tokens
            for t in summary.tokens.values()
        )
        tok_out = sum(t.output_tokens for t in summary.tokens.values())
        models = ", ".join(summary.models_effective) or "não informado"
        lines.append(
            f"IA: {summary.calls} chamada(s), {summary.attempts} sessão(ões), "
            f"{summary.failures} falha(s) · modelo pedido {summary.model_requested}, "
            f"efetivo {models} · tokens entrada {tok_in}, saída {tok_out} · {cost}"
        )
    if iso is not None and iso.verdict != "nao_usada":
        txt = {
            "isolada": "isolada em todas as sessões verificadas (não é garantia absoluta)",
            "violada": "VIOLADA: chamadas à IA interrompidas; nenhuma chamada foi feita depois "
            "da detecção (veja em qual etapa ela ocorreu)",
            "inconclusiva": "INCONCLUSIVA: chamadas à IA interrompidas antes do envio de dados",
            "bloqueada": "BLOQUEADA: chamadas à IA não feitas",
        }[iso.verdict]
        lines.append(f"Isolamento da IA (Claude CLI {iso.cli_version or '?'}): {txt}")
        for f in iso.findings[:6]:
            lines.append(f"  {f.get('code')}: {f.get('detail', '')[:200]}")
        if iso.verdict != "isolada":
            lines.append("  Diagnóstico: `sdqe diagnosticar` (só dados sintéticos)")
    return lines
