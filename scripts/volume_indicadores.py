"""Teste de volume do documento indicators 1.1 (M4.0, RF-018, CA-146).

Monta, numa pasta temporária, execuções sintéticas de um projeto grande (2.000 critérios, 300
alertas, 5.000 testes, 3.000 mutantes de código e 500 de spec, com textos de tamanho realista),
calcula o documento, roda o ``--verificar`` e imprime bytes, tempos, pico de memória e CPU.

Uso: python scripts/volume_indicadores.py [--escala 1.0] [--json] [--saida arquivo.json]
"""

from __future__ import annotations

import argparse
import json
import platform
import resource
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "unit"))

from indicadores_base import (  # noqa: E402
    TEST_FILES,
    Runs,
    alert,
    analysis,
    coverage,
    crit,
    execution,
    files_inputs,
    human_records,
    link,
    mutation,
    review,
    spec_mutation,
    tresult,
)

from sdqe.indicadores import calcular, canonical_json, verificar  # noqa: E402

LIMITE = 20 * 1024 * 1024
TEXTO = "Dado um pedido com itens em estoque e cliente cadastrado, quando o pedido é confirmado, "
ERRO = "AssertionError: esperado 100, obtido 99 " + "(traceback) " * 30


def _cpu() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def montar(root: Path, escala: float) -> None:
    n = lambda x: max(1, int(x * escala))  # noqa: E731
    n_crit, n_alert, n_test, n_mut, n_spec = n(2000), n(300), n(5000), n(3000), n(500)
    ids = [f"CA-{i:04d}" for i in range(n_crit)]
    per = max(1, n_test // n_crit)
    crits = []
    results = []
    for k, cid in enumerate(ids):
        outs = ["falhou" if (k * per + j) % 50 == 0 else "passou" for j in range(per)]
        c = crit(cid, origin="oficial" if k % 3 else "experimental", outcomes=outs)
        c["text"] = TEXTO + f"então o critério {cid} vale. " * 3
        for t in c["tests"]:
            t["duration_s"] = 0.01
            if t["outcome"] == "falhou":
                t["message"] = ERRO
        crits.append(c)
        results += c["tests"]
    extra = n_test - len(results)
    results += [
        {**tresult(f"EXTRA::t{i}", crit=[]), "duration_s": 0.0} for i in range(max(0, extra))
    ]
    alerts = []
    for i in range(n_alert):
        a = alert(["Critical", "Warning", "Info"][i % 3], ids[i % n_crit], line=i + 1)
        a["id"] = f"AL-{i:04d}"
        a.update(
            message="Termo sem definição objetiva: " + TEXTO,
            suggestion="Defina o termo.",
            term="razoável",
        )
        alerts.append(a)
    failing = [c for c in crits if any(t["outcome"] == "falhou" for t in c["tests"])]
    reviews = [
        review(
            c["criterion_id"],
            next(t["test_id"] for t in c["tests"] if t["outcome"] == "falhou"),
            "teste",
        )
        for c in failing[: len(failing) // 2]
    ]
    links = [link(c["tests"][0]["test_id"], c["criterion_id"]) for c in crits[:300] if c["tests"]]
    ref = files_inputs()
    runs = Runs(root)
    arts = {"analysis": analysis(ids, alerts=alerts, blocked=ids[:20])}
    runs.run(
        "ciclo",
        {
            **arts,
            "execution": execution(results),
            "coverage": coverage(crits),
            "registros_humanos": human_records(reviews, links),
        },
        inputs=ref,
        test_files=TEST_FILES,
    )
    m = mutation(["Killed" if i % 4 else "Survived" for i in range(n_mut)])
    for i, mu in enumerate(m["mutants"]):
        mu["file"] = f"app/modulo_{i % 40}.py"
        mu["original"] = "if quantidade > estoque_disponivel:"
        mu["replacement"] = "if quantidade >= estoque_disponivel:"
    runs.run("mutar", {"mutation": m}, inputs=ref)
    sm = spec_mutation(["Killed" if i % 3 else "Survived" for i in range(n_spec)])
    for mu in sm["mutants"]:
        mu["mutant"]["original_text"] = TEXTO
    runs.run("mutar-spec", {"spec_mutation": sm}, inputs=ref)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--escala", type=float, default=1.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--saida", type=Path, help="grava o documento gerado (M4.1, CA-078)")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        montar(root, args.escala)
        t0 = time.perf_counter()
        doc = calcular(root, reference=files_inputs())
        text = canonical_json(doc)
        t1 = time.perf_counter()
        data = json.loads(text)
        violations = verificar(data, root)
        t2 = time.perf_counter()
    if args.saida:
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(text, encoding="utf-8")
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    out = {
        "escala": args.escala,
        "bytes": len(text.encode("utf-8")),
        "limite_bytes": LIMITE,
        "dentro_do_limite": len(text.encode("utf-8")) <= LIMITE,
        "itens": sum(len(i["items"]) for i in data["indicators"].values()),
        "evidencias": len(data["evidence"]),
        "geracao_s": round(t1 - t0, 2),
        "verificacao_s": round(t2 - t1, 2),
        "pico_memoria_mb": round(peak_mb, 1),
        "violacoes": [v.line() for v in violations][:5],
        "cpu": _cpu(),
        "python": platform.python_version(),
    }
    print(json.dumps(out, ensure_ascii=False, indent=None if args.json else 2))
    return 0 if out["dentro_do_limite"] and not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
