"""Mutation testing do avaliador do Golden v2 (AC-236..238).

O avaliador aprova o resultado base e reprova cada mutação material do contrato obrigatório.
Benchmark confiável não é "todos os originais passaram": é "toda mutação material falha".
"""

from __future__ import annotations

import pytest

from sdqe import golden_mutacao as gm
from sdqe import golden_v2


def _case() -> golden_v2.Case:
    return golden_v2.Case.model_validate(gm.BASE_CASE)


def test_resultado_base_passa_em_todos_os_campos() -> None:
    checks = golden_v2.compare(_case(), gm.base_report())
    assert [c.field for c in checks if not c.ok] == []
    assert golden_v2.outcome_of(checks) == "passou"
    assert golden_v2.fixture_problems(_case()) == []


@pytest.mark.parametrize(("mid", "desc", "fn"), gm.MUTATIONS, ids=[m[0] for m in gm.MUTATIONS])
def test_toda_mutacao_material_reprova(mid: str, desc: str, fn: object) -> None:
    checks = golden_v2.compare(_case(), fn(gm.base_report()))  # type: ignore[operator]
    assert golden_v2.outcome_of(checks) == "falhou", f"{mid} ({desc}) passou"


def test_lista_cobre_as_doze_mutacoes_pedidas_e_as_da_rodada_3() -> None:
    assert [m[0] for m in gm.MUTATIONS] == [f"M{i:02d}" for i in range(1, 17)]
    ok, results = gm.run_mutations()
    assert ok
    assert all(r.detected for r in results)
