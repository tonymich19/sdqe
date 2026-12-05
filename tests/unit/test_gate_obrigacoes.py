"""REQ-09: dependências e mensagens do gate por obrigação (AC-070..072)."""

from __future__ import annotations

from semantica_helpers import critical, spec

from sdqe.semantica import Decomposition, DependencyProposal, ObligationProposal, decide

DOC = spec(
    "Ao criar a conta, o cadastro deve ser gravado.",
    "Após o cadastro, o e-mail de boas-vindas deve ser enviado.",
    "Após o cadastro, o painel deve exibir o nome.",
)


def _dep(excerpt: str, target: str, kind: str) -> Decomposition:
    return Decomposition(
        obligations=(
            ObligationProposal(
                excerpt=excerpt,
                testability="total",
                depends_on=[DependencyProposal(criterion_id=target, kind=kind)],  # type: ignore[arg-type]
            ),
        )
    )


def test_dependencia_obrigatoria_propaga_e_informativa_nao() -> None:
    decomp = {
        "CA-002": _dep("o e-mail de boas-vindas deve ser enviado", "CA-001", "obrigatoria"),
        "CA-003": _dep("o painel deve exibir o nome", "CA-001", "informativa"),
    }
    d = decide(DOC, decomp, [critical("CA-001", term="criar a conta")])
    assert d.criterion("CA-001").decision == "bloqueado"
    (email,) = d.obligations_of("CA-002")
    assert email.decision == "bloqueado"
    assert "bloqueado_por_dependencia:CA-001" in email.reasons
    assert d.criterion("CA-003").decision == "liberado"
    livre = decide(DOC, decomp, [])
    assert livre.criterion("CA-002").decision == "liberado"


def test_ciclo_de_dependencias() -> None:
    decomp = {
        "CA-001": _dep("o cadastro deve ser gravado", "CA-002", "obrigatoria"),
        "CA-002": _dep("o e-mail de boas-vindas deve ser enviado", "CA-001", "obrigatoria"),
    }
    d = decide(DOC, decomp, [])
    assert d.criterion("CA-001").decision == "pendente_revisao"
    assert d.criterion("CA-002").decision == "pendente_revisao"
    assert "ciclo_de_dependencias" in [p.code for p in d.problems]
    assert d.criterion("CA-003").decision == "liberado"


def test_bloqueio_total_nao_diz_que_os_demais_seguem() -> None:
    from sdqe.semantica import gate_message

    todos = decide(DOC, {}, [critical(c) for c in ("CA-001", "CA-002", "CA-003")])
    msg = gate_message(todos)
    assert "Nenhum critério liberado" in msg
    assert "os demais seguem" not in msg
    alguns = decide(DOC, {}, [critical("CA-001")])
    assert "os demais seguem" in gate_message(alguns)
    assert gate_message(decide(DOC, {}, [])) == ""


def test_gate_oficial_reprova_cobertura_parcial() -> None:
    from sdqe.contracts import CoverageReport, CriterionCoverage, RequirementCoverage
    from sdqe.pipeline import _official_reasons

    def cov(status: str, extent: str) -> CoverageReport:
        cc = CriterionCoverage(
            criterion_id="CA-001",
            text="x",
            status=status,  # type: ignore[arg-type]
            extent=extent,  # type: ignore[arg-type]
            origin="oficial",
        )
        return CoverageReport(
            spec_sha256="s",
            requirements=[RequirementCoverage(requirement_id="RF-001", title="t", criteria=[cc])],
            automatable_total=1,
            automatable_with_test=0,
            human_review=0,
            blocked=0,
            uncovered_criteria=[],
            partial_criteria=["CA-001"] if extent == "parcial" else [],
            summary="",
        )

    reasons = _official_reasons(cov("coberto_parcial", "parcial"))
    assert [(r.code, r.items) for r in reasons] == [("cobertura_parcial", ["CA-001"])]
    assert _official_reasons(cov("coberto", "integral")) == []
