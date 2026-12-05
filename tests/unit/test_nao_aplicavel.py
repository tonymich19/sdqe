"""REQ-14: só a spec marca não aplicabilidade, com motivo (AC-120..122)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from semantica_helpers import critical, spec

from sdqe.semantica import ObligationProposal, decide, not_applicable_marks


def test_marcacao_explicita() -> None:
    doc = spec(
        "[não aplicável: o app não tem versão móvel] A tela deve caber em 320 px.",
        "A reserva deve ser gravada.",
    )
    assert not_applicable_marks(doc) == {"CA-001": "o app não tem versão móvel"}
    d = decide(doc, {}, [critical("CA-001", term="caber")])
    crit = d.criterion("CA-001")
    assert crit.decision == "nao_aplicavel"
    assert crit.testability == "nao_aplicavel"
    assert crit.not_applicable_reason == "o app não tem versão móvel"
    assert d.not_applicable == ["CA-001"]
    assert d.criterion("CA-002").decision == "liberado"


def test_marcacao_sem_motivo() -> None:
    doc = spec("[cancelado] A tela deve caber em 320 px.")
    assert not_applicable_marks(doc) == {"CA-001": None}
    d = decide(doc, {}, [])
    assert d.criterion("CA-001").decision == "liberado"  # continua no denominador
    (alerta,) = d.alerts
    assert alerta.code == "NAO_APLICAVEL_SEM_MOTIVO"
    assert alerta.severity.value == "Warning"
    assert alerta.location.criterion_id == "CA-001"


def test_ia_nao_marca_nao_aplicavel() -> None:
    with pytest.raises(ValidationError):
        ObligationProposal.model_validate({"excerpt": "x", "testability": "nao_aplicavel"})
    with pytest.raises(ValidationError):
        ObligationProposal.model_validate({"excerpt": "x", "applicability": "nao_aplicavel"})
