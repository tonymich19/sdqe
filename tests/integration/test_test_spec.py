"""P1 — Test Specification e recomendações (docs/test-spec/ESPECIFICACAO.md, TS-CA-01..13)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from sdqe.agents import test_generator
from sdqe.cli import _latest_analysis, main
from sdqe.contracts import GenerationReport
from sdqe.intake.aplicacao import read_spec
from sdqe.pipeline import build_context, run_cycle
from sdqe.project import ConfigError, Project
from sdqe.test_spec import (
    LLMTestSpec,
    TestSpecDocument,
    approve,
    generation_inputs,
    load,
    propose,
    review_states,
    save,
)
from sdqe.test_spec.recomendacoes import recommend, render_markdown


def _analyze(root: Path) -> None:
    assert main(["--projeto", str(root), "analisar", "--sem-ia"]) in (0, 1)


def _ctx(root: Path):  # type: ignore[no-untyped-def]
    project = Project.load(root)
    return project, read_spec(project).document, _latest_analysis(project)


def _scenario(**kw: Any) -> dict[str, Any]:
    base = {
        "title": "recusa acima do estoque",
        "dimension": "funcional",
        "behavior": "negativo",
        "strategy": "unitario",
        "quote": "a reserva deve ser recusada",
        "preconditions": ["item com 5 em estoque"],
        "steps": ["reservar 6 unidades"],
        "expected": "a reserva é recusada",
    }
    return {**base, **kw}


def _ia_handler(prompt: str) -> dict[str, Any]:
    req = json.loads(prompt.split("REQUISITO:\n", 1)[1])
    out = []
    for c in req["criterios"]:
        if c["id"] == "CA-001":
            scen = [
                _scenario(),
                _scenario(title="limite exato", behavior="valor_limite", strategy="e2e"),
                _scenario(title="inventado", quote="recusa com mensagem 'sem estoque'"),
            ]
        else:
            words = " ".join(c["texto"].split()[:4])
            scen = [_scenario(title=f"cenário {c['id']}", behavior="caminho_feliz", quote=words)]
        out.append({"criterion_id": c["id"], "scenarios": scen})
    return {"criteria": out}


# ------------------------------------------------------------------ TS-CA-01, 02


def test_ts01_esqueleto_sem_ia_e_ts02_critical_fica_de_fora(app_python: Path) -> None:
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    analysis = analysis.model_copy(update={"blocked_criteria": ["CA-002"]})
    rep = propose(project, doc, analysis, None)
    ts = load(project)
    ids = [e.criterion_id for e in ts.criteria]
    assert "CA-002" not in ids
    assert rep.skipped["CA-002"].startswith("bloqueado por Critical")
    assert rep.mode == "sem_ia"
    for e in ts.criteria:
        assert len(e.scenarios) == 1
        s = e.scenarios[0]
        assert (s.behavior, s.strategy, s.origin) == ("nao_classificado", "nao_definida", "sem_ia")
        assert s.id == f"CEN-{e.criterion_id}-01"
    md = (app_python / "test-spec" / "TEST-SPEC.md").read_text("utf-8")
    assert "pendente de revisão humana" in md


def test_ts01_cli_sem_ia_nao_chama_ia(app_python: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    _analyze(app_python)
    capsys.readouterr()
    assert main(["--projeto", str(app_python), "especificar-testes", "--sem-ia"]) == 0
    out = capsys.readouterr().out
    assert "sem IA" in out
    assert "Revisão humana pendente" in out
    assert (app_python / "sdqe-test-spec.json").is_file()
    runs = sorted((app_python / ".sdqe" / "runs").glob("*/test_spec.json"))
    assert runs, "a execução grava o artefato test_spec.json"
    manifest = json.loads((runs[-1].parent / "manifest.json").read_text("utf-8"))
    assert manifest["command"] == "especificar-testes"
    assert not manifest["llm"] or not manifest["llm"].get("calls")


def test_especificar_exige_analise_da_spec_atual(app_python: Path) -> None:
    assert main(["--projeto", str(app_python), "especificar-testes", "--sem-ia"]) == 2
    _analyze(app_python)
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8") + "\n", encoding="utf-8")
    spec.write_text(spec.read_text("utf-8").replace("6 unidades", "7 unidades"), "utf-8")
    assert main(["--projeto", str(app_python), "especificar-testes", "--sem-ia"]) == 2


# ------------------------------------------------------------------ TS-CA-03, 04


def test_ts03_trecho_nao_literal_e_descartado(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    llm = fake_llm({"especificar_testes": _ia_handler})
    rep = propose(project, doc, analysis, llm)
    assert rep.mode == "ia"
    assert [d.title for d in rep.discarded] == ["inventado"]
    ca1 = next(e for e in load(project).criteria if e.criterion_id == "CA-001")
    assert [s.id for s in ca1.scenarios] == ["CEN-CA-001-01", "CEN-CA-001-02"]
    assert {s.origin for s in ca1.scenarios} == {"ia"}
    # Só a spec validada entra no pedido; o código da aplicação não.
    assert all("def reservar" not in p for _, p in llm.prompts)


@pytest.mark.parametrize(
    "bad",
    [
        {"behavior": "feliz"},
        {"strategy": "smoke"},
        {"dimension": "nao_funcional"},  # sem quality e com behavior
        {"dimension": "funcional", "quality": "desempenho"},
    ],
)
def test_ts04_listas_fechadas(bad: dict[str, Any]) -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        LLMTestSpec.model_validate(
            {"criteria": [{"criterion_id": "CA-001", "scenarios": [_scenario(**bad)]}]}
        )


def test_ts04_resposta_invalida_vira_erro_sem_inventar(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)

    def bad(_: str) -> dict[str, Any]:
        return {"criteria": [{"criterion_id": "CA-001", "scenarios": [_scenario(strategy="x")]}]}

    rep = propose(project, doc, analysis, fake_llm({"especificar_testes": bad}))
    assert rep.errors
    assert not load(project).criteria


# ------------------------------------------------------------------ TS-CA-05


def test_ts05_rodar_de_novo_preserva_e_refazer_forca(app_python: Path) -> None:
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    propose(project, doc, analysis, None)
    ts = load(project)
    edited = ts.criteria[0].model_copy(
        update={
            "scenarios": [
                ts.criteria[0]
                .scenarios[0]
                .model_copy(update={"title": "editado por pessoa", "origin": "humano"})
            ]
        }
    )
    save(project, ts.model_copy(update={"criteria": [edited, *ts.criteria[1:]]}))
    rep = propose(project, doc, analysis, None)
    assert edited.criterion_id in rep.kept
    first = load(project).criteria[0]
    assert first.scenarios[0].title == "editado por pessoa"

    approve(project, doc, [first.criterion_id], "Ana", None)
    rep = propose(project, doc, analysis, None, redo={first.criterion_id})
    assert first.criterion_id in rep.kept_approved  # aprovada nunca é sobrescrita
    assert load(project).criteria[0].scenarios[0].title == "editado por pessoa"

    other = load(project).criteria[1].criterion_id
    rep = propose(project, doc, analysis, None, redo={other})
    assert other in rep.created
    with pytest.raises(ConfigError):
        propose(project, doc, analysis, None, redo={"CA-999"})


# ------------------------------------------------------------------ TS-CA-06, 07, 13


def test_ts06_aprovacao_humana_com_hashes(app_python: Path) -> None:
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    with pytest.raises(ConfigError):
        approve(project, doc, ["CA-001"], "Ana", None)  # sem Test Spec
    propose(project, doc, analysis, None)
    with pytest.raises(ConfigError):
        approve(project, doc, ["CA-001"], "  ", None)
    with pytest.raises(ConfigError):
        approve(project, doc, ["CA-999"], "Ana", None)
    [rec] = approve(project, doc, ["CA-001"], "Ana", "revisado")
    assert rec.approved_by == "Ana"
    assert len(rec.criterion_sha256) == 16
    assert len(rec.scenarios_sha256) == 16
    states = review_states(project, doc)
    assert states["CA-001"] == "aprovada"
    assert states["CA-002"] == "pendente"
    md = (app_python / "test-spec" / "TEST-SPEC.md").read_text("utf-8")
    assert "aprovada por pessoa: Ana" in md


def test_ts06_respeita_pessoas_designadas(app_python: Path) -> None:
    cfg_path = app_python / "sdqe.json"
    cfg = json.loads(cfg_path.read_text("utf-8"))
    cfg["approval"] = {"file": "sdqe-aprovacoes.json", "approvers": ["Ana (QA)"]}
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    _analyze(app_python)
    assert main(["--projeto", str(app_python), "especificar-testes", "--sem-ia"]) == 0
    args = ["--projeto", str(app_python), "aprovar-test-spec", "CA-001"]
    assert main([*args, "--por", "Bruno"]) == 2
    assert main([*args, "--por", "Ana (QA)"]) == 0


def test_ts07_editar_cenario_ou_criterio_expira(app_python: Path) -> None:
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    propose(project, doc, analysis, None)
    approve(project, doc, ["CA-001", "CA-002"], "Ana", None)
    ts = load(project)
    changed = [
        e.model_copy(
            update={"scenarios": [e.scenarios[0].model_copy(update={"strategy": "manual"})]}
        )
        if e.criterion_id == "CA-001"
        else e
        for e in ts.criteria
    ]
    save(project, TestSpecDocument(criteria=changed))
    assert review_states(project, doc)["CA-001"] == "expirada"
    assert review_states(project, doc)["CA-002"] == "aprovada"
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8").replace("5 unidades de um item", "5 unidades do item"))
    doc2 = read_spec(project).document
    assert review_states(project, doc2)["CA-002"] == "expirada"
    with pytest.raises(ConfigError):
        approve(project, doc2, ["CA-002"], "Ana", None)  # Test Spec é de outra versão


# ------------------------------------------------------------------ TS-CA-08, 09, 10


def _gen_handler(prompts: list[str]):  # type: ignore[no-untyped-def]
    import importlib.util

    path = Path(__file__).parent / "test_cycle.py"
    spec = importlib.util.spec_from_file_location("_sdqe_test_cycle", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    gen_handler = mod.gen_handler

    def h(prompt: str) -> dict[str, object]:
        prompts.append(prompt)
        return gen_handler(prompt)

    return h


def _prepare_cycle(root: Path) -> None:
    shutil.rmtree(root / "tests" / "sdqe")


def test_ts08_sem_test_spec_nada_muda(app_python: Path) -> None:
    project = Project.load(app_python)
    doc = read_spec(project).document
    assert generation_inputs(project, doc) == ({}, None)
    req = doc.requirements[0]
    assert test_generator.fingerprint(req, {}, {}, {}) == test_generator.fingerprint(req)
    assert test_generator._scenarios_text(req, {}) == ""


def test_ts09_cenarios_aprovados_entram_no_pedido(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _prepare_cycle(app_python)
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    propose(project, doc, analysis, fake_llm({"especificar_testes": _ia_handler}))
    approve(project, doc, ["CA-001"], "Ana", None)
    prompts: list[str] = []
    llm = fake_llm({"analise_semantica": {"findings": []}, "gerar_testes": _gen_handler(prompts)})
    run_cycle(build_context(app_python, "ciclo", llm=llm))
    rf1 = next(p for p in prompts if '"RF-001"' in p)
    rf2 = next(p for p in prompts if '"RF-002"' in p)
    assert "Test Specification aprovada por pessoa" in rf1
    assert "CEN-CA-001-01" in rf1
    assert "Test Specification aprovada" not in rf2  # CA-003/004 sem aprovação


def test_ts10_trava_retem_criterio_sem_aprovacao(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _prepare_cycle(app_python)
    cfg_path = app_python / "sdqe.json"
    cfg = json.loads(cfg_path.read_text("utf-8"))
    cfg["test_spec"] = {"exigir_aprovacao": True}
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    propose(project, doc, analysis, None)
    approve(project, doc, ["CA-001", "CA-002"], "Ana", None)
    prompts: list[str] = []
    llm = fake_llm({"analise_semantica": {"findings": []}, "gerar_testes": _gen_handler(prompts)})
    ctx = build_context(app_python, "ciclo", llm=llm)
    run_cycle(ctx)
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    assert gen.awaiting_test_spec == ["CA-003", "CA-004"]
    assert not any('"RF-002"' in p for p in prompts)
    cov = json.loads((ctx.run_dir / "coverage.json").read_text("utf-8"))
    status = {c["criterion_id"]: c["status"] for r in cov["requirements"] for c in r["criteria"]}
    assert status["CA-003"] != "coberto"
    assert status["CA-004"] != "coberto"
    assert status["CA-001"] == "coberto"


# ------------------------------------------------------------------ TS-CA-11, 12


def test_ts12_sem_execucao_avisa_e_nao_inventa(app_python: Path) -> None:
    project = Project.load(app_python)
    rep = recommend(project, read_spec(project).document)
    assert any("Nenhuma cobertura foi presumida" in n for n in rep.notes)
    assert {i.kind for i in rep.items} == {"lacuna"}  # só "sem Test Spec"
    assert {i.code for i in rep.items} == {"sem_test_spec"}


def test_ts11_quatro_listas(app_python: Path, fake_llm, capsys) -> None:  # type: ignore[no-untyped-def]
    _prepare_cycle(app_python)
    llm = fake_llm(
        {
            "analise_semantica": {
                "findings": [
                    {
                        "category": "detalhe_em_aberto",
                        "requirement_id": "RF-002",
                        "criterion_id": "CA-003",
                        "message": "moeda não informada",
                    }
                ]
            },
            "gerar_testes": _gen_handler([]),
        }
    )
    run_cycle(build_context(app_python, "ciclo", llm=llm))
    project, doc, analysis = _ctx(app_python)

    def handler(prompt: str) -> dict[str, Any]:
        data = _ia_handler(prompt)
        for c in data["criteria"]:
            if c["criterion_id"] == "CA-004":
                c["scenarios"].append(
                    _scenario(
                        title="explorar cadastro",
                        behavior="caminho_alternativo",
                        strategy="exploratorio",
                        quote="cliente não cadastrado",
                    )
                )
                c["scenarios"].append(
                    _scenario(
                        title="conferir com cliente real",
                        behavior="regra_de_negocio",
                        strategy="manual",
                        quote="o frete é cobrado",
                    )
                )
        return data

    propose(project, doc, analysis, fake_llm({"especificar_testes": handler}))
    capsys.readouterr()
    assert main(["--projeto", str(app_python), "recomendar"]) == 0
    out = capsys.readouterr().out
    assert "Recomendações (sem IA" in out
    rep = recommend(project, doc)
    kinds = {i.kind for i in rep.items}
    assert kinds == {"lacuna", "manual", "exploratorio", "e2e"}
    codes = {(i.code, i.criterion_id) for i in rep.items}
    assert ("sugestao_e2e", "CA-001") in codes
    assert ("cenario_exploratorio", "CA-004") in codes
    assert ("cenario_manual", "CA-004") in codes
    assert ("detalhe_em_aberto", "CA-003") in codes
    assert ("test_spec_pendente", "CA-001") in codes
    assert ("so_teste_experimental", "CA-001") in codes
    assert any(i.code == "comportamento_ausente" for i in rep.items)
    md = render_markdown(rep)
    assert "## Sugestões de automação E2E / API" in md
    assert list((app_python / ".sdqe" / "runs").glob("*/RECOMENDACOES.md"))


# ------------------------------------------------------------------ schemas


@pytest.mark.parametrize(
    "name", ["test-spec", "test-spec-approvals", "test-spec-run", "recommendations"]
)
def test_schemas_publicados(name: str) -> None:
    import importlib.util

    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "exportar_schemas", root / "scripts" / "exportar_schemas.py"
    )
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    published = json.loads((root / "docs" / "schemas" / f"{name}.v1.schema.json").read_text())
    assert published == mod.schema_for(name), "rode scripts/exportar_schemas.py"


# ------------------------------------------------------------------ achados do teste com IA real


def test_sem_mudanca_nao_regrava_o_arquivo_versionado(app_python: Path) -> None:
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    propose(project, doc, analysis, None)
    path = app_python / "sdqe-test-spec.json"
    before = path.read_bytes()
    propose(project, doc, analysis, None)
    assert path.read_bytes() == before


def test_criterio_bloqueado_aparece_nas_recomendacoes(app_python: Path) -> None:
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(
        spec.read_text("utf-8")
        + "\n## RF-009 — Sem critérios\n\n### Descrição\nAlgo.\n\n### Critérios de aceite\n"
        + "- CA-009: [não aplicável] reservado\n",
        encoding="utf-8",
    )
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    blocked = analysis.model_copy(update={"blocked_criteria": ["CA-002"]})
    run = app_python / ".sdqe" / "runs" / "99991231T000000Z-ffffff"
    run.mkdir(parents=True)
    (run / "analysis.json").write_text(blocked.model_dump_json(), encoding="utf-8")
    rep = recommend(project, doc)
    assert ("bloqueado_critical", "CA-002") in {(i.code, i.criterion_id) for i in rep.items}
    assert ("sem_test_spec", "CA-002") not in {(i.code, i.criterion_id) for i in rep.items}


def test_prompt_proibe_fluxo_inventado(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _analyze(app_python)
    project, doc, analysis = _ctx(app_python)
    llm = fake_llm({"especificar_testes": _ia_handler})
    propose(project, doc, analysis, llm)
    prompt = llm.prompts[0][1]
    assert "Não crie fluxo de" in prompt
    assert "prefira o mais baixo" in prompt
    assert load(project).prompt_version == "test-spec-2"
