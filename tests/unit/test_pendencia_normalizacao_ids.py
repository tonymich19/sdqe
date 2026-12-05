"""Pendência do núcleo registrada no M3 do dashboard (docs/pendencias/normalizacao-ids-rastreabilidade.md).

``sdqe rastrear`` aceita o ID do teste na forma de caminho (``tests/t.py::test_a``), mas a
conformidade (``indicadores.calculos``) e o mapa de critérios da mutação da spec comparam o ID
gravado com o ``test_id`` da execução, que vem na forma com pontos (``tests.t::test_a``), por
inclusão de texto (``ln.test in t.test_id``). A revisão das asserções gravada na forma de caminho
nunca é encontrada e o critério fica em ``indicio_conformidade`` (``assercoes_nao_revisadas``).

O teste de reprodução está marcado ``xfail(strict=True)``: o defeito não foi corrigido (o M3 não
altera o núcleo). Quando a correção entrar, o teste passa, o ``strict`` reprova a suíte e a
marcação deve ser retirada.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from indicadores_base import TEST_FILES, Runs, crit, files_inputs, human_records, link

from sdqe.indicadores import calcular, canonical_json

DOTTED = "tests.t::test_a"  # forma do execution.json (adaptador pytest)
PATH = "tests/t.py::test_a"  # forma aceita por ``sdqe rastrear``


def _state(runs: Runs, trace_id: str) -> dict[str, Any]:
    c = crit("A", origin="oficial")
    c["tests"][0]["test_id"] = DOTTED
    ref = files_inputs()
    runs.cycle(
        [c], records=human_records(links=[link(trace_id, "A")]), test_files=TEST_FILES, inputs=ref
    )
    doc = json.loads(canonical_json(calcular(runs.root, reference=ref)))
    sc = doc["indicators"]["specification_compliance"]
    item: dict[str, Any] = next(i for i in sc["items"] if i["id"] == "A")
    return item


def test_controle_forma_com_pontos_e_conforme(tmp_path: Any) -> None:
    assert _state(Runs(tmp_path), DOTTED)["state"] == "conforme"


@pytest.mark.xfail(
    strict=True, reason="pendência do núcleo: ID em forma de caminho não é normalizado"
)
def test_forma_de_caminho_deveria_ser_conforme(tmp_path: Any) -> None:
    assert _state(Runs(tmp_path), PATH)["state"] == "conforme"
