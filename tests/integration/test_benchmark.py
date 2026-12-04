"""Benchmark de estabilidade com IA simulada: execuções independentes e oscilação visível."""

from __future__ import annotations

import json
import threading
from pathlib import Path

from sdqe import benchmark
from sdqe.cli import main
from sdqe.project import Project
from sdqe.spec.parser import parse_file


def _alternating() -> object:
    """Execuções pares: tudo claro. Ímpares: CA-002 sem resultado verificável."""
    lock = threading.Lock()
    count = {"n": 0}

    def handler(prompt: str) -> dict[str, object]:
        with lock:
            n = count["n"]
            count["n"] += 1
        spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
        crits = [
            {
                "criterion_id": c["id"],
                "result_excerpt": None if (n % 2 and c["id"] == "CA-002") else c["texto"],
                "undefined_terms": [],
                "contradicts": [],
            }
            for r in spec
            for c in r["criterios"]
        ]
        return {"findings": [], "criteria": crits}

    return handler


def test_benchmark_mostra_oscilacao_e_nao_altera_o_projeto(app_python: Path, fake_llm) -> None:
    project = Project.load(app_python)
    llm = fake_llm({"analise_semantica": _alternating()})
    rep = benchmark.run_benchmark(project, runs=4, parallel=2, llm=llm)
    assert len(rep.runs) == 4
    assert all(o.ok for o in rep.runs)
    ca2 = next(c for c in rep.criteria if c.criterion_id == "CA-002")
    assert "bloqueio" in ca2.oscillates
    assert ca2.blocked == {"True": 2, "False": 2}
    ca1 = next(c for c in rep.criteria if c.criterion_id == "CA-001")
    assert ca1.oscillates == []
    assert rep.unauthorized_changes == 0
    assert rep.approvals_unchanged
    assert rep.agreement is None
    assert any("sem referência" in n for n in rep.notes)
    assert any("abaixo das 30" in n for n in rep.notes)
    text = benchmark.summarize(rep)
    assert "CA-002" in text
    assert "4 de 4" in text


def test_benchmark_com_referencia_mede_concordancia_e_revocacao(app_python: Path, fake_llm) -> None:
    project = Project.load(app_python)
    doc = parse_file(project.spec_path).document
    ids = [c.id for _, c in doc.all_criteria()]
    ref = {
        "written_by": "pessoa de teste (fixture)",
        "spec_sha256": doc.sha256,
        "criteria": [
            {"criterion_id": cid, "blocked": cid == "CA-002", "reason": "fixture"} for cid in ids
        ],
    }
    project.state_dir.mkdir(parents=True, exist_ok=True)
    (project.state_dir / benchmark.REFERENCE).write_text(json.dumps(ref), encoding="utf-8")
    llm = fake_llm({"analise_semantica": _alternating()})
    rep = benchmark.run_benchmark(project, runs=2, parallel=1, llm=llm)
    # Execução 0 não bloqueia CA-002 (falso negativo); execução 1 bloqueia (acerto).
    assert rep.critical_recall == 0.5
    assert rep.critical_precision == 1.0
    assert rep.false_negatives == {"CA-002": 1}
    assert rep.agreement == (2 * len(ids) - 1) / (2 * len(ids))


def test_referencia_de_outra_versao_da_spec_nao_e_usada(app_python: Path, fake_llm) -> None:
    project = Project.load(app_python)
    ref = {"written_by": "x", "spec_sha256": "0" * 64, "criteria": []}
    project.state_dir.mkdir(parents=True, exist_ok=True)
    (project.state_dir / benchmark.REFERENCE).write_text(json.dumps(ref), encoding="utf-8")
    rep = benchmark.run_benchmark(
        project, runs=1, llm=fake_llm({"analise_semantica": {"findings": []}})
    )
    assert rep.agreement is None
    assert any("outra versão" in n for n in rep.notes)


def test_falha_da_ia_conta_como_execucao_nao_concluida(app_python: Path, fake_llm) -> None:
    from sdqe.llm.claude_cli import LLMError

    project = Project.load(app_python)
    llm = fake_llm({"analise_semantica": LLMError("cli_saida_nao_json", "lixo")})
    rep = benchmark.run_benchmark(project, runs=2, llm=llm)
    assert not any(o.ok for o in rep.runs)
    assert all(c.blocked == {} for c in rep.criteria)


def test_cli_benchmark_valida_argumentos(app_python: Path, capsys) -> None:
    assert main(["--projeto", str(app_python), "benchmark", "--execucoes", "0"]) == 2


def test_referencia_com_pendente_e_severidade_mede_matriz_e_divergencia(
    app_python: Path,
    fake_llm,  # type: ignore[no-untyped-def]
) -> None:
    """[04/12] Critério pendente fica fora das medidas; sem Critical confirmado, a revocação
    é 'não medida', nunca 100%; divergência de severidade aparece por critério."""
    project = Project.load(app_python)
    doc = parse_file(project.spec_path).document
    ids = [c.id for _, c in doc.all_criteria()]
    entries = [
        {"criterion_id": cid, "blocked": False, "severity": "nenhum", "reason": "fixture"}
        for cid in ids
        if cid != "CA-002"
    ]
    entries.append({"criterion_id": "CA-002", "blocked": None, "status": "pendente", "reason": "p"})
    ref = {
        "written_by": "pessoa de teste (fixture)",
        "review": "revisada e aprovada por humano com assistência de IA",
        "spec_sha256": doc.sha256,
        "criteria": entries,
    }
    project.state_dir.mkdir(parents=True, exist_ok=True)
    (project.state_dir / benchmark.REFERENCE).write_text(json.dumps(ref), encoding="utf-8")
    rep = benchmark.run_benchmark(
        project, runs=2, llm=fake_llm({"analise_semantica": _alternating()})
    )
    assert rep.pending_criteria == ["CA-002"]
    assert rep.confusion == {"TP": 0, "TN": 2 * (len(ids) - 1), "FP": 0, "FN": 0}
    assert rep.critical_recall is None
    assert rep.false_positive_rate == 0.0
    assert any("não medida" in n for n in rep.notes)
    assert "revocação Critical não medido" in benchmark.summarize(rep)
