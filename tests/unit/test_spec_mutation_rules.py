"""Regras determinísticas da mutação da especificação (operadores e classificação)."""

from __future__ import annotations

import pytest

from sdqe.contracts import ExecutionReport, MutationStatus, StepError, TestOutcome, TestResult
from sdqe.contracts.spec import AcceptanceCriterion, Requirement
from sdqe.contracts.spec_mutation import InvalidReason, SpecMutant, SpecOperator
from sdqe.mutation import spec_operators as ops
from sdqe.mutation.engine import Equivalence
from sdqe.mutation.spec_engine import classify, mutated_spec_text


def _mut(cid: str = "CA-001") -> SpecMutant:
    return SpecMutant(
        id=f"SM-{cid}-x",
        requirement_id="RF-001",
        criterion_id=cid,
        operator=SpecOperator.INVERSAO,
        original_text="a reserva deve ser recusada",
        mutated_text="a reserva deve ser aceita",
    )


def _report(
    outcomes: dict[str, TestOutcome], errors: list[StepError] | None = None
) -> ExecutionReport:
    results = [
        TestResult(
            test_id=t,
            name=t,
            outcome=o,
            message=None if o is TestOutcome.PASSED else "falhou",
        )
        for t, o in outcomes.items()
    ]
    ok = bool(results) and not errors and all(o is TestOutcome.PASSED for o in outcomes.values())
    return ExecutionReport(
        adapter="x",
        command=["x"],
        exit_code=0,
        results=results,
        global_success=ok,
        errors=errors or [],
    )


P, F, E = TestOutcome.PASSED, TestOutcome.FAILED, TestOutcome.ERROR
CRIT = {"t1": ["CA-001"], "t2": ["CA-002"]}


@pytest.mark.parametrize(
    ("text", "operator", "expected"),
    [
        ("o total deve ser pelo menos 10", ops.relational, "o total deve ser mais de 10"),
        ("total must be at least 10", ops.relational, "total must be more than 10"),
        ("total must be at least 10", ops.boundary, "total must be at least 11"),
        ("then the system shows 3 errors", ops.expected_value, "then the system shows 4 errors"),
        ("a reserva deve ser recusada", ops.boolean_inversion, "a reserva deve ser aceita"),
        ("the system rejects the change", ops.boolean_inversion, "the system accepts the change"),
        (
            "Dado um cliente cadastrado, quando vale 100, então é grátis",
            ops.condition_removal,
            "Quando vale 100, então é grátis",
        ),
        ("o campo e-mail é obrigatório", ops.condition_removal, "o campo e-mail é opcional"),
        (
            "status changes from Draft to Issued",
            ops.transition,
            "status changes from Issued to Draft",
        ),
        ("Draft → Issued is allowed", ops.transition, "Issued → Draft is allowed"),
    ],
)
def test_cada_operador_faz_uma_mudanca_semantica(text, operator, expected) -> None:
    assert expected in [m for m, _ in operator(text)]


def test_inversao_nao_gera_sinonimos_repetidos_do_mesmo_trecho() -> None:
    out = ops.boolean_inversion("Ao reservar 5 de 5, a reserva deve ser aceita.")
    assert [m for m, _ in out] == ["Ao reservar 5 de 5, a reserva deve ser recusada."]


def test_limite_nao_confunde_valor_esperado_e_ignora_ids() -> None:
    text = "CA-010: when the total is at least 10, then 2 items are shown"
    assert [m for m, _ in ops.expected_value(text)] == [
        "CA-010: when the total is at least 10, then 3 items are shown"
    ]


def test_limite_por_requisito_reparte_entre_criterios_e_operadores() -> None:
    req = Requirement(
        id="RF-001",
        kind="funcional",
        title="t",
        description="d",
        line=1,
        criteria=(
            AcceptanceCriterion(
                id="CA-001", text="Dado X, o total deve ser pelo menos 10 e é aceito", line=2
            ),
            AcceptanceCriterion(id="CA-002", text="o pedido é recusado quando passa de 5", line=3),
        ),
    )
    pool = ops.candidates_for(req)
    chosen = ops.spread(pool, 3)
    assert len(chosen) == 3
    assert {m.criterion_id for m in chosen} == {"CA-001", "CA-002"}
    assert len({m.id for m in pool}) == len(pool)
    assert ops.spread(pool, 3) == chosen  # determinístico


def test_mutante_identico_ao_original_e_recusado() -> None:
    with pytest.raises(ValueError, match="idêntico"):
        SpecMutant(
            id="SM-CA-001-x",
            requirement_id="RF-001",
            criterion_id="CA-001",
            operator=SpecOperator.IA,
            original_text="a  b",
            mutated_text="a b",
        )


def test_spec_mutada_troca_so_o_criterio_na_copia() -> None:
    spec = "## RF-001 — T\n### Critérios de aceite\n- CA-001: a reserva deve ser recusada\n  continua\n- CA-002: outro\n"
    out = mutated_spec_text(spec, _mut())
    assert (
        out
        == "## RF-001 — T\n### Critérios de aceite\n- CA-001: a reserva deve ser aceita\n- CA-002: outro\n"
    )


def test_killed_so_quando_teste_do_criterio_que_passava_falha() -> None:
    v = classify(_mut(), {"t1": P, "t2": P}, CRIT, _report({"t1": F, "t2": P}), None)
    assert v["status"] is MutationStatus.KILLED
    assert v["killing_tests"] == ["t1"]


def test_falha_so_em_outro_criterio_nao_conta_como_killed() -> None:
    """[04/12, decisão humana] Falha fora do critério nunca é Killed nem Invalid automático:
    fica sem classificação, com diagnóstico e pedido de revisão humana."""
    v = classify(_mut(), {"t1": P, "t2": P}, CRIT, _report({"t1": P, "t2": F}), None)
    assert v["status"] is None
    assert "invalid_reason" not in v
    assert v["needs_human_review"] is True
    (d,) = v["out_of_criterion"]  # type: ignore[misc]
    assert d.test == "t2"
    assert d.diagnosis == "dependencia_ou_alteracao_indevida"


def test_falha_de_teste_sem_associacao_e_diagnosticada_como_associacao_ausente() -> None:
    v = classify(_mut(), {"t1": P, "t9": P}, CRIT, _report({"t1": P, "t9": F}), None)
    assert v["status"] is None
    (d,) = v["out_of_criterion"]  # type: ignore[misc]
    assert (d.test, d.diagnosis, d.linked_criteria) == ("t9", "associacao_ausente", [])


def test_falha_preexistente_bloqueia_em_vez_de_matar() -> None:
    v = classify(_mut(), {"t1": F, "t2": P}, CRIT, _report({"t1": F, "t2": P}), None)
    assert v["status"] is MutationStatus.INVALID
    assert v["invalid_reason"] is InvalidReason.FALHA_PREEXISTENTE


def test_teste_que_nao_executou_nao_conta_como_killed() -> None:
    v = classify(_mut(), {"t1": P, "t2": P}, CRIT, _report({"t1": E, "t2": P}), None)
    assert v["status"] is MutationStatus.INVALID
    assert v["invalid_reason"] is InvalidReason.NAO_EXECUTOU


def test_sem_teste_ligado_ao_criterio_e_nao_medido() -> None:
    """[04/12, decisão humana] Ausência de cobertura não é invalidade do mutante."""
    v = classify(_mut("CA-009"), {"t1": P}, CRIT, _report({"t1": P}), None)
    assert v["status"] is MutationStatus.NOT_MEASURED
    assert "invalid_reason" not in v


def test_tempo_esgotado_fica_sem_classificacao() -> None:
    err = StepError(step="execucao", code="tempo_esgotado", message="x")
    v = classify(_mut(), {"t1": P}, CRIT, _report({"t1": F}, [err]), None)
    assert v["status"] is None


def test_equivalent_so_com_justificativa_registrada_e_testes_passando() -> None:
    eq = Equivalence(mutation_id="SM-CA-001-x", justification="x" * 25, evidence="prova")
    assert classify(_mut(), {"t1": P}, CRIT, _report({"t1": P}), None)["status"] is (
        MutationStatus.SURVIVED
    )
    assert classify(_mut(), {"t1": P}, CRIT, _report({"t1": P}), eq)["status"] is (
        MutationStatus.EQUIVALENT
    )
    killed = classify(_mut(), {"t1": P}, CRIT, _report({"t1": F}), eq)
    assert killed["status"] is MutationStatus.KILLED
    assert "contradita" in str(killed["evidence"])


def test_obrigacao_e_invertida_e_nao_so_afrouxada() -> None:
    out = [m for m, _ in ops.condition_removal("Must: Return an empty array")]
    assert "Must not: Return an empty array" in out
    assert not any(m.startswith("May") for m in out)
    # [04/12, GD-015] Proibição também é invertida, sem dupla negação.
    assert [m for m, _ in ops.condition_removal("Must not: Import code")] == ["Must: Import code"]
    assert [m for m, _ in ops.condition_removal("O app não deve salvar.")] == ["O app deve salvar."]


def test_diff_da_revisao_marca_todas_as_linhas() -> None:
    from sdqe.contracts.spec_mutation import CodeEdit
    from sdqe.mutation.spec_engine import render_diff

    diff = render_diff([CodeEdit(file="a.py", old="x = 1\ny = 2", new="x = 2\ny = 2")])
    assert diff.splitlines() == ["--- a.py", "- x = 1", "- y = 2", "+ x = 2", "+ y = 2"]


def test_criterio_sem_teste_utilizavel_nao_gasta_o_limite() -> None:
    from sdqe.contracts.spec import SpecDocument
    from sdqe.contracts.spec_mutation import SpecMutationConfig
    from sdqe.mutation.spec_engine import select_mutants

    req = Requirement(
        id="RF-001",
        kind="funcional",
        title="t",
        description="d",
        line=1,
        criteria=(
            AcceptanceCriterion(id="CA-001", text="Dado X, a reserva deve ser recusada", line=2),
            AcceptanceCriterion(id="CA-002", text="Dado Y, a reserva deve ser aceita", line=3),
        ),
    )
    doc = SpecDocument(path="s", sha256="0" * 64, requirements=(req,))
    chosen, _ = select_mutants(doc, SpecMutationConfig(max_per_requirement=2), None, {"CA-002"})
    assert [m.criterion_id for m in chosen].count("CA-002") == 2
    assert [m.criterion_id for m in chosen].count("CA-001") == 1


def test_remocao_do_dado_com_virgulas_vai_ate_o_quando() -> None:
    text = "Given an invoice is Draft, Sent, or Overdue, When the user cancels it, Then it is Cancelled."
    assert (
        next(m for m, _ in ops.condition_removal(text))
        == "When the user cancels it, Then it is Cancelled."
    )


def test_ligacao_sem_cobertura_nao_conta_e_cobertura_por_criterio() -> None:
    """[04/12, política de cobertura] Cobertura vem das asserções; 'sem_cobertura' (roda mas
    não verifica) não liga o teste ao critério; sem declaração = indeterminada."""
    from sdqe.contracts.spec_mutation import TraceabilityFile
    from sdqe.mutation.spec_engine import _criterion_map, criterion_coverage

    links = TraceabilityFile.model_validate(
        {
            "links": [
                {
                    "test": "round-trip",
                    "criteria": ["CA-013", "CA-021"],
                    "origin": "pessoa",
                    "author": "p",
                    "coverage": {"CA-013": "sem_cobertura", "CA-021": "parcial"},
                    "gaps": {"CA-021": "retorno do save não verificado"},
                },
                {
                    "test": "plain objects",
                    "criteria": ["CA-014"],
                    "origin": "pessoa",
                    "author": "p",
                },
            ]
        }
    )
    m = _criterion_map(_report({"x round-trip": P, "x plain objects": P}), links)
    assert m["x round-trip"] == ["CA-021"]
    assert criterion_coverage(links) == {
        "CA-013": "sem_cobertura",
        "CA-014": "indeterminada",
        "CA-021": "parcial",
    }
