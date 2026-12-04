"""REQ-04 (SEM-016, SEM-017): normalização sem perda e com origem textual."""

from __future__ import annotations

from pathlib import Path

import pytest

from sdqe.intake.normalizacao import normalize
from sdqe.spec.parser import parse_text

ROOT = Path(__file__).resolve().parents[2]

GHERKIN = """Feature: Reservas

  Background:
    Given um usuário autenticado

  Scenario Outline: limite de hóspedes
    When ele reserva para <n> hóspedes
    Then a reserva deve ser <resultado>
    And o total de hóspedes é gravado

    Examples:
      | n | resultado |
      | 4 | aceita    |
      | 5 | recusada  |

  Scenario: cancelar
    When ele cancela a reserva
    Then o status deve ser "Cancelada"
"""

MANUAL = """# CT-01 Confirmar reserva

| Passo | Ação | Resultado esperado |
| --- | --- | --- |
| 1 | Abrir a reserva pendente | Botão Confirmar habilitado |
| 2 | Clicar em Confirmar | Status exibido "Confirmada" |
| 3 | Fechar a tela |  |
"""


@pytest.mark.parametrize(
    "spec",
    [
        "exemplos/demo-estoque-python/spec/requisitos.md",
        "exemplos/demo-estoque-ts/spec/requisitos.md",
    ],
)
def test_rf_ca_compativel_com_0_1_3(spec: str) -> None:
    text = (ROOT / spec).read_text("utf-8")
    doc = parse_text(text, spec).document
    norm = normalize(text, "functional_spec", source_id="spec", path=spec)
    esperado = [(c.id, c.line) for _, c in doc.all_criteria()]
    obtido = [(e.ref, e.line_start) for e in norm.elements if e.kind == "acceptance_criterion"]
    assert obtido == esperado
    assert norm.document is not None
    assert norm.document == doc  # o SpecDocument é o mesmo da 0.1.3


def test_elementos_tem_origem_textual() -> None:
    for text, tipo in ((GHERKIN, "gherkin"), (MANUAL, "manual_test_case")):
        lines = text.splitlines()
        norm = normalize(text, tipo, source_id="doc-1")
        assert norm.elements
        for e in norm.elements:
            assert e.source_id == "doc-1"
            assert 1 <= e.line_start <= e.line_end <= len(lines)
            original = "\n".join(lines[e.line_start - 1 : e.line_end])
            assert e.text == original  # linhas originais, sem reescrita
            assert e.excerpt in e.text  # o trecho exato está dentro delas


def test_gherkin_preserva_background_e_tabelas() -> None:
    norm = normalize(GHERKIN, "gherkin", source_id="g")
    kinds = [e.kind for e in norm.elements]
    assert "background" in kinds
    scenarios = [e for e in norm.elements if e.kind == "scenario"]
    bg = next(e for e in norm.elements if e.kind == "background")
    assert len(scenarios) == 2
    assert all(bg.id in s.links for s in scenarios)  # Background ligado a cada cenário
    steps = [e for e in norm.elements if e.kind == "step" and e.parent == scenarios[0].id]
    assert [s.text.strip().split()[0] for s in steps] == ["When", "Then", "And"]  # ordem mantida
    table = next(e for e in norm.elements if e.kind == "table")
    assert table.parent == scenarios[0].id
    assert "| 5 | recusada  |" in table.text
    criterios = [e for e in norm.elements if e.kind == "acceptance_criterion"]
    assert [c.text.strip() for c in criterios] == [
        "Then a reserva deve ser <resultado>",
        "And o total de hóspedes é gravado",
        'Then o status deve ser "Cancelada"',
    ]
    assert norm.suspected_losses == []


def test_caso_manual_vira_passos_e_resultados() -> None:
    norm = normalize(MANUAL, "manual_test_case", source_id="m")
    resultados = [e.excerpt for e in norm.elements if e.kind == "acceptance_criterion"]
    assert resultados == ["Botão Confirmar habilitado", 'Status exibido "Confirmada"']
    assert [e.line_start for e in norm.elements if e.kind == "step"] == [5, 6, 7]
    assert [p.line for p in norm.suspected_losses] == [7]  # passo sem resultado esperado


def test_prosa_nao_vira_criterio() -> None:
    texto = "# Notas\n\nO sistema deve enviar um e-mail ao confirmar a reserva.\n"
    for tipo in ("functional_spec", "unknown", "user_story", "support_report"):
        norm = normalize(texto, tipo, source_id="n")
        assert [e for e in norm.elements if e.kind == "acceptance_criterion"] == [], tipo


@pytest.mark.parametrize(
    ("texto", "tipo", "motivo"),
    [
        (
            "## RF-001 — X\n\n### Critérios de aceite\n"
            "- CA-001: Conforme a tabela acima, o desconto deve ser aplicado por faixa.\n",
            "functional_spec",
            "tabela",
        ),
        ("Feature: X\n\n  Scenario: a\n    Then o status é X\n", "gherkin", "When"),
        (
            "Feature: X\n\n  Scenario Outline: a\n    When reserva <n>\n    Then ok\n",
            "gherkin",
            "Examples",
        ),
        (
            "Feature: X\n\n  Scenario Outline: a\n    When reserva <n>\n    Then ok\n\n"
            "    Examples:\n      | n |\n",
            "gherkin",
            "sem linhas",
        ),
        ("- CA-001: O termo, conforme definido acima, deve valer.\n", "functional_spec", "defini"),
    ],
)
def test_perda_de_conversao_e_achado_proprio(texto: str, tipo: str, motivo: str) -> None:
    norm = normalize(texto, tipo, source_id="c")
    assert norm.suspected_losses, texto
    p = norm.suspected_losses[0]
    assert p.code == "conversao_suspeita"
    assert motivo in p.reason
    assert p.excerpt in texto


def test_tipo_sem_normalizacao_dedicada_registra_limitacao() -> None:
    norm = normalize("openapi: 3.0.0\n", "api_spec", source_id="a")
    assert norm.elements == []
    assert norm.limitations  # registrada, nunca silenciosa
