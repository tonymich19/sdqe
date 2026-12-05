#!/usr/bin/env python3
"""Roda o Golden v2 (só desenvolvimento, por padrão) e grava o detalhe de cada caso.

Uma análise por caso (a mesma do ``sdqe golden``), sem chamada extra à IA. Além do relatório
do runner, grava por caso: obrigações (trecho, decisão, testabilidade, motivos), decisões por
critério, alertas (código, severidade, termo) e problemas semânticos. Grava também o custo, os
tokens e o modelo efetivo de cada chamada à IA. Não faz parte do pacote distribuído.

Uso: python scripts/golden_v2_detalhado.py --executavel <claude.exe> --saida <pasta>
     [--arquivo golden/semantica-v2.json] [--incluir-reservada]
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from sdqe import golden_v2
from sdqe.contracts import AnalysisReport
from sdqe.llm.claude_cli import ClaudeCLI
from sdqe.semantica import DECISION_RULES_VERSION


def _detail(report: AnalysisReport | None) -> dict[str, Any]:
    if report is None:
        return {"analise": None}
    return {
        "semantic_review": report.semantic_review,
        "criterios": [c.model_dump(mode="json") for c in report.criterion_decisions],
        "obrigacoes": [
            {
                "criterio": o.criterion_id,
                "trecho": o.excerpt,
                "decisao": o.decision,
                "testabilidade": o.testability,
                "viabilidade": o.feasibility,
                "motivos": o.reasons,
                "informacao_ausente": o.missing_info,
                "depende_de": [d.model_dump() for d in o.depends_on],
            }
            for o in report.obligations
        ],
        "alertas": [
            {
                "codigo": a.code,
                "severidade": a.severity.value,
                "criterio": a.location.criterion_id,
                "termo": a.term,
                "mensagem": a.message,
            }
            for a in report.alerts
        ],
        "problemas": [p.model_dump(mode="json") for p in report.semantic_problems],
        "erros": [e.model_dump(mode="json") for e in report.errors],
        "perdas_de_conversao": (
            [p.model_dump(mode="json") for p in report.intake.suspected_losses]
            if report.intake
            else []
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arquivo", type=Path, default=Path("golden/semantica-v2.json"))
    ap.add_argument("--executavel", required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--incluir-reservada", action="store_true")
    args = ap.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)

    llm = ClaudeCLI(executable=args.executavel)
    captured: dict[str, AnalysisReport | None] = {}
    original = golden_v2._analyze
    current: list[str] = []

    def analyze(case: golden_v2.Case, model: Any) -> AnalysisReport | None:
        report = original(case, model)
        captured[case.id] = report
        current.append(case.id)
        return report

    golden_v2._analyze = analyze  # type: ignore[assignment]
    gf = golden_v2.load(args.arquivo)
    report = golden_v2.run(gf, llm, include_held_out=args.incluir_reservada)
    (args.saida / "golden-v2-relatorio.json").write_text(
        report.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    detail = {
        "arquivo_sha256": hashlib.sha256(args.arquivo.read_bytes()).hexdigest(),
        "decision_rules_version": DECISION_RULES_VERSION,
        "versoes_dos_casos": {c.id: c.version for c in gf.cases},
        "casos": {cid: _detail(rep) for cid, rep in captured.items()},
        "chamadas": [
            {
                "tarefa": c.task,
                "ok": c.ok,
                "erro": c.error_code,
                "duracao_s": round(c.duration_s, 2),
                "custo_usd": c.cost_usd,
                "modelo": c.model_init,
                "isolamento": c.isolation,
                "tokens": {
                    m: {"entrada": u.input_tokens, "saida": u.output_tokens}
                    for m, u in c.models.items()
                },
            }
            for c in llm.calls
        ],
    }
    (args.saida / "golden-v2-detalhe.json").write_text(
        json.dumps(detail, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(golden_v2.summarize(report))
    cost = [c.cost_usd for c in llm.calls if c.cost_usd is not None]
    print(
        f"Chamadas: {len(llm.calls)}; custo informado: US$ {sum(cost):.4f} ({len(cost)} com custo)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
