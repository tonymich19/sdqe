"""Chamada real ao Claude Code CLI. Só roda com SDQE_LIVE=1 (custa tokens e exige login)."""

from __future__ import annotations

import os

import pytest

from sdqe.agents.spec_analyzer import analyze
from sdqe.llm.claude_cli import ClaudeCLI
from sdqe.spec.parser import parse_text

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("SDQE_LIVE") != "1", reason="defina SDQE_LIVE=1"),
]


def test_revisao_semantica_real_aponta_termo_vago_como_critical() -> None:
    spec = (
        "## RF-001 — Prazo\n\n### Descrição\nA entrega deve ser rápida.\n\n"
        "### Critérios de aceite\n- CA-001: Ao confirmar o pedido, a entrega ocorre em prazo "
        "razoável.\n"
    )
    rep = analyze(parse_text(spec), ClaudeCLI(retries=1))
    assert rep.semantic_review == "executada"
    assert "RF-001" in rep.blocked_requirements
