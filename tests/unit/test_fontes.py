"""REQ-05 (SEM-007, SEM-012): registro explícito de fontes, com hash e autoridade."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from sdqe.intake.fontes import SourceDecl, SourceError, SourceRegistry, register_sources


def _decl(**kw: str) -> SourceDecl:
    base = {
        "id": "spec",
        "path": "docs/spec.md",
        "type": "functional_spec",
        "purpose": "comportamento esperado",
        "authority": "define_comportamento",
    }
    base.update(kw)
    return SourceDecl.model_validate(base)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "spec.md").write_text("- CA-001: o status deve ser X.\n", "utf-8")
    (tmp_path / "docs" / "glossario.md").write_text(
        "Cliente premium: cliente com 5 pedidos pagos.\n", "utf-8"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("x = 1\n", "utf-8")
    return tmp_path


def test_registro_tem_id_tipo_hash_finalidade_e_autoridade(root: Path) -> None:
    reg = register_sources(root, [_decl()])
    src = reg.get("spec")
    assert src is not None
    data = (root / "docs" / "spec.md").read_bytes()
    assert src.sha256 == hashlib.sha256(data).hexdigest()
    assert src.type == "functional_spec"
    assert src.purpose
    assert src.authority == "define_comportamento"


def test_fonte_sem_registro_nao_e_usada(root: Path) -> None:
    reg = register_sources(root, [_decl()])
    assert reg.get("glossario") is None
    with pytest.raises(SourceError, match="não registrada"):
        reg.require("glossario")
    with pytest.raises(ValueError, match="purpose"):
        SourceDecl.model_validate({"id": "g", "path": "docs/glossario.md", "type": "glossary"})


@pytest.mark.parametrize(
    "path",
    ["https://exemplo.com/spec.md", "../fora.md", "/etc/passwd", "docs/nao-existe.md"],
)
def test_fonte_externa_recusada(root: Path, path: str) -> None:
    with pytest.raises(SourceError):
        register_sources(root, [_decl(path=path)])


def test_link_simbolico_recusado(root: Path) -> None:
    (root / "docs" / "atalho.md").symlink_to(root / "docs" / "spec.md")
    with pytest.raises(SourceError, match="link simbólico"):
        register_sources(root, [_decl(path="docs/atalho.md")])


def test_implementacao_so_com_autoridade_localizacao(root: Path) -> None:
    impl = _decl(id="app", path="src/app.py", type="implementation", authority="esclarece")
    with pytest.raises(SourceError, match="localizacao"):
        register_sources(root, [_decl(), impl])
    ok = _decl(id="app", path="src/app.py", type="implementation", authority="localizacao")
    reg = register_sources(root, [_decl(), ok])
    assert reg.can_define_expected("app") is False
    assert reg.can_define_expected("spec") is True


def test_uma_so_fonte_define_comportamento(root: Path) -> None:
    outra = _decl(id="glossario", path="docs/glossario.md", type="glossary")
    with pytest.raises(SourceError, match="define_comportamento"):
        register_sources(root, [_decl(), outra])


def test_ids_repetidos_recusados(root: Path) -> None:
    g = _decl(path="docs/glossario.md", type="glossary", authority="contexto")
    with pytest.raises(SourceError, match="repetido"):
        register_sources(root, [_decl(), g])


def test_autoridade_padrao_contexto_nao_esclarece(root: Path) -> None:
    g = SourceDecl.model_validate(
        {"id": "g", "path": "docs/glossario.md", "type": "glossary", "purpose": "termos"}
    )
    assert g.authority == "contexto"
    reg = register_sources(root, [_decl(), g])
    assert reg.can_clarify("g") is False
    assert isinstance(reg, SourceRegistry)


def test_trecho_conferido_na_fonte(root: Path) -> None:
    g = _decl(id="g", path="docs/glossario.md", type="glossary", authority="esclarece")
    reg = register_sources(root, [_decl(), g])
    assert reg.find_excerpt("g", "cliente com 5 pedidos  pagos") == 1  # espaços normalizados
    assert reg.find_excerpt("g", "cliente com 10 pedidos") is None
    assert reg.find_excerpt("inexistente", "x") is None


# ---------------------------------------------------------------- M3: fontes na análise


SPEC_PREMIUM = (
    "# Spec\n\n## RF-001 — Desconto\n\n### Descrição\nDesconto para clientes.\n\n"
    "### Critérios de aceite\n- CA-001: Quando o cliente premium compra, o desconto deve ser "
    "aplicado.\n"
)


def _premium_review(source_id: str | None, excerpt: str) -> dict[str, object]:
    written: dict[str, object] = {"term": "cliente premium", "definition_excerpt": excerpt}
    if source_id is not None:
        written["source_id"] = source_id
    return {
        "criteria": [
            {
                "criterion_id": "CA-001",
                "result_excerpt": "o desconto deve ser aplicado",
                "undefined_terms": [],
                "written_terms": [written],
                "contradicts": [],
            }
        ],
        "findings": [],
    }


def _analyze(root: Path, fake_llm, authority: str, review: dict[str, object]):  # type: ignore[no-untyped-def]
    from sdqe.agents.spec_analyzer import analyze
    from sdqe.spec.parser import parse_text

    reg = register_sources(
        root,
        [_decl(id="glossario", path="docs/glossario.md", type="glossary", authority=authority)],
    )
    llm = fake_llm({"analise_semantica": review})
    return analyze(parse_text(SPEC_PREMIUM, "spec.md"), llm, None, reg), llm


def test_esclarecimento_exige_trecho_e_autoridade(root: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    trecho = "Cliente premium: cliente com 5 pedidos pagos."
    ok, llm = _analyze(root, fake_llm, "esclarece", _premium_review("glossario", trecho))
    assert [a.code for a in ok.alerts] == []
    assert ok.blocked_criteria == []
    # A fonte declarada vai para a IA com a autoridade; a implementação nunca vai.
    prompt = llm.prompts[0][1]
    assert "glossario" in prompt
    assert "esclarece" in prompt
    sem_autoridade, _ = _analyze(root, fake_llm, "contexto", _premium_review("glossario", trecho))
    assert [a.code for a in sem_autoridade.alerts] == ["TERMO_SEM_DEFINICAO"]
    assert sem_autoridade.blocked_criteria == ["CA-001"]
    inventado, _ = _analyze(
        root, fake_llm, "esclarece", _premium_review("glossario", "premium é quem gasta 1000")
    )
    assert [a.code for a in inventado.alerts] == ["TERMO_SEM_DEFINICAO"]
    fora_da_spec, _ = _analyze(root, fake_llm, "esclarece", _premium_review(None, trecho))
    assert [a.code for a in fora_da_spec.alerts] == ["TERMO_SEM_DEFINICAO"]


def test_fonte_auxiliar_nao_sobrescreve_spec(root: Path) -> None:
    from sdqe.semantica import Decomposition, SourceConflictProposal, decide
    from sdqe.spec.parser import parse_text

    reg = register_sources(
        root,
        [_decl(id="glossario", path="docs/glossario.md", type="glossary", authority="esclarece")],
    )
    doc = parse_text(SPEC_PREMIUM, "spec.md").document
    conflito = SourceConflictProposal(
        source_id="glossario",
        excerpt="cliente com 5 pedidos pagos",
        explanation="a spec trata premium de outro jeito",
    )
    d = decide(doc, {"CA-001": Decomposition(conflicts=(conflito,))}, [], registry=reg)
    crit = d.criterion("CA-001")
    assert crit.decision == "pendente_revisao"
    assert "conflito_entre_fontes" in [p.code for p in d.problems]
    (ob,) = d.obligations_of("CA-001")
    assert ob.excerpt == doc.requirements[0].criteria[0].text  # a spec não muda
    falso = SourceConflictProposal(source_id="glossario", excerpt="não existe", explanation="x")
    d = decide(doc, {"CA-001": Decomposition(conflicts=(falso,))}, [], registry=reg)
    assert d.criterion("CA-001").decision == "pendente_revisao"
    assert "referencia_fabricada" in [p.code for p in d.problems]


# ---------------------------------------------------------------- G2-023: autoridade (AC-243..245)


def _two_defs(*written: tuple[str | None, str]) -> dict[str, object]:
    review = _premium_review(None, "x")
    crit = review["criteria"][0]  # type: ignore[index]
    crit["written_terms"] = [  # type: ignore[index]
        {"term": "cliente premium", "definition_excerpt": e, **({"source_id": s} if s else {})}
        for s, e in written
    ]
    return review


def test_definicoes_contraditorias_nao_resolvem_o_termo(root: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    (root / "docs" / "glossario.md").write_text(
        "Cliente premium: cliente com 5 pedidos pagos.\n"
        "Cliente premium: cliente com assinatura anual ativa.\n",
        "utf-8",
    )
    rep, _ = _analyze(
        root,
        fake_llm,
        "esclarece",
        _two_defs(
            ("glossario", "Cliente premium: cliente com 5 pedidos pagos."),
            ("glossario", "Cliente premium: cliente com assinatura anual ativa."),
        ),
    )
    (alerta,) = rep.alerts
    assert alerta.code == "TERMO_SEM_DEFINICAO"
    assert "definições diferentes" in alerta.message
    assert rep.blocked_criteria == ["CA-001"]


def test_mesma_definicao_citada_duas_vezes_continua_valendo(root: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    trecho = "Cliente premium: cliente com 5 pedidos pagos."
    rep, _ = _analyze(
        root, fake_llm, "esclarece", _two_defs(("glossario", trecho), ("glossario", trecho))
    )
    assert rep.alerts == []


def test_referencia_a_fonte_inexistente_nao_define(root: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    trecho = "Cliente premium: cliente com 5 pedidos pagos."
    rep, _ = _analyze(root, fake_llm, "esclarece", _premium_review("wiki_interna", trecho))
    assert [a.code for a in rep.alerts] == ["TERMO_SEM_DEFINICAO"]
    assert "não está registrada" in rep.alerts[0].message
