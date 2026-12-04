# SDQE-GERADO {"requirement": "RF-001", "fingerprint": "3f4baaa28234b741", "plan": [{"criterion_id": "CA-001", "automatable": true, "reason": "Regra determinística com entradas e saída booleana definidas, verificável por chamada direta à função.", "test_names": ["test_ca_001_recusa_reserva_acima_do_estoque"], "dependencies": ["app.estoque.reservar"], "manual_script": null, "manual_path": null, "approved_kind": null}, {"criterion_id": "CA-002", "automatable": true, "reason": "Regra determinística com entradas e saída booleana definidas, verificável por chamada direta à função.", "test_names": ["test_ca_002_aceita_reserva_igual_ao_estoque"], "dependencies": ["app.estoque.reservar"], "manual_script": null, "manual_path": null, "approved_kind": null}]}
from app.estoque import reservar


def test_ca_001_recusa_reserva_acima_do_estoque():
    assert reservar(6, 5) is False


def test_ca_002_aceita_reserva_igual_ao_estoque():
    assert reservar(5, 5) is True
