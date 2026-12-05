"""REQ-18 / AC-160, AC-162, AC-163: estrutura do Golden v2 (proposta, sem adjudicação)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "golden" / "semantica-v2.json"
DECISIONS = ROOT / "docs" / "releases" / "0.2.0" / "DECISIONS.md"

CATEGORIAS_DO_PROMPT = 29
CAMPOS = {"input", "expected", "justification", "origin", "approval"}
ESPERADO = {"obligations", "findings", "testability", "decision", "coverage"}
TESTABILIDADE = {"total", "parcial", "impossivel", "indeterminada", "nao_aplicavel"}
DECISAO = {"liberado", "liberado_parcialmente", "bloqueado", "pendente_revisao", "nao_aplicavel"}
DECISAO_OBRIGACAO = {"liberado", "bloqueado", "pendente_revisao"}


def _doc() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(GOLDEN.read_text("utf-8"))
    return data


def test_categorias_e_campos() -> None:
    doc = _doc()
    assert len(doc["categories"]) == CATEGORIAS_DO_PROMPT
    usadas = {c["category"] for c in doc["cases"]}
    assert usadas == set(doc["categories"])
    ids = [c["id"] for c in doc["cases"]]
    assert len(ids) == len(set(ids))
    for c in doc["cases"]:
        assert c.keys() >= CAMPOS, c["id"]
        assert c["expected"].keys() >= ESPERADO, c["id"]
        assert c["input"]["document"].strip(), c["id"]
        assert c["expected"]["testability"] in TESTABILIDADE, c["id"]
        assert c["expected"]["decision"] in DECISAO, c["id"]
        assert len(c["justification"]) >= 10, c["id"]
        assert c["split"] in {"desenvolvimento", "avaliacao"}, c["id"]
        for ob in c["expected"]["obligations"]:
            assert ob["decision"] in DECISAO_OBRIGACAO, c["id"]
            assert ob["testability"] in TESTABILIDADE, c["id"]


def test_trechos_das_obrigacoes_estao_no_documento() -> None:
    """Obrigação esperada nunca traz texto que o documento de entrada não tem."""
    for c in _doc()["cases"]:
        for ob in c["expected"]["obligations"]:
            assert ob["excerpt"] in c["input"]["document"], (c["id"], ob["excerpt"])


def test_casos_reservados_existem_nos_dois_splits() -> None:
    splits = {c["split"] for c in _doc()["cases"]}
    assert splits == {"desenvolvimento", "avaliacao"}


def test_expectativa_ia_nao_aprovada() -> None:
    hum = set(re.findall(r"^###\s+(HUM-\d+)", DECISIONS.read_text("utf-8"), re.M))
    for c in _doc()["cases"]:
        approval = c["approval"]
        proposta = c["origin"] in {"proposta_ia", "proposta_adjudicacao_humana"}
        if proposta and approval["state"] != "aprovado":
            assert approval["by"] is None, c["id"]
            assert approval["approved_version"] is None, c["id"]
            continue
        # Aprovado só com registro humano existente e preso à versão do caso.
        assert approval["state"] == "aprovado", c["id"]
        assert approval["record"] in hum, c["id"]
        assert approval["approved_version"] == c["version"], c["id"]


def test_origem_nao_e_sdqe() -> None:
    for c in _doc()["cases"]:
        assert c["origin"] in {
            "proposta_ia",
            "proposta_adjudicacao_humana",  # proposta da pessoa ainda não confirmada (DEC-12)
            "politica_aprovada",
            "tecnico_objetivo",
            "pessoa",
        }
        assert "sdqe" not in c["origin"].lower()


def test_versao_anterior_preservada_no_historico() -> None:
    """Nenhuma expectativa some em silêncio: versão > 1 guarda as anteriores inteiras."""
    for c in _doc()["cases"]:
        hist = c.get("history", [])
        assert [h["version"] for h in hist] == list(range(1, c["version"])), c["id"]
        for h in hist:
            assert h["reason"].strip(), c["id"]
            assert h["expected"].keys() >= ESPERADO, c["id"]
