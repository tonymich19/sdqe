"""Defeitos estáticos que impedem um teste gerado de ser qualificado."""

from __future__ import annotations

from sdqe.agents.test_quality import python_test_defects, text_test_defects

PY = """
from unittest.mock import patch
from app.estoque import reservar, frete_gratis
import app.estoque as est


def test_ca_001_ok():
    assert reservar(6, 5) is False


def test_ca_001_vazio():
    reservar(6, 5)


def test_ca_001_tautologia():
    assert True


def test_ca_001_mesmo_lado():
    x = reservar(1, 1)
    assert x == x


def test_ca_002_oraculo():
    assert reservar(5, 5) == reservar(5, 5)


def test_ca_003_oraculo_indireto():
    assert frete_gratis(100, True) == (frete_gratis(100, True) and True)


def test_ca_003_mock():
    with patch("app.estoque.frete_gratis", return_value=True):
        assert frete_gratis(1, False) is True


def test_ca_003_monkeypatch(monkeypatch):
    monkeypatch.setattr(est, "frete_gratis", lambda v, c: True)
    assert est.frete_gratis(1, False) is True


def test_ca_004_raises():
    import pytest
    with pytest.raises(ValueError):
        int("x")
"""


def _codes(text: str) -> dict[str, list[str]]:
    return {k: [d.code for d in v] for k, v in python_test_defects(text, {"app"}).items()}


def test_python_detecta_testes_que_nao_validam_nada() -> None:
    c = _codes(PY)
    assert c["test_ca_001_ok"] == []
    assert c["test_ca_004_raises"] == []
    assert c["test_ca_001_vazio"] == ["sem_assercao"]
    assert c["test_ca_001_tautologia"] == ["assercao_tautologica"]
    assert c["test_ca_001_mesmo_lado"] == ["assercao_tautologica"]
    assert "assercao_tautologica" in c["test_ca_002_oraculo"]
    assert c["test_ca_003_oraculo_indireto"] == ["implementacao_como_oraculo"]
    assert c["test_ca_003_mock"] == ["mock_do_comportamento_testado"]
    assert c["test_ca_003_monkeypatch"] == ["mock_do_comportamento_testado"]


def test_heuristica_para_outras_linguagens() -> None:
    js = """
test("CA-001 recusa", () => { expect(reservar(6, 5)).toBe(false); });
test("CA-002 vazio", () => { reservar(5, 5); });
it('CA-003 tautologia', () => { expect(true).toBe(true); });
"""
    c = {k: [d.code for d in v] for k, v in text_test_defects(js).items()}
    assert c == {
        "CA-001 recusa": [],
        "CA-002 vazio": ["sem_assercao"],
        "CA-003 tautologia": ["assercao_tautologica"],
    }
