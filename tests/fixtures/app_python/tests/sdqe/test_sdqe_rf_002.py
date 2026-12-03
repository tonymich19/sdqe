from app.estoque import frete_gratis


def test_ca_003_cadastrado_com_100_tem_frete_gratis():
    assert frete_gratis(100, True) is True


def test_ca_004_nao_cadastrado_paga_frete():
    assert frete_gratis(150, False) is False
