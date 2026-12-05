"""REQ-06..09 no ciclo: obrigações no analysis.json, bloqueio por obrigação e mensagens.

IA SIMULADA (FakeLLM): prova as regras do SDQE, não a qualidade da decomposição de um modelo.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from sdqe.agents.test_generator import generation_restrictions, validated_requirement
from sdqe.contracts import AnalysisReport
from sdqe.llm.claude_cli import LLMError
from sdqe.pipeline import build_context, run_cycle, summarize
from sdqe.spec.parser import parse_file

CA001_OLD = (
    "- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada."
)
CA001_NEW = (
    "- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada "
    "e o aviso deve ser adequado."
)


def _review(prompt: str) -> dict[str, object]:
    spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
    criteria = []
    for r in spec:
        for c in r["criterios"]:
            check: dict[str, object] = {
                "criterion_id": c["id"],
                "result_excerpt": c["texto"],
                "undefined_terms": [],
                "contradicts": [],
            }
            if c["id"] == "CA-001":
                check["result_excerpt"] = "a reserva deve ser recusada"
                check["undefined_terms"] = [
                    {"term": "adequado", "why": "a spec não diz o que é um aviso adequado"}
                ]
                check["obligations"] = [
                    {"excerpt": "a reserva deve ser recusada", "testability": "total"},
                    {
                        "excerpt": "o aviso deve ser adequado",
                        "testability": "indeterminada",
                        "missing_info": ["o que torna o aviso adequado"],
                    },
                ]
            criteria.append(check)
    return {"criteria": criteria, "findings": []}


def _run(root: Path, fake_llm):  # type: ignore[no-untyped-def]
    spec = root / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8").replace(CA001_OLD, CA001_NEW), "utf-8")
    ctx = build_context(root, "analisar", llm=fake_llm({"analise_semantica": _review}))
    manifest = run_cycle(ctx, generate=False, execute=False)
    analysis = ctx.reports["analysis"]
    assert isinstance(analysis, AnalysisReport)
    return ctx, manifest, analysis, parse_file(spec).document


def test_obrigacoes_no_relatorio(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _, _, a, _ = _run(app_python, fake_llm)
    ca001 = [o for o in a.obligations if o.criterion_id == "CA-001"]
    assert [o.decision for o in ca001] == ["liberado", "bloqueado"]
    assert ca001[0].condition_excerpt == "Ao reservar 6 unidades de um item com 5 em estoque"
    decisao = next(c for c in a.criterion_decisions if c.criterion_id == "CA-001")
    assert decisao.decision == "liberado_parcialmente"
    assert a.partially_released_criteria == ["CA-001"]
    assert a.decision_rules_version
    # Os demais critérios, sem decomposição, seguem como na 0.1.3.
    assert {c.criterion_id: c.decision for c in a.criterion_decisions} == {
        "CA-001": "liberado_parcialmente",
        "CA-002": "liberado",
        "CA-003": "liberado",
        "CA-004": "liberado",
    }


def test_geracao_so_de_obrigacoes_liberadas(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    """M5: o critério parcial segue para a geração, com a obrigação retida fora dela."""
    _, _, a, doc = _run(app_python, fake_llm)
    rf001 = doc.requirement("RF-001")
    assert rf001 is not None
    allowed = validated_requirement(rf001, a)
    assert allowed is not None
    assert [c.id for c in allowed.criteria] == ["CA-001", "CA-002"]
    assert "CA-001" not in a.blocked_criteria
    restricted = generation_restrictions(a)
    assert restricted == {
        "CA-001": {
            "testar_somente": ["a reserva deve ser recusada"],
            "nao_testar": ["o aviso deve ser adequado"],
        }
    }


def test_geracao_parcial_recebe_so_obrigacoes_liberadas(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8").replace(CA001_OLD, CA001_NEW), "utf-8")

    def gen(prompt: str) -> object:
        raise LLMError("sem_roteiro", "só o prompt interessa")

    shutil.rmtree(app_python / "tests" / "sdqe", ignore_errors=True)  # testes escritos por pessoa
    llm = fake_llm({"analise_semantica": _review, "gerar_testes": gen})
    ctx = build_context(app_python, "ciclo", llm=llm)
    run_cycle(ctx, generate=True, execute=False)
    prompts = {t: p for t, p in llm.prompts if t.startswith("gerar_testes")}
    rf001 = prompts["gerar_testes:RF-001"]
    assert '"testar_somente"' in rf001
    assert '"nao_testar"' in rf001
    assert "o aviso deve ser adequado" in rf001.split('"nao_testar"', 1)[1]


def test_console_diz_a_situacao_real(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    ctx, manifest, _, _ = _run(app_python, fake_llm)
    text = summarize(ctx, manifest)
    assert "liberados só em parte: CA-001" in text
    assert "(os demais seguem)" in text
