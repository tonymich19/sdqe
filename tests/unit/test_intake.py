"""REQ-03 (SEM-008): classificação documental explícita, corrigível pela pessoa."""

from __future__ import annotations

import pytest

from sdqe.intake.classificacao import DOCUMENT_TYPES, classify, profile, suggest_type

RF_CA = "## RF-001 — Reservas\n\n### Critérios de aceitação\n- CA-001: o status deve ser X.\n"
GHERKIN = "Feature: Reservas\n\n  Scenario: confirmar\n    Given algo\n    Then o status é X\n"
OPENAPI = "openapi: 3.0.0\ninfo:\n  title: API\npaths: {}\n"
MANUAL = "# CT-01\n\n| Passo | Ação | Resultado esperado |\n| --- | --- | --- |\n| 1 | a | b |\n"
CHECKLIST = "# Deploy\n\n- [ ] revisar changelog\n- [ ] avisar o time\n- [x] backup\n"
STORY = "# História\n\nComo hóspede, quero cancelar a reserva, para não pagar.\n"
PLANO = "# Plano de teste — reservas\n\n## Escopo\nconfirmação\n\n## Critério de saída\n95%\n"
SUPORTE = "# Chamado 123\n\nPassos para reproduzir:\n1. abrir\n\nComportamento observado: erro\n"
PRD = "# PRD — Reservas\n\n## Regras de negócio\n- RN-001: reservas expiram.\n"
HIBRIDO = (
    STORY
    + "\n## Critérios\n- CA-001: o status deve ser X.\n\n## Release\n- [ ] manual\n- [ ] avisar\n"
)


def test_tipos_minimos() -> None:
    assert set(DOCUMENT_TYPES) == {
        "functional_spec",
        "prd",
        "user_story",
        "api_spec",
        "gherkin",
        "manual_test_case",
        "test_plan",
        "process_checklist",
        "support_report",
        "hybrid",
        "unknown",
    }
    for t in DOCUMENT_TYPES:
        profile(t)  # todo tipo tem perfil de análise


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (RF_CA, "functional_spec"),
        (GHERKIN, "gherkin"),
        (OPENAPI, "api_spec"),
        (MANUAL, "manual_test_case"),
        (CHECKLIST, "process_checklist"),
        (STORY, "user_story"),
        (PLANO, "test_plan"),
        (SUPORTE, "support_report"),
        (PRD, "prd"),
        (HIBRIDO, "hybrid"),
        ("Um texto qualquer sem estrutura reconhecível.", "unknown"),
        ("", "unknown"),
    ],
)
def test_sugestao_por_marcadores(text: str, expected: str) -> None:
    tipo, markers = suggest_type(text)
    assert tipo == expected
    assert (markers == []) == (expected == "unknown")


def test_tipo_declarado_prevalece_sobre_sugestao() -> None:
    c = classify(CHECKLIST, declared="functional_spec")
    assert c.effective == "functional_spec"
    assert c.suggested == "process_checklist"
    assert c.declared == "functional_spec"
    assert c.markers  # a sugestão continua registrada com os marcadores
    assert c.corrected_by_person is True
    sem = classify(CHECKLIST)
    assert sem.effective == "process_checklist"
    assert sem.declared is None
    assert sem.corrected_by_person is False


def test_tipo_declarado_invalido_e_recusado() -> None:
    with pytest.raises(ValueError, match="tipo de documento"):
        classify(RF_CA, declared="especificacao")


def test_perfis_dos_tipos_sem_comportamento_funcional() -> None:
    for t in ("process_checklist", "test_plan", "support_report", "unknown"):
        p = profile(t)
        assert p.functional_checks is False, t
        assert p.may_release is False, t
    for t in ("functional_spec", "user_story", "gherkin", "manual_test_case", "api_spec"):
        assert profile(t).functional_checks is True, t
        assert profile(t).may_release is True, t
    assert profile("hybrid").per_section is True


def test_spec_rf_ca_que_cita_o_prd_continua_spec_funcional() -> None:
    """Regressão (0.1.3): spec com RF/CA e seção 'Origem no PRD' não vira PRD."""
    spec = (
        "# Spec\n\n## RF-001 — Reserva\n\n### Origem no PRD\n- RN-001\n\n"
        "### Critérios de aceite\n- CA-001: a reserva deve ser recusada.\n"
    )
    cls = classify(spec)
    assert cls.effective == "functional_spec"
    assert "prd:regra_rn" in cls.markers


def test_prd_que_cita_criterios_continua_prd() -> None:
    assert classify(PRD + "- CA-001: exemplo citado.\n").effective == "prd"
