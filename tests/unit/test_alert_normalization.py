"""Normalização de alertas: agrupa só com regra justificada e guarda os originais."""

from __future__ import annotations

from sdqe.alert_normalization import AlertKey, normalize_runs, summarize, tokens


def _k(cid: str, term: str | None, code: str = "FRONTEIRA_ABERTA") -> AlertKey:
    return AlertKey(criterion_id=cid, source="semantica", code=code, term=term)


def test_tokens_ignoram_artigo_caixa_acento_e_pontuacao() -> None:
    assert tokens("An empty-state message") == tokens("empty-state message")
    assert tokens("Não é válido") == tokens("valido")


def test_redacao_e_duplicata_agrupam_e_medem_antes_e_depois() -> None:
    runs = [
        [_k("CA-1", "an empty-state message"), _k("CA-2", "at least one valid line item")],
        [_k("CA-1", "empty-state message"), _k("CA-2", "valid line item")],
        [_k("CA-1", "empty-state message"), _k("CA-2", "at least one valid line item")],
    ]
    rep = normalize_runs(runs)
    assert rep.before == {"distintas": 4, "estaveis": 0, "intermitentes": 4}
    assert rep.after == {"distintas": 2, "estaveis": 2, "intermitentes": 0}
    kinds = {m.term: m.kind for m in rep.merges}
    assert kinds == {
        "an empty-state message": "redacao",
        "valid line item": "duplicata_semantica",
    }
    g = {x.criterion_id: x for x in rep.groups}
    assert g["CA-1"].members == ["an empty-state message", "empty-state message"]
    assert "redação" in summarize(rep)


def test_termos_diferentes_nao_sao_agrupados() -> None:
    runs = [
        [_k("CA-7", "rounded consistently")],
        [_k("CA-7", "before display rounding")],
    ]
    rep = normalize_runs(runs)
    assert rep.merges == []
    assert rep.after == rep.before


def test_criterios_ou_codigos_diferentes_nao_se_misturam() -> None:
    runs = [[_k("CA-1", "blank"), _k("CA-2", "blank"), _k("CA-1", "blank", "TERMO_SEM_DEFINICAO")]]
    rep = normalize_runs(runs)
    assert rep.merges == []
    assert len(rep.groups) == 3


def test_leitura_deteccao_perdida_variacao_e_duplicata_na_mesma_execucao() -> None:
    runs = [
        [_k("CA-1", None, "CASO_NAO_COBERTO"), _k("CA-4", "blank")],
        [_k("CA-1", None, "CASO_NAO_COBERTO"), _k("CA-4", "required field is blank")],
        [_k("CA-4", "blank"), _k("CA-4", "a blank"), _k("CA-9", "dates")],
    ]
    rep = normalize_runs(runs)
    g = {(x.criterion_id, x.code): x for x in rep.groups}
    assert g[("CA-1", "CASO_NAO_COBERTO")].reading == "deteccao_perdida"
    assert g[("CA-1", "CASO_NAO_COBERTO")].group == "(sem termo)"
    assert g[("CA-9", "FRONTEIRA_ABERTA")].reading == "variacao_de_interpretacao"
    ca4 = g[("CA-4", "FRONTEIRA_ABERTA")]
    assert ca4.reading == "estavel"
    assert ca4.duplicates_in_same_run == 1
    assert ca4.group == "blank"


def test_termos_disjuntos_nao_se_juntam_por_um_termo_maior() -> None:
    runs = [
        [_k("CA-4", "any required contact field is blank")],
        [_k("CA-4", "required contact field")],
        [_k("CA-4", "blank")],
    ]
    rep = normalize_runs(runs)
    groups = [sorted(g.members) for g in rep.groups]
    assert ["blank"] in groups
    assert ["any required contact field is blank", "required contact field"] in groups


def test_mesmo_termo_em_codigos_diferentes_e_registrado_sem_agrupar() -> None:
    runs = [[_k("CA-11", "empty-state message")], [_k("CA-11", "empty-state message", "TERMO")]]
    rep = normalize_runs(runs)
    assert rep.merges == []
    assert rep.same_term_other_code == ["CA-11 [empty message state]: FRONTEIRA_ABERTA, TERMO"]
