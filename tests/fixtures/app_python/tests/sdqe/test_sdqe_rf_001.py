from app.estoque import reservar


def test_ca_001_recusa_acima_do_estoque():
    assert reservar(6, 5) is False


def test_ca_002_aceita_igual_ao_estoque():
    assert reservar(5, 5) is True
