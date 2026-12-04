"""RF06: quatro famílias de operadores e fórmula do Mutation Score."""

from __future__ import annotations

import pytest

from sdqe.mutation.engine import compute_score, spread_sample
from sdqe.mutation.operators import Mutation, python_mutations, typescript_mutations

PY = '''"""docstring com >= e True e 18"""
def elegivel(idade, ativo):
    # comentário com and e 10
    return idade >= 18 and ativo == True or "texto <= 5" == "x"
'''


def _pairs(muts):  # type: ignore[no-untyped-def]
    return {(m.family, m.original, m.replacement) for m in muts}


def test_python_quatro_familias_sem_tocar_strings_e_comentarios() -> None:
    muts = python_mutations(PY, "app.py")
    pairs = _pairs(muts)
    assert ("comparador", ">=", ">") in pairs
    assert ("comparador", "==", "!=") in pairs
    assert ("logico", "and", "or") in pairs
    assert ("logico", "or", "and") in pairs
    assert ("booleano", "True", "False") in pairs
    assert ("limite_numerico", "18", "19") in pairs
    assert ("limite_numerico", "18", "17") in pairs
    assert all(m.line == 4 for m in muts)  # nada na docstring (1) nem no comentário (3)
    assert ("comparador", "<=", "<") not in pairs  # estava dentro de string


def test_aplicacao_de_mutacao_e_ids_estaveis() -> None:
    muts = python_mutations(PY, "app.py")
    m = next(x for x in muts if x.original == ">=")
    out = m.apply(PY)
    assert "idade > 18 and" in out
    assert m.id == "app.py:4:18:comparador:>=->>"
    assert [x.id for x in python_mutations(PY, "app.py")] == [x.id for x in muts]
    with pytest.raises(ValueError, match="não se aplica"):
        m.apply(PY.replace(">=", "=="))


TS = """// comentário com >= e true
const msg = "a && b";
const t = `x || ${"y"}`;
export function elegivel(idade: number, lista: Array<number>, ativo: boolean): boolean {
  /* bloco
     com || */
  return idade >= 18 && ativo === true || lista.length > 0;
}
const x = obj.true;
"""


def test_typescript_quatro_familias_e_genericos_preservados() -> None:
    muts = typescript_mutations(TS, "src/a.ts")
    pairs = _pairs(muts)
    assert ("comparador", ">=", ">") in pairs
    assert ("comparador", "===", "!==") in pairs
    assert ("comparador", ">", ">=") in pairs  # lista.length > 0 (com espaços)
    assert ("logico", "&&", "||") in pairs
    assert ("logico", "||", "&&") in pairs
    assert ("booleano", "true", "false") in pairs
    assert ("limite_numerico", "18", "19") in pairs
    assert ("limite_numerico", "0", "1") in pairs
    assert ("limite_numerico", "0", "-1") not in pairs
    assert all(m.line == 7 for m in muts), [(m.line, m.original) for m in muts]
    # Array<number> não vira comparação; obj.true não é literal booleano.
    assert not any(m.original in {"<"} for m in muts)


@pytest.mark.parametrize(
    ("killed", "survived", "ref", "score", "display"),
    [
        (16, 4, True, 80.0, "80.0%"),  # exemplo aprovado: 16 de 20 válidas = 80%
        (0, 0, True, None, "N/A (sem mutações válidas)"),
        (5, 5, False, None, "N/A (testes de referência falharam)"),
        (3, 0, True, 100.0, "100.0%"),
    ],
)
def test_formula_do_score(
    killed: int, survived: int, ref: bool, score: float | None, display: str
) -> None:
    assert compute_score(killed, survived, ref) == (score, display)


def test_amostra_reparte_o_limite_entre_arquivos() -> None:
    """No invoice-application, os 20 primeiros mutantes caíram todos em errors.py, session.py,
    main.py e customer.py (ordem alfabética), e nenhum na regra de negócio."""

    def m(f: str, n: int) -> Mutation:
        return Mutation(f, n, 1, n, "limite_numerico", "1", "2")

    muts = [m("a.py", i) for i in range(5)] + [m("b.py", 1), m("c.py", 1), m("c.py", 2)]
    got = [(x.file, x.line) for x in spread_sample(muts, 5)]
    assert got == [("a.py", 0), ("b.py", 1), ("c.py", 1), ("a.py", 1), ("c.py", 2)]
    assert len(spread_sample(muts, 100)) == len(muts)
