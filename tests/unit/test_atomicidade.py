"""G2-039: propriedade atômica não se divide (AC-248..250). Dados fictícios.

Dividir "debitar e creditar na mesma operação, ou nenhum dos dois" em obrigações independentes
permitiria aprovar efeitos isolados incompatíveis com a regra conjunta. O SDQE junta a
divisão numa obrigação só e pede na geração os cenários da propriedade.
"""

from __future__ import annotations

from semantica_helpers import spec

from sdqe.contracts import AnalysisReport
from sdqe.semantica import Decomposition, ObligationProposal, decide

TEXT = (
    "A transferência deve debitar a conta de origem e creditar a de destino na mesma "
    "operação, ou não fazer nenhum dos dois."
)


def _decomp(*parts: tuple[str, str]) -> Decomposition:
    return Decomposition(
        obligations=tuple(ObligationProposal(excerpt=e, testability=t) for e, t in parts)  # type: ignore[arg-type]
    )


def test_divisao_de_propriedade_atomica_vira_uma_obrigacao() -> None:
    d = decide(
        spec(TEXT),
        {
            "CA-001": _decomp(
                ("debitar a conta de origem", "total"),
                ("creditar a de destino na mesma operação", "total"),
            )
        },
        [],
    )
    (ob,) = d.obligations_of("CA-001")
    assert "debitar a conta de origem" in ob.excerpt
    assert ob.excerpt.endswith("ou não fazer nenhum dos dois")
    assert ob.testability == "total"
    assert ob.decision == "liberado"
    assert "propriedade_atomica" in ob.reasons
    assert any(p.code == "atomicidade_partida" for p in d.problems)


def test_juncao_herda_a_pior_testabilidade() -> None:
    d = decide(
        spec(TEXT),
        {
            "CA-001": _decomp(
                ("debitar a conta de origem", "total"),
                ("creditar a de destino na mesma operação", "parcial"),
            )
        },
        [],
    )
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "parcial"


def test_obrigacao_unica_que_esquece_o_nenhum_dos_dois_e_estendida() -> None:
    d = decide(
        spec(TEXT),
        {
            "CA-001": _decomp(
                ("debitar a conta de origem e creditar a de destino na mesma operação", "total")
            )
        },
        [],
    )
    (ob,) = d.obligations_of("CA-001")
    assert ob.excerpt.endswith("ou não fazer nenhum dos dois")
    assert "propriedade_atomica" in ob.reasons


def test_sem_marcador_atomico_a_divisao_continua_valendo() -> None:
    text = "Ao cancelar, o status deve mudar para Cancelada e o recibo deve ser atualizado."
    d = decide(
        spec(text),
        {
            "CA-001": _decomp(
                ("o status deve mudar para Cancelada", "total"),
                ("o recibo deve ser atualizado", "total"),
            )
        },
        [],
    )
    assert len(d.obligations_of("CA-001")) == 2


def test_geracao_pede_os_cenarios_da_propriedade_atomica() -> None:
    from sdqe.agents.test_generator import PROMPT, generation_restrictions

    d = decide(spec(TEXT), {"CA-001": _decomp((TEXT.rstrip("."), "total"))}, [])
    rep = AnalysisReport(
        spec_path="spec.md",
        spec_sha256="0" * 64,
        requirements_found=["RF-001"],
        criteria_found=["CA-001"],
        alerts=[],
        blocked_requirements=[],
        semantic_review="executada",
        obligations=d.obligations,
        criterion_decisions=d.criteria,
    )
    r = generation_restrictions(rep)
    assert r["CA-001"]["propriedade_atomica"] == [d.obligations[0].excerpt]
    for cenario in (
        "os dois efeitos",
        "falha do segundo efeito",
        "falha do primeiro efeito",
        "falha parcial",
        "desfazimento",
        "nenhuma alteração",
    ):
        assert cenario in PROMPT, cenario
