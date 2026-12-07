"""Aplicação mínima usada como fixture dos testes do SDQE."""


def reservar(quantidade: int, estoque: int) -> bool:
    return quantidade > 0 and quantidade <= estoque


def frete_gratis(valor: float, cadastrado: bool) -> bool:
    return cadastrado and valor >= 100
