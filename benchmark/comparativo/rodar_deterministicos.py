"""Roda os participantes determinísticos (sem IA, custo zero) no Golden v2 e pontua.

Participantes: SDQE sem IA (parte determinística do motor atual) e o lint do Spec Auditor.
Só a divisão de desenvolvimento, salvo ``--incluir-reservada`` (proibido antes dos limites da
Fase 8 e da adjudicação; ver BENCHMARK-PROTOCOL.md).

Uso:
    python -m benchmark.comparativo.rodar_deterministicos \
        --externos <pasta de buscar_externos.sh> --saida <pasta>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from benchmark.comparativo import adaptadores, pontuar, referencia

RAIZ = Path(__file__).resolve().parents[2]
GOLDEN = RAIZ / "golden" / "semantica-v2.json"
LINT = "lousy-agents_skills/skills/spec-auditor/scripts/spec_audit_lint.py"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _commit(pasta: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(pasta), "rev-parse", "HEAD"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _participantes() -> dict[str, Any]:
    dados = json.loads((Path(__file__).parent / "participantes.json").read_text("utf-8"))
    return {p["id"]: p for p in dados["participantes"]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--externos", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--incluir-reservada", action="store_true")
    a = ap.parse_args(argv)

    from sdqe import golden_v2  # noqa: PLC0415 - só quando roda

    part = _participantes()
    lint = a.externos / LINT
    commit_lint = _commit(lint.parents[3])
    if commit_lint != part["spec-auditor"]["commit"]:
        raise SystemExit(f"spec-auditor fora do commit fixado: {commit_lint}")

    dados = json.loads(GOLDEN.read_text("utf-8"))
    g2 = golden_v2.load(GOLDEN)
    por_id = {c.id: c for c in g2.cases}
    splits = {"desenvolvimento"} | ({"avaliacao"} if a.incluir_reservada else set())
    casos = [c for c in dados["cases"] if c["split"] in splits]

    a.saida.mkdir(parents=True, exist_ok=True)
    (a.saida / "bruto").mkdir(exist_ok=True)
    linhas: list[dict[str, Any]] = []
    por_participante: dict[str, list[dict[str, Any]]] = {"sdqe-sem-ia": [], "spec-auditor-lint": []}
    tempos: dict[str, float] = {"sdqe-sem-ia": 0.0, "spec-auditor-lint": 0.0}

    for caso in casos:
        ref = referencia.de_caso_golden(caso)
        # SDQE sem IA
        t0 = time.perf_counter()
        rep = golden_v2._analyze(por_id[caso["id"]], None)
        tempos["sdqe-sem-ia"] += time.perf_counter() - t0
        pred_sdqe = adaptadores.de_sdqe(rep) if rep is not None else []
        (a.saida / "bruto" / f"sdqe-sem-ia_{caso['id']}.json").write_text(
            rep.model_dump_json(indent=1) if rep is not None else "null", "utf-8"
        )
        # Spec Auditor lint (arquivo temporário fora do repositório externo)
        with tempfile.TemporaryDirectory(prefix="lint-") as tmp:
            spec = Path(tmp) / "spec.md"
            spec.write_text(caso["input"]["document"], "utf-8")
            t0 = time.perf_counter()
            rc, out, _err = adaptadores.rodar_lint(lint, spec)
            tempos["spec-auditor-lint"] += time.perf_counter() - t0
            out = out.replace(json.dumps(str(spec))[1:-1], "spec.md")  # log sanitizado
        (a.saida / "bruto" / f"spec-auditor-lint_{caso['id']}.json").write_text(out, "utf-8")
        pred_lint = adaptadores.de_lint(json.loads(out)) if rc in (0, 1) else []
        for pid, pred in (("sdqe-sem-ia", pred_sdqe), ("spec-auditor-lint", pred_lint)):
            por_participante[pid].append({"ref": ref, "pred": pred})
            r = pontuar.casar(ref, pred, nivel="estrito")
            linhas.append(
                {
                    "participante": pid,
                    "caso": caso["id"],
                    "categoria_caso": caso["category"],
                    "adjudicado": ref["adjudicado"],
                    "esperados": len(ref["achados"]),
                    "vp": r["vp"],
                    "fp": r["fp"],
                    "fn": r["fn"],
                    "fora_do_escopo": r["fora_do_escopo"],
                    "achados_normalizados": json.dumps(pred, ensure_ascii=False),
                }
            )

    resultado = {
        "execucao": {
            "data_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "sdqe_commit": _commit(RAIZ),
            "golden_sha256": _sha(GOLDEN),
            "golden_versao": dados["dataset_version"],
            "spec_auditor_commit": commit_lint,
            "lint_sha256": _sha(lint),
            "python": platform.python_version(),
            "divisoes": sorted(splits),
            "custo_usd": 0.0,
            "tokens": 0,
        },
        "participantes": {
            pid: {
                "tempo_total_s": round(tempos[pid], 3),
                "tempo_medio_s": round(tempos[pid] / len(casos), 4),
                "estrito": pontuar.agregar(c, nivel="estrito"),
                "grupo": pontuar.agregar(c, nivel="grupo"),
            }
            for pid, c in por_participante.items()
        },
    }
    (a.saida / "resultados.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", "utf-8"
    )
    with (a.saida / "por-caso.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(json.dumps(resultado["execucao"], ensure_ascii=False))
    for pid, r in resultado["participantes"].items():
        ad, td = r["estrito"]["adjudicados"], r["estrito"]["todos_indicativo"]
        print(
            f"{pid}: adjudicados P={ad['precision']} R={ad['recall']} | "
            f"todos P={td['precision']} R={td['recall']} fora_escopo={td['fora_do_escopo']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
