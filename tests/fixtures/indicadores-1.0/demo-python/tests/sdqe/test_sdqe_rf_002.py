# SDQE-GERADO {"requirement": "RF-002", "fingerprint": "df9c9011122713c1", "plan": [{"criterion_id": "CA-003", "automatable": true, "reason": "Função pura com entradas e saída booleana verificáveis.", "test_names": ["test_ca_003_cadastrado_pedido_100_frete_gratis"], "dependencies": ["app.estoque.frete_gratis"], "manual_script": null, "manual_path": null, "approved_kind": null}, {"criterion_id": "CA-004", "automatable": true, "reason": "Função pura com entradas e saída booleana verificáveis.", "test_names": ["test_ca_004_nao_cadastrado_pedido_150_frete_cobrado"], "dependencies": ["app.estoque.frete_gratis"], "manual_script": null, "manual_path": null, "approved_kind": null}, {"criterion_id": "CA-006", "automatable": true, "reason": "Função pura com entradas e saída booleana verificáveis.", "test_names": ["test_ca_006_cadastrado_pedido_99_frete_cobrado"], "dependencies": ["app.estoque.frete_gratis"], "manual_script": null, "manual_path": null, "approved_kind": null}]}
from app.estoque import frete_gratis


def test_ca_003_cadastrado_pedido_100_frete_gratis():
    assert frete_gratis(100, True) is True


def test_ca_004_nao_cadastrado_pedido_150_frete_cobrado():
    assert frete_gratis(150, False) is False


def test_ca_006_cadastrado_pedido_99_frete_cobrado():
    assert frete_gratis(99, True) is False
