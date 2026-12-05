"""Rodada 3 (autorizada pelo Tony em 05/12/2026 03:01 UTC): DEF-RUN-003 e D-19.

DEF-RUN-003: a conferência de trechos é só das obrigações ativas; o critério excluído é
conferido à parte (reconhecido, ID, texto original, motivo, origem, aplicabilidade e fora do
denominador), sem exceção que o deixe passar sem rastreabilidade.
"""

from __future__ import annotations

import copy
from typing import Any

from sdqe import golden_mutacao as gm
from sdqe import golden_v2
from sdqe.contracts import AnalysisReport


def _case(**changes: Any) -> golden_v2.Case:
    data = copy.deepcopy(gm.BASE_CASE)
    for path, value in changes.items():
        node = data
        *head, last = path.split(".")
        for k in head:
            node = node[k]
        node[last] = value
    return golden_v2.Case.model_validate(data)


def _bad(rep: AnalysisReport, case: golden_v2.Case | None = None) -> set[str]:
    checks = golden_v2.compare(case or _case(), rep)
    return {c.field for c in checks if c.status == "divergente"}


def _na_obs(rep: AnalysisReport, **update: Any) -> AnalysisReport:
    obs = [
        o.model_copy(update=update) if o.criterion_id == "CA-003" else o for o in rep.obligations
    ]
    return rep.model_copy(update={"obligations": obs})


def test_base_tem_a_obrigacao_nao_aplicavel_como_o_motor_produz() -> None:
    rep = gm.base_report()
    (na,) = [o for o in rep.obligations if o.criterion_id == "CA-003"]
    assert na.decision == "nao_aplicavel"
    assert na.excerpt.startswith("[não aplicável:")  # o parser mantém o marcador no texto


def test_trechos_conferidos_ignoram_obrigacao_nao_aplicavel_def_run_003() -> None:
    assert golden_v2.outcome_of(golden_v2.compare(_case(), gm.base_report())) == "passou"


def test_texto_original_do_excluido_continua_conferido() -> None:
    rep = _na_obs(gm.base_report(), excerpt="[não aplicável: x] O comprovante vai por fax.")
    assert "excluido_texto_original:CA-003" in _bad(rep)


def test_excluido_sem_obrigacao_rastreavel_reprova() -> None:
    rep = gm.base_report()
    rep = rep.model_copy(
        update={"obligations": [o for o in rep.obligations if o.criterion_id != "CA-003"]}
    )
    assert "excluido_texto_original:CA-003" in _bad(rep)


def test_exclusao_inferida_pela_ia_reprova_origem() -> None:
    crits = [
        c.model_copy(update={"reasons": ["inferido_pela_ia"]}) if c.criterion_id == "CA-003" else c
        for c in gm.base_report().criterion_decisions
    ]
    rep = gm.base_report().model_copy(update={"criterion_decisions": crits})
    assert "excluido_origem:CA-003" in _bad(rep)


def test_excluido_com_obrigacao_ativa_entra_no_denominador_e_reprova() -> None:
    rep = _na_obs(gm.base_report(), decision="liberado", testability="total")
    bad = _bad(rep)
    assert "excluido_fora_do_denominador:CA-003" in bad


def test_trecho_inventado_em_obrigacao_ativa_continua_reprovando() -> None:
    obs = [
        o.model_copy(update={"excerpt": "A transferência deve ser registrada em EUR"})
        if o.criterion_id == "CA-004"
        else o
        for o in gm.base_report().obligations
    ]
    rep = gm.base_report().model_copy(update={"obligations": obs})
    assert "trechos_conferidos" in _bad(rep)
