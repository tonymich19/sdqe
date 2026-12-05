"""REQ-12.4 / REQ-16 no ciclo: `sdqe decidir` e o reaproveitamento na execução seguinte.

IA SIMULADA (FakeLLM). A decisão é de uma pessoa fictícia registrada pelo comando.
"""

from __future__ import annotations

import json
from pathlib import Path

from sdqe import cli
from sdqe.cli import main
from sdqe.contracts import AnalysisReport
from sdqe.pipeline import build_context, run_cycle

OLD = "- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada."
NEW = OLD[:-1] + " e o aviso deve ser adequado."


def _review(prompt: str) -> dict[str, object]:
    spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
    out = []
    for r in spec:
        for c in r["criterios"]:
            chk: dict[str, object] = {
                "criterion_id": c["id"],
                "result_excerpt": c["texto"],
                "undefined_terms": [],
                "contradicts": [],
            }
            if c["id"] == "CA-001":
                chk["result_excerpt"] = "a reserva deve ser recusada"
                chk["undefined_terms"] = [{"term": "adequado", "why": "não definido"}]
                chk["obligations"] = [
                    {"excerpt": "a reserva deve ser recusada", "testability": "total"},
                    {"excerpt": "o aviso deve ser adequado", "testability": "indeterminada"},
                ]
            out.append(chk)
    return {"criteria": out, "findings": []}


def _analyze(root: Path, fake_llm) -> tuple[AnalysisReport, object]:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": _review})
    ctx = build_context(root, "analisar", llm=llm)
    run_cycle(ctx, generate=False, execute=False)
    a = ctx.reports["analysis"]
    assert isinstance(a, AnalysisReport)
    return a, llm


def test_decisao_humana_reaproveitada_no_ciclo_seguinte(
    app_python: Path, fake_llm, capsys, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    # Human Override (D-HO-03): terminal simulado com a confirmação digitada.
    monkeypatch.setattr(cli, "_terminal_interativo", lambda: True)
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8").replace(OLD, NEW), "utf-8")
    first, _ = _analyze(app_python, fake_llm)
    assert first.reuse_context is not None
    (q,) = [q for q in first.questions if q.criteria == ["CA-001"]]
    aviso = next(o.id for o in first.obligations if "aviso" in o.excerpt)
    args = ["--projeto", str(app_python), "decidir", q.id, "--versao", q.version]
    monkeypatch.setattr("builtins.input", lambda _p="": q.id)
    dec = [*args, "--obrigacao", f"{aviso}=liberado", "--por", "Pessoa Fictícia"]
    assert main([*dec, "--justificativa", "aviso conferido"]) == 0
    assert "registrada" in capsys.readouterr().out
    second, llm = _analyze(app_python, fake_llm)
    crit = next(c for c in second.criterion_decisions if c.criterion_id == "CA-001")
    # "adequado" é juízo de valor: a obrigação liberada pela pessoa continua com testabilidade
    # "impossivel" (RC-03), então o critério não vira "liberado" integral.
    assert crit.decision == "liberado_parcialmente"
    assert crit.decision_origin == "reaproveitada"
    assert "CA-001" not in second.blocked_criteria
    # Decisão de pessoa não volta para o revisor.
    assert not any(t.startswith("revisao_semantica") for t, _ in llm.prompts)
    # Versão errada da pergunta é recusada.
    wrong = [*args[:-1], "outra", "--obrigacao", f"{aviso}=liberado", "--por", "X"]
    assert main([*wrong, "--justificativa", "j"]) != 0
