"""DV-13 (rodada 3): referência escrita entre critérios não é sempre dependência obrigatória.

Tipos: documental (remissão "ver CA-001"), informativa (só a IA declara), precondição
(referência na condição comum: estado alcançado antes), execução (a condição pede que o
outro critério tenha sido executado), resultado esperado (o resultado usa o do outro
critério) e obrigatória (a IA declara dependência entre obrigações). Documental e informativa
nunca bloqueiam; as outras bloqueiam só pelas obrigações não qualificadoras do alvo. Domínios
sintéticos, sem relação com IDs do Golden.
"""

from __future__ import annotations

from semantica_helpers import critical, spec

from sdqe.semantica import Decomposition, DependencyProposal, ObligationProposal, decide


def _kinds(d: object, cid: str) -> list[tuple[str, str]]:
    return [
        (x.criterion_id, x.kind)
        for o in d.obligations_of(cid)  # type: ignore[attr-defined]
        for x in o.depends_on
    ]


def test_remissao_e_documental_e_nao_bloqueia() -> None:
    doc = spec(
        "A apólice deve calcular o prêmio pela tabela fictícia.",
        "O certificado deve mostrar o número da apólice (ver CA-001).",
    )
    d = decide(doc, {}, [critical("CA-001", term="tabela fictícia")])
    assert _kinds(d, "CA-002") == [("CA-001", "documental")]
    assert d.criterion("CA-002").decision == "liberado"


def test_referencia_na_condicao_e_precondicao() -> None:
    doc = spec(
        "O aluno deve conseguir entrar com matrícula válida.",
        "Depois da entrada (CA-001), o boletim deve listar as notas.",
    )
    d = decide(doc, {}, [])
    assert _kinds(d, "CA-002") == [("CA-001", "precondicao")]


def test_referencia_no_resultado_e_resultado_esperado_e_bloqueia() -> None:
    doc = spec(
        "O frete deve seguir a tabela fictícia.",
        "O total com frete (CA-001) deve aparecer na nota.",
    )
    d = decide(doc, {}, [critical("CA-001", term="tabela fictícia")])
    assert _kinds(d, "CA-002") == [("CA-001", "resultado_esperado")]
    assert d.criterion("CA-002").decision == "bloqueado"


def test_referencia_de_execucao() -> None:
    doc = spec(
        "A rotina de fechamento deve consolidar o caixa.",
        "Após a execução do fechamento (CA-001), o relatório deve ser gerado.",
    )
    d = decide(doc, {}, [])
    assert _kinds(d, "CA-002") == [("CA-001", "execucao")]


def test_precondicao_nao_e_bloqueada_pelo_qualificador_subjetivo_do_alvo() -> None:
    # O alvo libera a parte objetiva; só o qualificador fica bloqueado. O dependente segue.
    doc = spec(
        "O aluno deve conseguir entrar com matrícula válida.",
        "Após a entrada (CA-001), o portal deve mostrar o nome do aluno de forma amigável.",
        "Depois do portal exibido (CA-002), o botão Sair deve encerrar a sessão.",
    )
    dec = {
        "CA-002": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="o portal deve mostrar o nome do aluno", testability="total"
                ),
            )
        )
    }
    d = decide(doc, dec, [critical("CA-002", term="amigável")])
    assert d.criterion("CA-002").decision == "liberado_parcialmente"
    assert _kinds(d, "CA-003") == [("CA-002", "precondicao")]
    assert d.criterion("CA-003").decision == "liberado"


def test_precondicao_com_alvo_todo_bloqueado_bloqueia() -> None:
    doc = spec(
        "O aluno deve conseguir entrar de forma adequada.",
        "Depois da entrada (CA-001), o boletim deve listar as notas.",
    )
    d = decide(doc, {}, [critical("CA-001", term="adequada")])
    assert d.criterion("CA-002").decision == "bloqueado"


def test_ia_declara_informativa_sem_texto_e_nao_bloqueia() -> None:
    doc = spec("O frete deve seguir a tabela fictícia.", "A nota deve trazer o CNPJ.")
    dec = {
        "CA-002": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="A nota deve trazer o CNPJ",
                    testability="total",
                    depends_on=[DependencyProposal(criterion_id="CA-001", kind="informativa")],
                ),
            )
        )
    }
    d = decide(doc, dec, [critical("CA-001", term="tabela fictícia")])
    assert _kinds(d, "CA-002") == [("CA-001", "informativa")]
    assert d.criterion("CA-002").decision == "liberado"


def test_ia_nao_rebaixa_referencia_escrita_no_resultado() -> None:
    doc = spec(
        "O frete deve seguir a tabela fictícia.",
        "O total com frete (CA-001) deve aparecer na nota.",
    )
    dec = {
        "CA-002": Decomposition(
            obligations=(
                ObligationProposal(
                    excerpt="O total com frete (CA-001) deve aparecer na nota",
                    testability="total",
                    depends_on=[DependencyProposal(criterion_id="CA-001", kind="informativa")],
                ),
            )
        )
    }
    d = decide(doc, dec, [critical("CA-001", term="tabela fictícia")])
    assert _kinds(d, "CA-002") == [("CA-001", "resultado_esperado")]
    assert d.criterion("CA-002").decision == "bloqueado"
