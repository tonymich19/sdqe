# SDQE-GERADO {"requirement": "RF-002", "fingerprint": "df9c9011122713c1", "plan": [{"criterion_id": "CA-003", "automatable": true, "reason": null, "test_names": ["test_ca_003_cliente_cadastrado_pedido_100_frete_gratis"]}, {"criterion_id": "CA-004", "automatable": true, "reason": null, "test_names": ["test_ca_004_cliente_nao_cadastrado_pedido_150_frete_cobrado"]}, {"criterion_id": "CA-006", "automatable": true, "reason": null, "test_names": ["test_ca_006_cliente_cadastrado_pedido_99_frete_cobrado"]}]}
"""Testes SDQE para RF-002 - Frete grátis.

Resultados esperados derivados exclusivamente dos critérios de aceite.
"""

from app.estoque import frete_gratis


def test_ca_003_cliente_cadastrado_pedido_100_frete_gratis():
    # Dado um cliente cadastrado, quando o pedido vale 100, então o frete é grátis.
    assert frete_gratis(100, True) is True


def test_ca_004_cliente_nao_cadastrado_pedido_150_frete_cobrado():
    # Dado um cliente não cadastrado, quando o pedido vale 150, então o frete é cobrado.
    assert frete_gratis(150, False) is False


def test_ca_006_cliente_cadastrado_pedido_99_frete_cobrado():
    # Dado um cliente cadastrado, quando o pedido vale 99, então o frete é cobrado.
    assert frete_gratis(99, True) is False
