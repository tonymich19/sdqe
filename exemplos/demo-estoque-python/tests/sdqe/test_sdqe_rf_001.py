# SDQE-GERADO {"requirement": "RF-001", "fingerprint": "3f4baaa28234b741", "plan": [{"criterion_id": "CA-001", "automatable": true, "reason": null, "test_names": ["test_ca_001_recusa_reserva_acima_do_estoque"]}, {"criterion_id": "CA-002", "automatable": true, "reason": null, "test_names": ["test_ca_002_aceita_reserva_igual_ao_estoque"]}]}
"""Testes SDQE para RF-001 - Reserva limitada ao estoque."""

from app.estoque import reservar


def test_ca_001_recusa_reserva_acima_do_estoque():
    # CA-001: reservar 6 unidades com 5 em estoque deve ser recusado
    assert reservar(6, 5) is False


def test_ca_002_aceita_reserva_igual_ao_estoque():
    # CA-002: reservar 5 unidades com 5 em estoque deve ser aceito
    assert reservar(5, 5) is True
