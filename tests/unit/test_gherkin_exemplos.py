"""DEF-GHK-001 (rodada 3): identidade das obrigações em cenários com Examples.

Na rodada real de 05/12 a IA propôs duas obrigações com o mesmo trecho literal
("Then a reserva deve ser <resultado>"), uma por linha de Examples; o ID era só o hash do
trecho e as duas saíram com o mesmo ID. Regras: instâncias diferentes têm identidade
distinta e apontam a linha de Examples e os parâmetros; só obrigações comprovadamente
equivalentes são juntadas, com registro. Dados fictícios.
"""

from __future__ import annotations

from sdqe.intake.normalizacao import parse_by_type
from sdqe.semantica import Decomposition, ObligationProposal, decide
from sdqe.semantica.proposta import OperationalNeedProposal

OUTLINE = (
    "Feature: Reservas\n\n"
    "  Background:\n    Given um usuário autenticado\n\n"
    "  Scenario Outline: limite de hóspedes\n"
    "    When ele reserva para <n> hóspedes\n"
    "    Then a reserva deve ser <resultado>\n\n"
    "    Examples:\n"
    "      | n | resultado |\n"
    "      | 4 | aceita    |\n"
    "      | 5 | recusada  |\n"
)
THEN = "Then a reserva deve ser <resultado>"


def _doc(text: str = OUTLINE):  # type: ignore[no-untyped-def]
    return parse_by_type(text, "gherkin", "spec.feature").document


def _p(**kw: object) -> ObligationProposal:
    base: dict[str, object] = {"excerpt": THEN, "testability": "total"}
    base.update(kw)
    return ObligationProposal.model_validate(base)


def test_criterio_do_outline_guarda_as_linhas_de_examples() -> None:
    (req,) = _doc().requirements
    (crit,) = req.criteria
    assert [(r.line, dict(r.values)) for r in crit.examples] == [
        (12, {"n": "4", "resultado": "aceita"}),
        (13, {"n": "5", "resultado": "recusada"}),
    ]


def test_uma_obrigacao_por_linha_tem_ids_distintos_e_rastreia_a_linha() -> None:
    dec = Decomposition(
        obligations=(
            _p(action="reservar para 4 hóspedes", expected_result="a reserva é aceita"),
            _p(action="reservar para 5 hóspedes", expected_result="a reserva é recusada"),
        )
    )
    d = decide(_doc(), {"CA-001": dec}, [])
    obs = d.obligations_of("CA-001")
    assert len(obs) == 2
    assert len({o.id for o in obs}) == 2
    assert sorted((o.example.line, o.example.values["resultado"]) for o in obs if o.example) == [
        (12, "aceita"),
        (13, "recusada"),
    ]
    assert all(o.excerpt == THEN for o in obs)  # o trecho continua literal
    assert d.criterion("CA-001").decision == "liberado"


def test_obrigacoes_equivalentes_sao_juntadas_com_registro() -> None:
    same = _p(action="reservar", expected_result="a reserva tem o resultado da tabela")
    d = decide(_doc(), {"CA-001": Decomposition(obligations=(same, same))}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.example is None  # modelo do cenário: vale para todas as linhas
    assert any(p.code == "obrigacao_duplicada" for p in d.problems)


def test_mesmo_trecho_com_conteudo_diferente_sem_linha_fica_pendente() -> None:
    dec = Decomposition(
        obligations=(
            _p(expected_result="a reserva é registrada"),
            _p(expected_result="o hóspede recebe um e-mail"),
        )
    )
    d = decide(_doc(), {"CA-001": dec}, [])
    obs = d.obligations_of("CA-001")
    assert len({o.id for o in obs}) == 2
    assert d.criterion("CA-001").decision == "pendente_revisao"
    assert any(p.code == "instancia_sem_distincao" for p in d.problems)


def test_linha_de_examples_sem_obrigacao_deixa_pendente() -> None:
    dec = Decomposition(
        obligations=(
            _p(action="reservar para 4 hóspedes", expected_result="a reserva é aceita"),
            _p(action="reservar para 4 hóspedes", expected_result="a reserva é aceita."),
        )
    )
    d = decide(_doc(), {"CA-001": dec}, [])
    assert d.criterion("CA-001").decision == "pendente_revisao"
    assert any(p.code == "exemplo_sem_obrigacao" for p in d.problems)


def test_linhas_repetidas_de_examples_viram_uma_instancia_registrada() -> None:
    text = OUTLINE.replace(
        "      | 5 | recusada  |\n", "      | 5 | recusada  |\n      | 5 | recusada  |\n"
    )
    (crit,) = _doc(text).requirements[0].criteria
    assert len(crit.examples) == 3
    dec = Decomposition(
        obligations=(
            _p(action="reservar para 4 hóspedes", expected_result="aceita"),
            _p(action="reservar para 5 hóspedes", expected_result="recusada"),
        )
    )
    d = decide(_doc(text), {"CA-001": dec}, [])
    assert len(d.obligations_of("CA-001")) == 2
    assert any(p.code == "exemplo_repetido" for p in d.problems)
    assert d.criterion("CA-001").decision == "liberado"


def test_varios_cenarios_mantem_identidades_separadas() -> None:
    text = OUTLINE + (
        "\n  Scenario Outline: cancelamento\n"
        "    When ele cancela com <h> horas de antecedência\n"
        "    Then a reserva deve ser <resultado>\n\n"
        "    Examples:\n"
        "      | h  | resultado  |\n"
        "      | 48 | cancelada  |\n"
        "      | 2  | mantida    |\n"
    )
    doc = _doc(text)
    assert [c.id for _, c in doc.all_criteria()] == ["CA-001", "CA-002"]
    decs = {
        "CA-001": Decomposition(
            obligations=(_p(expected_result="aceita"), _p(expected_result="recusada"))
        ),
        "CA-002": Decomposition(
            obligations=(_p(expected_result="cancelada"), _p(expected_result="mantida"))
        ),
    }
    d = decide(doc, decs, [])
    ids = [o.id for o in d.obligations]
    assert len(ids) == 4 == len(set(ids))


def test_ids_de_obrigacao_sao_unicos_em_qualquer_decisao() -> None:
    same = _p()
    d = decide(_doc(), {"CA-001": Decomposition(obligations=(same, same, same))}, [])
    ids = [o.id for o in d.obligations]
    assert len(ids) == len(set(ids))


def test_necessidade_citando_o_background_e_conferida_na_descricao() -> None:
    dec = Decomposition(
        obligations=(
            _p(
                operational_needs=[
                    OperationalNeedProposal(kind="dados", excerpt="Given um usuário autenticado")
                ]
            ),
        )
    )
    d = decide(_doc(), {"CA-001": dec}, [])
    assert not [p for p in d.problems if p.code == "trecho_nao_conferido"]
    (ob,) = d.obligations_of("CA-001")
    assert [n.kind for n in ob.operational.needs] == ["dados"]
