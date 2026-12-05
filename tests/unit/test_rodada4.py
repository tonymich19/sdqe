"""Rodada 4 (HUM-016): MUD-01..MUD-06, decisões confirmadas da HD-10.

Cada teste fixa uma regra geral com domínios sintéticos; nenhum depende de identificador do
Golden nem de caso reservado.
"""

from __future__ import annotations

import pytest
from semantica_helpers import critical, spec

from sdqe.semantica import Decomposition, ObligationProposal, conversion_losses, decide, texto


def _one(excerpt: str, testability: str = "total", **kw: object) -> Decomposition:
    return Decomposition(
        obligations=(ObligationProposal(excerpt=excerpt, testability=testability, **kw),)  # type: ignore[arg-type]
    )


def _two(a: str, b: str) -> Decomposition:
    return Decomposition(
        obligations=(
            ObligationProposal(excerpt=a, testability="total"),
            ObligationProposal(excerpt=b, testability="total"),
        )
    )


# ---------------------------------------------------------------- MUD-01 (DV-06)


def test_mud01_precondicao_bloqueada_nao_muda_a_testabilidade() -> None:
    doc = spec(
        "O aluno deve conseguir entrar com a senha fictícia.",
        "Depois da entrada (CA-001), o boletim deve listar as notas.",
    )
    d = decide(doc, {}, [critical("CA-001", term="senha fictícia")])
    (ob,) = d.obligations_of("CA-002")
    assert ob.decision == "bloqueado"
    assert "bloqueado_por_dependencia:CA-001" in ob.reasons
    assert ob.testability == "total"


def test_mud01_execucao_bloqueada_nao_muda_a_testabilidade() -> None:
    doc = spec(
        "A rotina de fechamento deve consolidar o caixa pela regra fictícia.",
        "Após a execução do fechamento (CA-001), o relatório deve ser gerado.",
    )
    d = decide(doc, {}, [critical("CA-001", term="regra fictícia")])
    (ob,) = d.obligations_of("CA-002")
    assert ob.decision == "bloqueado"
    assert ob.testability == "total"


def test_mud01_resultado_esperado_bloqueado_fica_indeterminado() -> None:
    doc = spec(
        "O frete deve seguir a tabela fictícia.",
        "O total com frete (CA-001) deve aparecer na nota.",
    )
    d = decide(doc, {}, [critical("CA-001", term="tabela fictícia")])
    (ob,) = d.obligations_of("CA-002")
    assert ob.decision == "bloqueado"
    assert ob.testability == "indeterminada"


# ---------------------------------------------------------------- MUD-02 (DV-07)

_LOST = "Conforme a tabela acima, o reembolso deve ser feito rapidamente por faixa."


def test_mud02_qualificador_vago_independente_da_referencia_continua_critical() -> None:
    doc = spec(_LOST)
    text = f"## RF-001\n- CA-001: {_LOST}\n"
    alerts, lost = conversion_losses(
        doc, text, [critical("CA-001", term="rapidamente"), critical("CA-001", term="faixa")]
    )
    assert "CA-001" in lost
    by_term = {a.term: a for a in alerts}
    assert by_term["rapidamente"].severity.value == "Critical"
    assert by_term["rapidamente"].code == "TERMO_SEM_DEFINICAO"
    assert by_term["faixa"].code == "CONVERSAO_SUSPEITA"


def test_mud02_conversao_suspeita_e_causa_potencial_sem_origem_demonstrada() -> None:
    doc = spec(_LOST)
    text = f"## RF-001\n- CA-001: {_LOST}\n"
    alerts, _ = conversion_losses(doc, text, [critical("CA-001", term="faixa")])
    msg = alerts[0].message
    assert "causa potencial" in msg.casefold()
    assert "não demonstrada" in msg
    assert "Provável perda" not in msg


def test_mud02_critical_preservado_bloqueia_mesmo_com_referencia_perdida() -> None:
    doc = spec(_LOST)
    text = f"## RF-001\n- CA-001: {_LOST}\n"
    alerts, lost = conversion_losses(doc, text, [critical("CA-001", term="rapidamente")])
    d = decide(doc, {}, alerts, lost_references=lost)
    assert d.criterion("CA-001").severity is not None
    assert d.criterion("CA-001").severity.value == "Critical"
    assert d.criterion("CA-001").decision in {"bloqueado", "pendente_revisao"}


# ---------------------------------------------------------------- MUD-03 (DV-08)


def test_mud03_detalhe_exigido_pela_spec_fora_do_resultado_nao_e_dispensavel() -> None:
    doc = spec("Com o e-mail vazio, a API deve responder 422 e não criar o cliente.")
    decomp = {
        "CA-001": _one(
            "a API deve responder 422 e não criar o cliente",
            testability="parcial",
            expected_result="o cliente não é criado",
            missing_info=["código HTTP de retorno"],
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "parcial"
    assert ob.missing_info == ["código HTTP de retorno"]
    assert "detalhe_exigido_pela_spec" in ob.reasons


def test_mud03_detalhe_exigido_pela_spec_no_resultado_esperado_nao_reduz() -> None:
    doc = spec("Com o e-mail vazio, a API deve responder 422 e não criar o cliente.")
    decomp = {
        "CA-001": _one(
            "a API deve responder 422 e não criar o cliente",
            testability="parcial",
            expected_result="resposta 422 e o cliente não é criado",
            missing_info=["código HTTP de retorno"],
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "total"
    assert ob.missing_info == []
    assert "detalhe_exigido_no_resultado" in ob.reasons


def test_mud03_mensagem_com_texto_na_spec_e_resultado_esperado() -> None:
    doc = spec('Ao salvar sem título, o editor deve exibir a mensagem "Título obrigatório".')
    decomp = {
        "CA-001": _one(
            'o editor deve exibir a mensagem "Título obrigatório"',
            testability="parcial",
            expected_result="uma mensagem de erro é exibida",
            missing_info=["texto exato da mensagem de erro"],
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "parcial"
    assert "detalhe_exigido_pela_spec" in ob.reasons


def test_mud03_detalhe_nao_escrito_na_spec_continua_dispensavel() -> None:
    doc = spec("Ao salvar sem título, o editor deve exibir uma mensagem de erro.")
    decomp = {
        "CA-001": _one(
            "o editor deve exibir uma mensagem de erro",
            testability="parcial",
            missing_info=["texto exato da mensagem de erro", "seletor do aviso"],
        )
    }
    d = decide(doc, decomp, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.testability == "total"
    assert "detalhe_de_implementacao_nao_reduz" in ob.reasons


# ---------------------------------------------------------------- MUD-04 (DV-01)


def test_mud04_qualificador_retido_nao_rebaixa_obrigacao_independente() -> None:
    doc = spec("O relatório deve ser gerado em tempo hábil.")
    d = decide(
        doc,
        {"CA-001": _one("O relatório deve ser gerado")},
        [critical("CA-001", term="em tempo hábil")],
    )
    gerado, prazo = d.obligations_of("CA-001")
    assert gerado.decision == "liberado"
    assert gerado.testability == "total"
    assert "qualificador_retido" in gerado.reasons  # rastreabilidade preservada
    assert prazo.decision == "bloqueado"
    assert prazo.testability == "indeterminada"
    c = d.criterion("CA-001")
    assert c.decision == "liberado_parcialmente"
    assert c.testability == "parcial"  # o critério segue parcial pelo qualificador


def test_mud04_tres_obrigacoes_sem_sobreposicao() -> None:
    doc = spec(
        'Ao publicar, o portal deve mostrar o aviso "Publicado" e indexar a página rapidamente.'
    )
    decomp = {"CA-001": _two('o portal deve mostrar o aviso "Publicado"', "indexar a página")}
    d = decide(doc, decomp, [critical("CA-001", term="rapidamente")])
    aviso, indexar, rapido = d.obligations_of("CA-001")
    assert (aviso.testability, indexar.testability) == ("total", "total")
    assert (aviso.decision, indexar.decision) == ("liberado", "liberado")
    assert (rapido.excerpt, rapido.decision) == ("rapidamente", "bloqueado")


# ---------------------------------------------------------------- MUD-05 (DV-05)

_TARGET = "O pedido deve ser gravado e a nota fiscal deve ser emitida pela tabela fictícia."


def _mud05(dependent: str) -> object:
    doc = spec(_TARGET, dependent)
    decomp = {
        "CA-001": _two(
            "O pedido deve ser gravado", "a nota fiscal deve ser emitida pela tabela fictícia"
        )
    }
    return decide(doc, decomp, [critical("CA-001", term="tabela fictícia")])


def test_mud05_alvo_parcial_com_parte_usada_liberada_libera_o_dependente() -> None:
    d = _mud05("Depois do pedido gravado (CA-001), o cliente deve receber o número do pedido.")
    assert d.criterion("CA-001").decision == "liberado_parcialmente"  # type: ignore[attr-defined]
    assert d.criterion("CA-002").decision == "liberado"  # type: ignore[attr-defined]
    (ob,) = d.obligations_of("CA-002")  # type: ignore[attr-defined]
    (dep,) = ob.depends_on
    assert dep.reference_excerpt == "Depois do pedido gravado"


def test_mud05_alvo_parcial_com_parte_usada_bloqueada_bloqueia_o_dependente() -> None:
    d = _mud05("Depois da nota fiscal emitida (CA-001), o cliente deve receber a nota.")
    assert d.criterion("CA-002").decision == "bloqueado"  # type: ignore[attr-defined]
    (ob,) = d.obligations_of("CA-002")  # type: ignore[attr-defined]
    assert ob.testability == "total"  # precondição: MUD-01


def test_mud05_parte_usada_nao_localizavel_fica_pendente() -> None:
    d = _mud05("Depois disso (CA-001), o cliente deve ver um aviso.")
    assert d.criterion("CA-002").decision == "pendente_revisao"  # type: ignore[attr-defined]
    (ob,) = d.obligations_of("CA-002")  # type: ignore[attr-defined]
    assert "dependencia_parcialmente_bloqueada" in ob.reasons


# ---------------------------------------------------------------- MUD-06 (DV-14)


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("O cupom deve ser recusado quando o pedido tiver mais de 5 unidades.", "suficiente"),
        ("O desconto deve valer para compras entre R$ 100 e R$ 500.", "suficiente"),
        ("Se o saldo for negativo, o extrato deve mostrar um alerta.", "suficiente"),
        ("O bônus só pode ser pago se a meta for atingida.", "necessaria"),
        ("O acesso deve ser liberado somente quando o crachá estiver ativo.", "necessaria"),
        (
            "A senha deve ter de 8 a 64 caracteres, inclusive; fora desse intervalo deve ser "
            "recusada.",
            "necessaria_e_suficiente",
        ),
        ("O alarme dispara se e somente se a porta abrir.", "necessaria_e_suficiente"),
        (
            "Quando o estoque acabar, o item deve ficar indisponível; caso contrário, deve "
            "ficar à venda.",
            "necessaria_e_suficiente",
        ),
        (
            "O apelido deve ter pelo menos 3 letras; apelidos mais curtos devem ser recusados.",
            "necessaria_e_suficiente",
        ),
        ("O recibo deve mostrar o total.", None),
    ],
)
def test_mud06_tipo_de_condicao(text: str, kind: str | None) -> None:
    assert texto.condition_kind(text) == kind


def test_mud06_obrigacao_carrega_o_tipo_de_condicao() -> None:
    doc = spec("O cupom deve ser recusado quando o pedido tiver mais de 5 unidades.")
    d = decide(doc, {}, [])
    (ob,) = d.obligations_of("CA-001")
    assert ob.condition_kind == "suficiente"


def test_mud06_geracao_recebe_o_tipo_de_condicao_e_o_gate_nao_muda() -> None:
    from sdqe.agents.test_generator import PROMPT, condition_restrictions, generation_restrictions
    from sdqe.contracts import AnalysisReport

    doc = spec(
        "O cupom deve ser recusado quando o pedido tiver mais de 5 unidades.",
        "O bônus só pode ser pago se a meta for atingida.",
        "O recibo deve mostrar o total.",
    )
    d = decide(doc, {}, [])
    report = AnalysisReport.model_construct(
        obligations=d.obligations, partially_released_criteria=d.partially_released
    )
    out = condition_restrictions(report)
    assert out["CA-001"]["tipo_de_condicao"] == ["suficiente"]
    assert out["CA-002"]["tipo_de_condicao"] == ["necessaria"]
    assert "CA-003" not in out
    assert generation_restrictions(report) == {}  # o gate de obrigação retida não muda
    for trecho in ('"suficiente"', '"necessaria"', '"necessaria_e_suficiente"', "complemento"):
        assert trecho in PROMPT
