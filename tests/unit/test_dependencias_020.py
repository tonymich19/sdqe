"""RC-06: dependências obrigatórias escritas no texto do critério (REQ-22, AC-200..AC-204).

Regras gerais (nenhuma depende de caso do Golden): a referência ``CA-nnn`` escrita no critério
vira dependência sem IA; a IA não rebaixa uma referência escrita. Rodada 3 (DV-13, 05/12): o
tipo sai da posição: no resultado, ``resultado_esperado`` (bloqueia como a antiga
"obrigatória"); remissão ("ver", "veja", "vide", "cf.", "consulte", "see") é ``documental``
(antes "informativa"; continua sem bloquear). Mudança de regra registrada, não de expectativa.
"""

from __future__ import annotations

from semantica_helpers import critical, spec

from sdqe.semantica import Decomposition, DependencyProposal, ObligationProposal, decide


def _codes(d: object) -> list[str]:
    return [p.code for p in d.problems]  # type: ignore[attr-defined]


def test_referencia_escrita_vira_dependencia_obrigatoria_direta() -> None:
    doc = spec(
        "O cupom deve aplicar o desconto previsto na tabela fictícia.",
        "O total com cupom (CA-001) deve ser exibido no resumo.",
        "O resumo deve mostrar a data do pedido.",
    )
    d = decide(doc, {}, [critical("CA-001", term="tabela fictícia")])
    (total,) = d.obligations_of("CA-002")
    assert [(x.criterion_id, x.kind) for x in total.depends_on] == [
        ("CA-001", "resultado_esperado")
    ]
    assert total.decision == "bloqueado"
    assert "bloqueado_por_dependencia:CA-001" in total.reasons
    # critério independente não é bloqueado
    assert d.criterion("CA-003").decision == "liberado"
    # sem o bloqueio do alvo, a dependência não muda nada
    livre = decide(doc, {}, [])
    assert livre.criterion("CA-002").decision == "liberado"


def test_dependencia_transitiva() -> None:
    doc = spec(
        "O cupom deve aplicar o desconto da tabela fictícia.",
        "O total com cupom (CA-001) deve ser calculado.",
        "O total calculado (CA-002) deve ser exibido no resumo.",
    )
    d = decide(doc, {}, [critical("CA-001", term="tabela fictícia")])
    assert d.criterion("CA-002").decision == "bloqueado"
    assert d.criterion("CA-003").decision == "bloqueado"
    (resumo,) = d.obligations_of("CA-003")
    assert "bloqueado_por_dependencia:CA-002" in resumo.reasons


def test_dependencia_circular_escrita_fica_pendente() -> None:
    doc = spec(
        "O saldo (CA-002) deve ser gravado.",
        "O extrato (CA-001) deve ser exibido.",
        "O cabeçalho deve mostrar o nome.",
    )
    d = decide(doc, {}, [])
    assert d.criterion("CA-001").decision == "pendente_revisao"
    assert d.criterion("CA-002").decision == "pendente_revisao"
    assert "ciclo_de_dependencias" in _codes(d)
    assert d.criterion("CA-003").decision == "liberado"


def test_remissao_e_informativa_e_nao_propaga() -> None:
    doc = spec(
        "O cupom deve aplicar o desconto da tabela fictícia.",
        "O resumo deve mostrar o número do pedido (ver CA-001).",
    )
    d = decide(doc, {}, [critical("CA-001", term="tabela fictícia")])
    (resumo,) = d.obligations_of("CA-002")
    assert [(x.criterion_id, x.kind) for x in resumo.depends_on] == [("CA-001", "documental")]
    assert d.criterion("CA-002").decision == "liberado"


def test_ia_nao_rebaixa_referencia_escrita() -> None:
    doc = spec(
        "O cupom deve aplicar o desconto da tabela fictícia.",
        "O total com cupom (CA-001) deve ser exibido no resumo.",
    )
    decomp = {
        "CA-002": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="O total com cupom (CA-001) deve ser exibido no resumo",
                    testability="total",
                    depends_on=[DependencyProposal(criterion_id="CA-001", kind="informativa")],
                ),
            )
        )
    }
    d = decide(doc, decomp, [critical("CA-001", term="tabela fictícia")])
    (total,) = d.obligations_of("CA-002")
    assert [(x.criterion_id, x.kind) for x in total.depends_on] == [
        ("CA-001", "resultado_esperado")
    ]
    assert total.decision == "bloqueado"


def test_referencia_na_condicao_atinge_todas_e_no_trecho_so_a_sua() -> None:
    doc = spec(
        "O cupom deve aplicar o desconto da tabela fictícia.",
        "O pedido deve ser gravado.",
        "Após o cupom (CA-001), o resumo deve ser exibido e o e-mail deve ser enviado.",
        "O resumo deve ser exibido e o total (CA-001) deve ser recalculado.",
    )
    decomp = {
        "CA-003": Decomposition(
            obligations=(
                ObligationProposal(excerpt="o resumo deve ser exibido", testability="total"),
                ObligationProposal(excerpt="o e-mail deve ser enviado", testability="total"),
            )
        ),
        "CA-004": Decomposition(
            obligations=(
                ObligationProposal(excerpt="O resumo deve ser exibido", testability="total"),
                ObligationProposal(
                    excerpt="o total (CA-001) deve ser recalculado", testability="total"
                ),
            )
        ),
    }
    d = decide(doc, decomp, [critical("CA-001", term="tabela fictícia")])
    assert {o.decision for o in d.obligations_of("CA-003")} == {"bloqueado"}
    resumo, total = d.obligations_of("CA-004")
    assert resumo.decision == "liberado"
    assert resumo.depends_on == []
    assert total.decision == "bloqueado"
    assert d.criterion("CA-004").decision == "liberado_parcialmente"


def test_alvo_parcialmente_bloqueado_deixa_dependente_pendente() -> None:
    doc = spec(
        "O status deve mudar para Cancelada e o recibo deve refletir o cancelamento.",
        "O e-mail do cancelamento (CA-001) deve ser enviado.",
    )
    decomp = {
        "CA-001": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="O status deve mudar para Cancelada", testability="total"
                ),
                ObligationProposal(
                    excerpt="o recibo deve refletir o cancelamento", testability="total"
                ),
            )
        )
    }
    d = decide(doc, decomp, [critical("CA-001", term="recibo")])
    assert d.criterion("CA-001").decision == "liberado_parcialmente"
    (email,) = d.obligations_of("CA-002")
    assert email.decision == "pendente_revisao"
    assert "dependencia_parcialmente_bloqueada" in email.reasons
    assert "dependencia_parcialmente_bloqueada" in _codes(d)


def test_alvo_liberado_com_testabilidade_parcial_nao_bloqueia() -> None:
    doc = spec(
        "O painel deve mostrar o nome do usuário.",
        "Depois do painel exibido (CA-001), o botão Sair deve encerrar a sessão.",
    )
    decomp = {
        "CA-001": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="O painel deve mostrar o nome do usuário",
                    testability="parcial",
                    missing_info=["formato do nome"],
                ),
            )
        )
    }
    d = decide(doc, decomp, [])
    assert d.criterion("CA-001").decision == "liberado_parcialmente"
    assert d.criterion("CA-002").decision == "liberado"


def test_referencia_inexistente_fica_pendente() -> None:
    doc = spec(
        "O total com cupom (CA-009) deve ser exibido no resumo.",
        "O pedido deve ser gravado.",
    )
    d = decide(doc, {}, [])
    (total,) = d.obligations_of("CA-001")
    assert total.decision == "pendente_revisao"
    assert "dependencia_inexistente" in total.reasons
    assert "dependencia_inexistente" in _codes(d)
    assert d.criterion("CA-002").decision == "liberado"


def test_autorreferencia_ignorada() -> None:
    doc = spec("Este critério (CA-001) exige que o pedido seja gravado e deve ser exibido.")
    d = decide(doc, {}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.depends_on == []
