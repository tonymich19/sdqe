"""Apoio aos testes do motor semântico da 0.2.0 (dados fictícios)."""

from __future__ import annotations

from sdqe.contracts import Alert, Location, Severity, SpecDocument
from sdqe.spec.parser import parse_text


def spec(*criteria: str, description: str = "Regra fictícia.", req: str = "RF-001") -> SpecDocument:
    lines = [f"# Spec\n\n## {req} — Exemplo\n\n### Descrição\n{description}\n\n"]
    lines.append("### Critérios de aceite\n")
    lines += [f"- CA-{i:03d}: {text}\n" for i, text in enumerate(criteria, 1)]
    return parse_text("".join(lines), "spec.md").document


def critical(cid: str, term: str | None = None, code: str = "TERMO_SEM_DEFINICAO") -> Alert:
    return Alert(
        id="AL-001",
        severity=Severity.CRITICAL,
        code=code,
        message="fictício",
        location=Location(line=1, requirement_id="RF-001", criterion_id=cid),
        source="semantica",
        term=term,
    )


def warning(cid: str, term: str | None = None, code: str = "FRONTEIRA_ABERTA") -> Alert:
    return critical(cid, term, code).model_copy(update={"severity": Severity.WARNING})
