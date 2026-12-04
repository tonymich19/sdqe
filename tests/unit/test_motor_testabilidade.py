"""REQ-08: o Python valida a avaliação da IA (AC-060..063)."""

from __future__ import annotations

from pathlib import Path

from semantica_helpers import critical, spec

from sdqe.intake.fontes import SourceDecl, register_sources
from sdqe.semantica import (
    Decomposition,
    DependencyProposal,
    EvidenceProposal,
    ObligationProposal,
    decide,
)

TEXTO = "Ao reservar 6 unidades com 5 em estoque, a reserva deve ser recusada."


def _ob(**kw: object) -> ObligationProposal:
    base: dict[str, object] = {"excerpt": "a reserva deve ser recusada", "testability": "total"}
    return ObligationProposal(**(base | kw))  # type: ignore[arg-type]


def test_referencia_fabricada(tmp_path: Path) -> None:
    (tmp_path / "glossario.md").write_text("Recusa: a reserva não é gravada.\n", "utf-8")
    reg = register_sources(
        tmp_path,
        [SourceDecl(id="glossario", path="glossario.md", type="glossary", purpose="termos")],
    )
    casos = {
        "fonte_inexistente": _ob(evidence=[EvidenceProposal(source_id="wiki", excerpt="x")]),
        "trecho_fora_da_fonte": _ob(
            evidence=[EvidenceProposal(source_id="glossario", excerpt="texto que não existe")]
        ),
        "criterio_inexistente": _ob(
            depends_on=[DependencyProposal(criterion_id="CA-999", kind="obrigatoria")]
        ),
    }
    for nome, ob in casos.items():
        d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(ob,))}, [], registry=reg)
        (o,) = d.obligations_of("CA-001")
        assert o.decision == "pendente_revisao", nome
        assert "referencia_fabricada" in [p.code for p in d.problems], nome
    ok = _ob(evidence=[EvidenceProposal(source_id="glossario", excerpt="a reserva não é gravada")])
    d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(ok,))}, [], registry=reg)
    (o,) = d.obligations_of("CA-001")
    assert o.decision == "liberado"
    assert o.evidence[0].line == 1


def test_resultado_inventado_recusado() -> None:
    inventado = _ob(expected_result="HTTP 422 com a mensagem 'Estoque insuficiente'")
    d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(inventado,))}, [])
    (o,) = d.obligations_of("CA-001")
    assert o.decision == "pendente_revisao"
    assert "resultado_inventado" in o.reasons
    assert any(p.code == "resultado_inventado" and "422" in p.message for p in d.problems)
    escrito = _ob(expected_result="a reserva é recusada (6 > 5)")
    d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(escrito,))}, [])
    assert d.obligations_of("CA-001")[0].decision == "liberado"


def test_resultado_vindo_de_fonte_que_esclarece(tmp_path: Path) -> None:
    (tmp_path / "erros.md").write_text("Recusa de estoque: código ESTOQUE_INSUFICIENTE.\n", "utf-8")
    decl = {"id": "erros", "path": "erros.md", "type": "glossary", "purpose": "códigos"}
    ob = _ob(expected_result="código ESTOQUE_INSUFICIENTE")
    contexto = register_sources(tmp_path, [SourceDecl(**decl)])  # type: ignore[arg-type]
    d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(ob,))}, [], registry=contexto)
    assert d.obligations_of("CA-001")[0].decision == "pendente_revisao"  # HUM-003/HUM-012
    esclarece = register_sources(
        tmp_path,
        [SourceDecl(**decl, authority="esclarece")],  # type: ignore[arg-type]
    )
    d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(ob,))}, [], registry=esclarece)
    assert d.obligations_of("CA-001")[0].decision == "liberado"


def test_classificacao_incoerente() -> None:
    ob = _ob(testability="total", missing_info=["mensagem exibida"])
    d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(ob,))}, [])
    (o,) = d.obligations_of("CA-001")
    assert o.testability == "parcial"
    assert "classificacao_incoerente" in o.reasons
    assert any(p.code == "classificacao_incoerente" for p in d.problems)
    # A IA nunca sobe a testabilidade por cima de um Critical.
    d = decide(
        spec(TEXTO),
        {"CA-001": Decomposition(obligations=(_ob(),))},
        [critical("CA-001", term="reserva")],
    )
    (o,) = d.obligations_of("CA-001")
    assert o.decision == "bloqueado"
    assert o.testability != "total"


def test_contradicao_bloqueia_os_dois() -> None:
    doc = spec(
        "Ao reservar 5 unidades com 5 em estoque, a reserva deve ser aceita.",
        "Ao reservar 5 unidades com 5 em estoque, a reserva deve ser recusada.",
    )
    alerts = [
        critical("CA-001", code="CONTRADICAO"),
        critical("CA-002", code="CONTRADICAO"),
    ]
    decomp = {
        "CA-001": Decomposition(
            obligations=(
                ObligationProposal(excerpt="a reserva deve ser aceita", testability="total"),
            )
        ),
        "CA-002": Decomposition(
            obligations=(
                ObligationProposal(excerpt="a reserva deve ser recusada", testability="total"),
            )
        ),
    }
    d = decide(doc, decomp, alerts)
    assert d.criterion("CA-001").decision == "bloqueado"
    assert d.criterion("CA-002").decision == "bloqueado"


def test_implementacao_nao_define_resultado(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "reserva.py").write_text('ERRO = "ESTOQUE_INSUFICIENTE"\n', "utf-8")
    reg = register_sources(
        tmp_path,
        [
            SourceDecl(
                id="codigo",
                path="src/reserva.py",
                type="implementation",
                purpose="onde fica a regra",
                authority="localizacao",
            )
        ],
    )
    ob = _ob(
        expected_result="código ESTOQUE_INSUFICIENTE",
        evidence=[EvidenceProposal(source_id="codigo", excerpt='ERRO = "ESTOQUE_INSUFICIENTE"')],
    )
    d = decide(spec(TEXTO), {"CA-001": Decomposition(obligations=(ob,))}, [], registry=reg)
    (o,) = d.obligations_of("CA-001")
    assert o.decision == "pendente_revisao"
    assert "resultado_inventado" in o.reasons
    assert o.evidence[0].source_id == "codigo"  # localizar no código é permitido
