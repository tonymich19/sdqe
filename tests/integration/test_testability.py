"""Testabilidade por perguntas fixas: a IA (simulada) responde, o Python classifica.

Os critérios são sintéticos e cobrem os três tipos de regressão pedidos: lista exibida na
interface web, conteúdo de uma pré-visualização de impressão e resultado de API.
"""

from __future__ import annotations

import json
from pathlib import Path

from sdqe.agents import testability
from sdqe.pipeline import build_context
from sdqe.project import Project
from sdqe.spec.parser import parse_text

SPEC = """## RF-001 — Cadastro

### Descrição
Cadastro de pessoas.

### Critérios de aceite
- CA-001: Quando a API recebe GET /pessoas/7 de uma pessoa existente, então responde 200 com o nome salvo.
- CA-002: Quando o usuário abre a lista de pessoas na aplicação web, então o nome e o e-mail de cada pessoa aparecem.
- CA-003: Quando o usuário abre a pré-visualização de impressão, então ela mostra o nome e o e-mail, e o layout cabe em uma página.
- CA-004: O cadastro deve ser agradável.
"""


def _a(cid: str, excerpt: str | None, observable: str, interface: str, **kw: object) -> dict:
    return {
        "criterion_id": cid,
        "result_excerpt": excerpt,
        "observable": observable,
        "interface": interface,
        "human_judgment": kw.get("human", False),
        "human_judgment_reason": kw.get("why"),
        "parts": kw.get("parts", []),
        "external_dependencies": [],
        "technical_limits": kw.get("limits", []),
        "spec_gaps": kw.get("gaps", []),
    }


ANSWERS = {
    "criteria": [
        _a(
            "CA-001",
            "responde 200 com o nome salvo",
            "sim",
            "api",
            gaps=["a spec não define o formato do nome"],
        ),
        _a("CA-002", "o nome e o e-mail de cada pessoa aparecem", "sim", "ui_web"),
        _a(
            "CA-003",
            "ela mostra o nome e o e-mail, e o layout cabe em uma página",
            "parcial",
            "visual_ou_fisico",
            human=True,
            why="caber em uma página depende de papel e escala",
            parts=[
                {
                    "part": "ela mostra o nome e o e-mail",
                    "observable_by_program": True,
                    "interface": "ui_web",
                },
                {
                    "part": "o layout cabe em uma página",
                    "observable_by_program": False,
                    "interface": "visual_ou_fisico",
                },
                {
                    "part": "e imprime em cores",
                    "observable_by_program": True,
                    "interface": "ui_web",
                },
            ],
        ),
        _a("CA-004", None, "nao", "outro"),
    ]
}


def _setup(root: Path) -> Project:
    (root / "spec" / "requisitos.md").write_text(SPEC, encoding="utf-8")
    return Project.load(root)


def test_conceitual_separado_da_capacidade_atual_e_hibrido_com_partes(
    app_python: Path, fake_llm
) -> None:
    project = _setup(app_python)
    ctx = build_context(app_python, "testabilidade", llm=fake_llm({"testabilidade": ANSWERS}))
    doc = parse_text(SPEC).document
    rep = testability.classify(doc, project, ctx.adapter, ctx.llm)  # type: ignore[arg-type]
    d = {x.criterion_id: x for x in rep.decisions}
    assert (d["CA-001"].conceptual, d["CA-001"].current) == ("automatico", "automatico")
    # Lacuna da spec é registrada, mas não rebaixa a classificação.
    assert any("lacunas da spec" in r for r in d["CA-001"].reasons)
    # Lista na interface web: testável em tese, mas a integração não alcança a UI.
    assert (d["CA-002"].conceptual, d["CA-002"].current) == ("automatico", "manual")
    assert any("não alcança a interface 'ui_web'" in r for r in d["CA-002"].reasons)
    # Pré-visualização: híbrido em tese; parte citada que não está no critério é ignorada.
    assert d["CA-003"].conceptual == "hibrido"
    assert d["CA-003"].current == "manual"
    assert [p.part for p in d["CA-003"].parts] == [
        "ela mostra o nome e o e-mail",
        "o layout cabe em uma página",
    ]
    assert any("ignoradas" in r for r in d["CA-003"].reasons)
    assert (d["CA-004"].conceptual, d["CA-004"].current) == ("indeterminado", "indeterminado")

    # Com uma integração que alcança a UI, a parte observável vira automática e a outra manual.
    rep_ui = testability.classify(doc, project, ctx.adapter, ctx.llm, adapter_reaches_ui=True)  # type: ignore[arg-type]
    d3 = {x.criterion_id: x for x in rep_ui.decisions}["CA-003"]
    assert d3.current == "hibrido"
    assert [p.kind for p in d3.parts] == ["automatico", "manual"]


def test_aprovacao_humana_e_preservada_e_o_impacto_registrado(app_python: Path, fake_llm) -> None:
    project = _setup(app_python)
    cfg = json.loads((app_python / "sdqe.json").read_text(encoding="utf-8"))
    cfg["approval"] = {"file": "aprovacoes.json", "approvers": ["Pessoa Fixture"]}
    (app_python / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    project = Project.load(app_python)
    doc = parse_text(SPEC).document
    from sdqe import approvals
    from sdqe.contracts import ClassificationProposal

    _, crit = next((r, c) for r, c in doc.all_criteria() if c.id == "CA-001")
    approvals.save_proposals(
        project,
        [
            ClassificationProposal(
                criterion_id="CA-001",
                requirement_id="RF-001",
                criterion_sha256=approvals.criterion_sha("RF-001", crit),
                proposed="manual",
                reason="fixture",
            )
        ],
    )
    approvals.approve(project, doc, ["CA-001"], "Pessoa Fixture", None, None)
    ctx = build_context(app_python, "testabilidade", llm=fake_llm({"testabilidade": ANSWERS}))
    rep = testability.classify(doc, project, ctx.adapter, ctx.llm)  # type: ignore[arg-type]
    d1 = next(x for x in rep.decisions if x.criterion_id == "CA-001")
    assert d1.approved == "manual"
    assert d1.current == "automatico"
    assert "continua valendo" in (d1.approval_impact or "")
    stored = approvals.valid_approvals(project, doc)
    assert stored is not None
    assert stored["CA-001"].decided == "manual"  # nada foi aprovado ou mudado pelo SDQE


def test_cli_testabilidade(app_python: Path, fake_llm, monkeypatch, capsys) -> None:
    _setup(app_python)
    from sdqe import cli, pipeline

    real = pipeline.build_context
    monkeypatch.setattr(
        cli,
        "build_context",
        lambda root, cmd, use_llm=True: real(root, cmd, llm=fake_llm({"testabilidade": ANSWERS})),
    )
    assert cli.main(["--projeto", str(app_python), "testabilidade"]) == 0
    out = capsys.readouterr().out
    assert "CA-002: conceitual automatico, atual manual" in out
