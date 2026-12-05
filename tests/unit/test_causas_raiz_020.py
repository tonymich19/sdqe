"""Correções gerais das causas raiz RC-01..RC-05 e RC-07 (REQ-22, AC-205..AC-212).

Dados fictícios. Nenhum teste depende de identificador do Golden: cada um fixa uma regra.
"""

from __future__ import annotations

from semantica_helpers import critical, spec, warning

from sdqe.semantica import AsyncProposal, Decomposition, ObligationProposal, decide


def _one(excerpt: str, testability: str = "total", **kw: object) -> Decomposition:
    return Decomposition(
        obligations=(ObligationProposal(excerpt=excerpt, testability=testability, **kw),)  # type: ignore[arg-type]
    )


# ---------------------------------------------------------------- RC-03 taxonomia


def test_juizo_de_valor_sem_criterio_e_impossivel() -> None:
    doc = spec("O recibo deve ser agradável.")
    d = decide(doc, {}, [critical("CA-001", term="agradável")])
    (ob,) = d.obligations_of("CA-001")
    assert ob.decision == "bloqueado"
    assert ob.testability == "impossivel"


def test_medida_ausente_e_indeterminada() -> None:
    doc = spec("O sistema deve ser rápido.")
    d = decide(doc, {}, [critical("CA-001", term="rápido")])
    (ob,) = d.obligations_of("CA-001")
    assert ob.decision == "bloqueado"
    assert ob.testability == "indeterminada"


def test_resultado_ausente_e_impossivel() -> None:
    doc = spec("O sistema deve tratar o pedido.")
    d = decide(doc, {}, [critical("CA-001", code="RESULTADO_AUSENTE")])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "impossivel"


def test_valor_de_negocio_ausente_fica_indeterminada_mesmo_se_a_ia_disser_total() -> None:
    doc = spec("A idade mínima para cadastro deve ser respeitada.")
    decomp = {"CA-001": _one("A idade mínima para cadastro deve ser respeitada")}
    d = decide(doc, decomp, [critical("CA-001", term="idade mínima")])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "indeterminada"


def test_impossivel_prevalece_sobre_indeterminada() -> None:
    doc = spec("A tela deve ser rápida e agradável.")
    d = decide(doc, {}, [critical("CA-001", term="rápida"), critical("CA-001", term="agradável")])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "impossivel"


# ---------------------------------------------------------------- RC-02 decomposição


def test_qualificador_vago_fora_do_trecho_fica_retido_e_o_resultado_segue() -> None:
    doc = spec("O relatório deve ser gerado em tempo hábil.")
    decomp = {"CA-001": _one("O relatório deve ser gerado")}
    d = decide(doc, decomp, [critical("CA-001", term="em tempo hábil")])
    gerado, prazo = d.obligations_of("CA-001")
    assert gerado.decision == "liberado"
    # MUD-04 (HUM-016): o qualificador retido não rebaixa a obrigação independente
    assert gerado.testability == "total"
    assert "qualificador_retido" in gerado.reasons
    assert prazo.excerpt == "em tempo hábil"
    assert prazo.decision == "bloqueado"
    assert prazo.testability == "indeterminada"
    c = d.criterion("CA-001")
    assert c.decision == "liberado_parcialmente"
    assert c.testability == "parcial"


def test_termo_que_nao_e_qualificador_vago_continua_atingindo_tudo() -> None:
    doc = spec("O cupom deve aplicar o desconto previsto na tabela de campanhas.")
    decomp = {"CA-001": _one("O cupom deve aplicar o desconto")}
    d = decide(doc, decomp, [critical("CA-001", term="tabela de campanhas")])
    assert {o.decision for o in d.obligations_of("CA-001")} == {"bloqueado"}
    assert d.criterion("CA-001").decision == "bloqueado"


def test_qualificador_dentro_do_trecho_bloqueia_so_essa_obrigacao() -> None:
    doc = spec(
        'Ao salvar, o sistema deve exibir rapidamente a mensagem "Salvo" e gravar o registro.'
    )
    decomp = {
        "CA-001": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt='o sistema deve exibir rapidamente a mensagem "Salvo"',
                    testability="total",
                ),
                ObligationProposal(excerpt="gravar o registro", testability="total"),
            )
        )
    }
    d = decide(doc, decomp, [critical("CA-001", term="rapidamente")])
    msg, gravar = d.obligations_of("CA-001")
    assert msg.decision == "bloqueado"
    assert gravar.decision == "liberado"
    assert d.criterion("CA-001").decision == "liberado_parcialmente"


def test_qualificador_retido_nao_conta_para_quem_depende_do_criterio() -> None:
    doc = spec(
        "O painel deve mostrar o nome do usuário de forma conveniente.",
        "Depois do painel exibido (CA-001), o botão Sair deve encerrar a sessão.",
    )
    decomp = {"CA-001": _one("O painel deve mostrar o nome do usuário")}
    d = decide(doc, decomp, [critical("CA-001", term="de forma conveniente")])
    assert d.criterion("CA-001").decision == "liberado_parcialmente"
    assert d.criterion("CA-002").decision == "liberado"


# ---------------------------------------------------------------- RC-04 contradição


def test_contradicao_bloqueia_sem_rebaixar_testabilidade() -> None:
    doc = spec(
        "Pedidos acima de R$ 100,00 devem ter frete grátis.",
        "Todo pedido deve pagar frete de R$ 10,00.",
    )
    decomp = {
        "CA-001": _one("Pedidos acima de R$ 100,00 devem ter frete grátis"),
        "CA-002": _one("Todo pedido deve pagar frete de R$ 10,00"),
    }
    alerts = [
        critical("CA-001", code="CONTRADICAO"),
        critical("CA-002", code="CONTRADICAO"),
    ]
    d = decide(doc, decomp, alerts)
    for cid in ("CA-001", "CA-002"):
        (ob,) = d.obligations_of(cid)
        assert ob.decision == "bloqueado"
        assert ob.testability == "total"


# ---------------------------------------------------------------- RC-05 viabilidade operacional


def test_assincrono_sem_janela_libera_cenario_logico_com_viabilidade_nao_determinada() -> None:
    doc = spec(
        'Após o pagamento, o pedido deve passar a "Faturado" quando o processamento noturno rodar.'
    )
    decomp = {
        "CA-001": _one(
            'o pedido deve passar a "Faturado" quando o processamento noturno rodar',
            feasibility="automatizavel",
            asynchronous=AsyncProposal(
                trigger="quando o processamento noturno rodar", completion=None, window=None
            ),
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.decision == "liberado"
    assert ob.testability == "total"
    assert ob.feasibility == "nao_determinada"
    assert "assincrono_incompleto" in ob.reasons
    assert "assincrono_incompleto" in [p.code for p in d.problems]


# ---------------------------------------------------------------- RC-01 observabilidade


def test_detalhe_de_implementacao_nao_reduz_testabilidade() -> None:
    doc = spec("Com o e-mail vazio, a API deve responder 422 e não criar o cliente.")
    decomp = {
        "CA-001": _one(
            "a API deve responder 422 e não criar o cliente",
            testability="parcial",
            missing_info=["endpoint exato", "nome da tabela do banco", "texto da mensagem de erro"],
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "total"
    assert ob.missing_info == []
    assert "detalhe_de_implementacao_nao_reduz" in ob.reasons


def test_informacao_de_negocio_ausente_continua_parcial() -> None:
    doc = spec("Com o e-mail vazio, a API deve responder 422 e não criar o cliente.")
    decomp = {
        "CA-001": _one(
            "a API deve responder 422 e não criar o cliente",
            testability="parcial",
            missing_info=["endpoint exato", "quais domínios de e-mail são aceitos"],
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "parcial"


# ---------------------------------------------------------------- RC-07 integridade das fontes


def test_referencia_interna_perdida_vira_pendencia_e_nao_defeito_da_spec() -> None:
    from sdqe.semantica import conversion_losses

    doc = spec("Conforme a tabela acima, o desconto deve ser aplicado por faixa.")
    text = "## RF-001\n- CA-001: Conforme a tabela acima, o desconto deve ser aplicado por faixa.\n"
    alerts, lost = conversion_losses(doc, text, [critical("CA-001", term="faixa")])
    assert [a.severity.value for a in alerts] == ["Warning"]
    assert alerts[0].code == "CONVERSAO_SUSPEITA"
    assert "recuperar" in alerts[0].message
    d = decide(doc, {}, alerts, lost_references=lost)
    (ob,) = d.obligations_of("CA-001")
    assert ob.decision == "pendente_revisao"
    assert ob.testability == "indeterminada"
    assert "perda_de_conversao" in ob.reasons


def test_tabela_presente_no_documento_nao_e_perda() -> None:
    from sdqe.semantica import conversion_losses

    doc = spec("Conforme a tabela acima, o desconto deve ser aplicado por faixa.")
    text = "| faixa | desconto |\n|---|---|\n| 1 | 5% |\n- CA-001: Conforme a tabela acima...\n"
    alerts, lost = conversion_losses(doc, text, [critical("CA-001", term="faixa")])
    assert lost == {}
    assert alerts[0].severity.value == "Critical"


def test_warning_de_fronteira_continua_parcial() -> None:
    doc = spec("O painel deve mostrar o nome.")
    d = decide(doc, {}, [warning("CA-001", term="nome")])
    assert d.criterion("CA-001").testability == "parcial"


def test_geracao_recebe_execucao_condicionada_sem_prazo() -> None:
    from sdqe.agents.test_generator import PROMPT, generation_restrictions
    from sdqe.contracts import AnalysisReport

    doc = spec("Após o pagamento, o comprovante deve ser enviado por um processo agendado.")
    d = decide(doc, {}, [])
    report = AnalysisReport.model_construct(
        obligations=d.obligations, partially_released_criteria=d.partially_released
    )
    out = generation_restrictions(report)
    assert out["CA-001"]["execucao_condicionada"] == [d.obligations[0].excerpt]
    assert "nunca invente prazo" in PROMPT


def test_prompt_da_analise_traz_a_taxonomia() -> None:
    from sdqe.agents.spec_analyzer import PROMPT

    for trecho in (
        '"impossivel": não existe resultado esperado definido',
        '"indeterminada": a decisão depende de informação',
        "NÃO reduz",
        "deixe o qualificador FORA do excerpt",
    ):
        assert trecho in PROMPT


# ---------------------------------------------------------------- rodada real de 05/12 (gerais)


def test_sinal_da_recusa_e_meio_de_consulta_nao_reduzem_testabilidade() -> None:
    doc = spec("Com a data passada, a confirmação deve ser recusada.")
    decomp = {
        "CA-001": _one(
            "a confirmação deve ser recusada",
            missing_info=[
                "Como a recusa é sinalizada (código, mensagem)",
                "Forma de consultar os clientes existentes não informada",
            ],
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "total"
    assert "detalhe_de_implementacao_nao_reduz" in ob.reasons


def test_participio_coordenado_e_aceito_como_obrigacao() -> None:
    doc = spec("A segunda reserva deve ser recusada e não gravada.")
    decomp = {
        "CA-001": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="A segunda reserva deve ser recusada", testability="total"
                ),
                ObligationProposal(excerpt="não gravada", testability="total"),
            )
        )
    }
    d = decide(doc, decomp, [])
    assert [o.excerpt for o in d.obligations_of("CA-001")] == [
        "A segunda reserva deve ser recusada",
        "não gravada",
    ]
    assert d.criterion("CA-001").decision == "liberado"


def test_parte_nao_resolvida_igual_a_obrigacao_bloqueada_nao_vira_pendencia() -> None:
    doc = spec("O sistema deve tratar reservas de forma adequada.")
    decomp = {
        "CA-001": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="O sistema deve tratar reservas de forma adequada",
                    testability="impossivel",
                ),
            ),
            unresolved=("O sistema deve tratar reservas de forma adequada",),
        )
    }
    d = decide(doc, decomp, [critical("CA-001", term="de forma adequada")])
    assert d.criterion("CA-001").decision == "bloqueado"
    # parte não resolvida que não está em obrigação nenhuma continua pendente
    solto = {
        "CA-001": Decomposition(
            obligations=(
                ObligationProposal(excerpt="O sistema deve tratar reservas", testability="total"),
            ),
            unresolved=("de forma adequada",),
        )
    }
    assert decide(doc, solto, []).criterion("CA-001").decision == "pendente_revisao"


def test_processamento_em_lote_sem_janela_e_assincrono_incompleto() -> None:
    doc = spec('O pedido deve passar a "Faturado" quando o processamento noturno rodar.')
    d = decide(doc, {}, [])
    (ob,) = d.obligations_of("CA-001")
    assert "assincrono_incompleto" in ob.reasons
    assert ob.decision == "liberado"
