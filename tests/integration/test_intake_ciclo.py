"""REQ-03/REQ-04/REQ-05 no ciclo: tipo do documento, fontes e perda de conversão no relatório.

AC-012, AC-013, AC-014 e o registro de fontes no ``analysis.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sdqe.contracts import AnalysisReport
from sdqe.pipeline import build_context, run_cycle
from sdqe.project import ConfigError, Project

CHECKLIST = "# Deploy\n\n- [ ] revisar o changelog\n- [ ] conferir o backup de forma adequada\n"
HIBRIDO = (
    "# História\n\nComo cliente, quero reservar estoque, para garantir a compra.\n\n"
    "## RF-001 — Reserva\n\n### Descrição\nReserva limitada.\n\n### Critérios de aceite\n"
    "- CA-001: Ao reservar 6 unidades com 5 em estoque, a reserva deve ser recusada.\n\n"
    "## Release\n- [ ] atualizar o manual\n- [ ] avisar o time\n"
)


def _config(root: Path, **extra: object) -> None:
    path = root / "sdqe.json"
    cfg = json.loads(path.read_text("utf-8"))
    cfg.update(extra)
    path.write_text(json.dumps(cfg), "utf-8")


def _analysis(root: Path, fake_llm, handlers: dict[str, object] | None = None) -> AnalysisReport:  # type: ignore[no-untyped-def]
    llm = fake_llm(handlers or {})
    ctx = build_context(root, "analisar", llm=llm)
    run_cycle(ctx, generate=False, execute=False)
    report = ctx.reports.get("analysis")
    assert isinstance(report, AnalysisReport)
    return report


def test_documento_desconhecido_nao_e_liberado(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _config(app_python, document_type="unknown")
    llm = fake_llm({})
    ctx = build_context(app_python, "analisar", llm=llm)
    run_cycle(ctx, generate=False, execute=False)
    a = ctx.reports["analysis"]
    assert isinstance(a, AnalysisReport)
    assert a.intake is not None
    assert a.intake.effective_type == "unknown"
    assert a.intake.declared_type == "unknown"
    assert a.intake.suggested_type == "functional_spec"
    assert set(a.blocked_criteria) == set(a.criteria_found)  # nada liberado
    assert set(a.blocked_requirements) == set(a.requirements_found)
    assert any(al.code == "TIPO_FORA_DO_ESCOPO" for al in a.alerts)
    assert llm.prompts == []  # nenhum dado enviado à IA para um tipo fora do escopo
    assert a.schema_version == "1.3"


def test_checklist_nao_recebe_alertas_funcionais(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    (app_python / "spec" / "requisitos.md").write_text(CHECKLIST, "utf-8")
    a = _analysis(app_python, fake_llm)
    assert a.intake is not None
    assert a.intake.effective_type == "process_checklist"
    assert a.intake.functional_checks is False
    # Só o aviso de tipo; nenhuma cascata de alertas estruturais de RF/CA.
    assert [al.code for al in a.alerts] == ["TIPO_FORA_DO_ESCOPO"]
    assert a.semantic_review == "nao_executada"


def test_hibrido_preserva_secoes_funcionais(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    (app_python / "spec" / "requisitos.md").write_text(HIBRIDO, "utf-8")
    a = _analysis(app_python, fake_llm, {"analise_semantica": {"findings": []}})
    assert a.intake is not None
    assert a.intake.effective_type == "hybrid"
    assert a.criteria_found == ["CA-001"]
    assert a.blocked_criteria == []
    assert a.semantic_review == "executada"


def test_fontes_registradas_no_relatorio(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    (app_python / "spec" / "glossario.md").write_text("Estoque: unidades livres.\n", "utf-8")
    _config(
        app_python,
        sources=[
            {
                "id": "glossario",
                "path": "spec/glossario.md",
                "type": "glossary",
                "purpose": "termos do domínio",
                "authority": "esclarece",
            }
        ],
    )
    a = _analysis(app_python, fake_llm, {"analise_semantica": {"findings": []}})
    assert a.intake is not None
    ids = {s.id: s for s in a.intake.sources}
    assert set(ids) == {"spec", "glossario"}  # a spec do sdqe.json entra sempre
    assert ids["spec"].authority == "define_comportamento"
    assert ids["glossario"].authority == "esclarece"
    assert len(ids["glossario"].sha256) == 64


@pytest.mark.parametrize(
    "source",
    [
        {"id": "x", "path": "https://exemplo.com/g.md", "type": "glossary", "purpose": "p"},
        {"id": "x", "path": "../fora.md", "type": "glossary", "purpose": "p"},
        {
            "id": "x",
            "path": "app",
            "type": "implementation",
            "purpose": "p",
            "authority": "esclarece",
        },
        {"id": "spec", "path": "spec/contexto.md", "type": "glossary", "purpose": "p"},
    ],
)
def test_fonte_invalida_recusada_ao_carregar(app_python: Path, source: dict[str, str]) -> None:
    _config(app_python, sources=[source])
    with pytest.raises(ConfigError):
        Project.load(app_python)


def test_tipo_declarado_invalido_recusado(app_python: Path) -> None:
    _config(app_python, document_type="especificacao")
    with pytest.raises(ConfigError):
        Project.load(app_python)


def test_perda_de_conversao_fica_separada_dos_alertas(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(
        spec.read_text("utf-8").replace(
            "a reserva deve ser recusada", "conforme a tabela acima, a reserva deve ser recusada"
        ),
        "utf-8",
    )
    a = _analysis(app_python, fake_llm, {"analise_semantica": {"findings": []}})
    assert a.intake is not None
    assert [p.reason for p in a.intake.suspected_losses] == [
        "cita uma tabela que não está no documento"
    ]
    assert all(al.code != "conversao_suspeita" for al in a.alerts)


def test_sem_configuracao_nova_o_relatorio_continua_compativel(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    a = _analysis(app_python, fake_llm, {"analise_semantica": {"findings": []}})
    assert a.intake is not None
    assert a.intake.declared_type is None
    assert a.intake.effective_type == "functional_spec"
    old = json.loads(a.model_dump_json(exclude={"intake"}))
    old["schema_version"] = "1.0"
    AnalysisReport.model_validate(old)  # leitor aceita o formato antigo, sem o bloco novo
