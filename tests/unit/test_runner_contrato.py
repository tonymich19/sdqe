"""Contrato de comparação do Golden v2 (auditoria de 05/12, AC-232..235, DEF-GOLDEN-002).

Estados distintos (passou, falhou, não avaliado, não executado, fixture inválida, pendente de
revisão humana); ausente, nulo e lista vazia não são equivalentes; campo obrigatório sem
comparação invalida a aprovação; todo campo do Golden aparece na matriz de comparação.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from sdqe import golden_mutacao as gm
from sdqe import golden_v2

MATRIX = Path(__file__).resolve().parents[2] / "docs/releases/0.2.0/RUNNER_AUDIT.md"


def _case(**changes: Any) -> golden_v2.Case:
    data = copy.deepcopy(gm.BASE_CASE)
    for path, value in changes.items():
        node = data
        *head, last = path.split(".")
        for k in head:
            node = node[k]
        if value is ...:
            node.pop(last, None)
        else:
            node[last] = value
    return golden_v2.Case.model_validate(data)


def _outcome(case: golden_v2.Case) -> str:
    return golden_v2.outcome_of(golden_v2.compare(case, gm.base_report()))


def test_criterio_excluido_esperado_e_ausente_no_resultado_reprova() -> None:
    # DEF-GOLDEN-002: o G2-031 passou porque "excluded" não era comparado.
    rep = gm.m01_remove_excluido(gm.base_report())
    checks = golden_v2.compare(_case(), rep)
    assert golden_v2.outcome_of(checks) == "falhou"
    assert {"excluidos", "motivo_exclusao:CA-003", "criterios_reconhecidos"} <= {
        c.field for c in checks if c.status == "divergente"
    }


def test_exclusao_ausente_da_expectativa_nao_equivale_a_lista_vazia() -> None:
    # Sem "excluded": nenhuma exclusão pode aparecer (o resultado base tem CA-003 excluído).
    checks = golden_v2.compare(_case(**{"expected.coverage.excluded": ...}), gm.base_report())
    bad = {c.field for c in checks if c.status == "divergente"}
    assert "nao_aplicavel_inesperado" in bad
    # Lista vazia explícita: compara e também reprova.
    checks = golden_v2.compare(_case(**{"expected.coverage.excluded": []}), gm.base_report())
    assert "excluidos" in {c.field for c in checks if c.status == "divergente"}


def test_dependencia_none_nao_avalia_e_lista_vazia_compara() -> None:
    obs = copy.deepcopy(gm.BASE_CASE["expected"]["obligations"])
    obs[1].pop("depends_on")
    checks = golden_v2.compare(_case(**{"expected.obligations": obs}), gm.base_report())
    assert not [c for c in checks if c.field.startswith("dependencias:")]
    obs[1]["depends_on"] = []
    checks = golden_v2.compare(_case(**{"expected.obligations": obs}), gm.base_report())
    (dep,) = [c for c in checks if c.field.startswith("dependencias:")]
    assert dep.status == "divergente"  # o obtido tem CA-001 obrigatória


def test_viabilidade_no_formato_antigo_deixa_o_caso_nao_avaliado() -> None:
    case = _case(**{"expected.operational": ..., "expected.coverage.feasibility": "viavel"})
    checks = golden_v2.compare(case, gm.base_report())
    (chk,) = [c for c in checks if c.field == "viabilidade_operacional"]
    assert chk.status == "nao_avaliado"
    assert golden_v2.outcome_of(checks) == "nao_avaliado"


def test_trecho_esperado_fora_do_documento_e_fixture_invalida(tmp_path: Path) -> None:
    obs = copy.deepcopy(gm.BASE_CASE["expected"]["obligations"])
    obs[0]["excerpt"] = "texto que não está na entrada"
    case = _case(**{"expected.obligations": obs})
    assert golden_v2.fixture_problems(case)
    res = golden_v2.run_case(case, None)
    assert res.outcome == "fixture_invalida"


def test_criterio_esperado_inexistente_e_fixture_invalida() -> None:
    case = _case(**{"expected.criteria": ["CA-001", "CA-777"]})
    assert any("CA-777" in p for p in golden_v2.fixture_problems(case))


def test_caso_aprovado_nao_avaliado_conta_no_placar_sem_passar(tmp_path: Path) -> None:
    approved = {
        "state": "aprovado",
        "by": "Pessoa Fictícia",
        "on": "2026-12-05",
        "approved_version": 1,
        "source": "teste",
        "record": "HUM-999",
    }
    case = _case(approval=approved)
    assert case.effective_approval() == "aprovado"
    res = golden_v2.CaseResult(
        id="G2-990",
        category="x",
        split="desenvolvimento",
        approval="aprovado",
        outcome="nao_avaliado",
    )
    assert res.outcome in golden_v2.SCORED_OUTCOMES


def test_estados_e_campos_informativos_declarados() -> None:
    assert set(golden_v2.Outcome.__args__) == {  # type: ignore[attr-defined]
        "passou",
        "falhou",
        "nao_avaliado",
        "nao_executado",
        "fixture_invalida",
    }
    assert set(golden_v2.Review.__args__) == {"aprovado", "pendente_revisao_humana"}  # type: ignore[attr-defined]
    rep = golden_v2.GoldenV2Report(
        dataset_version="x",
        held_out_used=False,
        ai=False,
        cases=[],
        scored_total=0,
        scored_passed=0,
        pending_total=0,
        field_agreement={},
    )
    text = golden_v2.summarize(rep)
    assert "Campos informativos, fora do placar" in text
    assert "não avaliados" in text
    assert "fixture inválida" in text


def _fields(model: type[BaseModel], prefix: str = "") -> list[str]:
    out = []
    for name, info in model.model_fields.items():
        out.append(prefix + name)
        ann = info.annotation
        for arg in (*getattr(ann, "__args__", ()), ann):
            inner = getattr(arg, "__args__", (arg,))
            for t in inner:
                if isinstance(t, type) and issubclass(t, BaseModel):
                    out += _fields(t, f"{prefix}{name}.")
    return out


def test_todo_campo_do_golden_esta_na_matriz_de_comparacao() -> None:
    text = MATRIX.read_text("utf-8")
    missing = [f for f in _fields(golden_v2.Expected) if f"`{f}`" not in text]
    missing += [
        f"input.{k}"
        for k in (
            "document",
            "document_type",
            "sources",
            "simulated_ai_answer",
            "expected_discarded",
            "expected_feasibility",
        )
        if f"`input.{k}`" not in text
    ]
    missing += [f for f in ("approval", "split", "history", "version") if f"`{f}`" not in text]
    assert missing == []
