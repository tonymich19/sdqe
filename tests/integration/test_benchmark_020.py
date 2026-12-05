"""REQ-19 (AC-170..172): métricas do benchmark por obrigação, com numerador e denominador.

IA SIMULADA (FakeLLM): prova as contas do benchmark, não a estabilidade de um modelo real.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

from sdqe import benchmark
from sdqe.project import Project

OLD = "- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada."
NEW = OLD[:-1] + " e o aviso deve ser adequado."


def _alternating() -> object:
    """Pares: o aviso fica indeterminado (bloqueado). Ímpares: a IA não vê o termo vago."""
    lock = threading.Lock()
    count = {"n": 0}

    def handler(prompt: str) -> dict[str, object]:
        with lock:
            n = count["n"]
            count["n"] += 1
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
                    chk["obligations"] = [
                        {"excerpt": "a reserva deve ser recusada", "testability": "total"},
                        {"excerpt": "o aviso deve ser adequado", "testability": "indeterminada"},
                    ]
                    if n % 2 == 0:
                        chk["undefined_terms"] = [{"term": "adequado", "why": "não definido"}]
                    else:
                        # Execução que não vê o termo vago: o aviso sai liberado (oscilação).
                        chk["obligations"][1]["testability"] = "total"  # type: ignore[index]
                out.append(chk)
        return {"criteria": out, "findings": []}

    return handler


def _run(app_python: Path, fake_llm, runs: int = 4) -> benchmark.BenchmarkReport:  # type: ignore[no-untyped-def]
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8").replace(OLD, NEW), "utf-8")
    llm = fake_llm({"analise_semantica": _alternating()})
    return benchmark.run_benchmark(Project.load(app_python), runs=runs, parallel=1, llm=llm)


def test_metricas_com_denominadores(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    rep = _run(app_python, fake_llm)
    m = rep.metrics_020
    for name in ("concordancia_obrigacoes", "pendentes_revisao", "redundancia", "jaccard_causas"):
        assert m[name].denominator is not None, name
        assert m[name].numerator is not None, name
    conc = m["concordancia_obrigacoes"]
    # 4 execuções -> 6 pares por obrigação; o aviso alterna (2x2): 2 pares iguais de 6.
    assert conc.denominator >= 6
    assert conc.numerator < conc.denominator
    # Métricas que precisam de referência por obrigação ficam não medidas, com o motivo.
    for name in ("liberacoes_indevidas", "bloqueios_indevidos", "precisao_por_causa", "recall"):
        assert m[name].value is None, name
        assert "referência" in m[name].note, name
    text = benchmark.summarize(rep)
    assert "concordancia_obrigacoes" in text
    assert f"{conc.numerator}/{conc.denominator}" in text


def test_proporcao_pendente(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    rep = _run(app_python, fake_llm, runs=2)
    pend = rep.metrics_020["pendentes_revisao"]
    total = sum(o.obligations_total for o in rep.runs if o.ok)
    assert pend.denominator == total
    assert pend.numerator == sum(o.pending_review for o in rep.runs if o.ok)


def test_conversao_separada(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    spec = app_python / "spec" / "requisitos.md"
    # Cita uma tabela que não veio na conversão: sinal de perda, contado à parte.
    spec.write_text(spec.read_text("utf-8") + "\nOs limites seguem a tabela abaixo.\n", "utf-8")
    rep = _run(app_python, fake_llm, runs=2)
    conv = rep.metrics_020["problemas_de_conversao"]
    assert conv.numerator is not None
    assert conv.numerator >= 1
    assert "não entram como defeito" in conv.note
