"""Executor do benchmark A/B/C (BENCHMARK-PROTOCOL.md em docs/experimentos/semantica-opcional/).

Cenários:
    A  baseline: ``sdqe ciclo --mutacao`` (fluxo completo, com análise semântica)
    B  ``sdqe ciclo --sem-analise-semantica --mutacao`` (IA só na geração de testes)
    C  ``sdqe ciclo --sem-ia --mutacao`` (determinístico; referência de custo e capacidade)

Depois do ciclo, em todos: ``qualificar --repeticoes 3``, ``mutar-spec --sem-ia`` e
``indicadores``. Com ``--mutar-spec-ia``, A e B rodam ``mutar-spec`` com IA (pago).

POR PADRÃO NÃO CHAMA A IA: A e B só rodam com ``--executar`` (autorização humana registrada no
protocolo, seção 9). Cada execução usa uma cópia própria do projeto no estado inicial S0:
nenhum artefato de um cenário chega a outro.

Uso:
    python -m benchmark.semantica_opcional.bench rodar --saida <pasta> --projetos demo-py \
        --cenarios C --repeticoes 1 [--externos <clones>] [--materiais <pasta>] \
        [--executavel <claude>] [--modelo opus] [--python <python do invoice>] [--executar]
    python -m benchmark.semantica_opcional.bench coletar --saida <pasta>
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from benchmark.semantica_opcional import metricas
from benchmark.semantica_opcional.projetos import PROJETOS, preparar

CICLO = {
    "A": ["ciclo", "--mutacao"],
    "B": ["ciclo", "--sem-analise-semantica", "--mutacao"],
    "C": ["ciclo", "--sem-ia", "--mutacao"],
}
PAGOS = {"A", "B"}


def _sdqe(projeto: Path, args: list[str], log: Path, timeout: int) -> dict[str, Any]:
    cmd = [sys.executable, "-m", "sdqe.cli", "--projeto", str(projeto), *args]
    t0 = time.monotonic()
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", timeout=timeout, check=False
        )
        code, out = r.returncode, r.stdout + ("\n[stderr]\n" + r.stderr if r.stderr else "")
    except subprocess.TimeoutExpired as exc:
        code, out = -1, f"timeout após {timeout}s: {exc}"
    dur = round(time.monotonic() - t0, 3)
    log.write_text(f"$ sdqe {' '.join(args)}\n{out}", encoding="utf-8")
    return {"args": args, "exit_code": code, "duracao_s": dur, "log": log.name}


def rodar(a: argparse.Namespace) -> int:
    saida: Path = a.saida.resolve()
    saida.mkdir(parents=True, exist_ok=True)
    pedidos_pagos = [c for c in a.cenarios if c in PAGOS]
    if pedidos_pagos and not a.executar:
        print(
            f"Cenários {', '.join(pedidos_pagos)} chamam a IA (pagos): nada roda sem --executar. "
            "Veja a estimativa em COST-BENEFIT-ANALYSIS.md."
        )
        a.cenarios = [c for c in a.cenarios if c not in PAGOS]
    llm: dict[str, Any] = {}
    if a.executavel:
        llm["executable"] = a.executavel
    if a.modelo:
        llm["model"] = a.modelo
    for pid in a.projetos:
        p = PROJETOS[pid]
        for rep in range(1, a.repeticoes + 1):
            for cen in a.cenarios:
                gasto = custo_acumulado(saida)
                if cen in PAGOS and a.teto_usd is not None and gasto + a.margem_usd > a.teto_usd:
                    print(
                        f"PARADA: custo acumulado US$ {gasto:.2f} + margem US$ {a.margem_usd:.2f} "
                        f"passa do teto US$ {a.teto_usd:.2f}; {pid} {cen}-r{rep} não rodou."
                    )
                    return 3
                base = saida / pid / f"{cen}-r{rep}"
                proj = preparar(
                    p,
                    base / "projeto",
                    externos=a.externos,
                    materiais=a.materiais,
                    llm=llm,
                    cenario=cen,
                )
                if a.python and p.config.get("adapter") == "python-pytest":
                    cfg = json.loads((proj / "sdqe.json").read_text("utf-8"))
                    cfg["executable"] = a.python
                    (proj / "sdqe.json").write_text(json.dumps(cfg, indent=2), "utf-8")
                passos = [CICLO[cen], ["qualificar", "--repeticoes", "3"]]
                spec_ia = a.mutar_spec_ia and cen in PAGOS
                passos.append(["mutar-spec"] if spec_ia else ["mutar-spec", "--sem-ia"])
                passos.append(["indicadores"])
                inicio = datetime.now(UTC).isoformat()
                regs = [
                    _sdqe(proj, args, base / f"saida-{i}-{args[0]}.txt", a.timeout)
                    for i, args in enumerate(passos, 1)
                ]
                (base / "execucao.json").write_text(
                    json.dumps(
                        {
                            "projeto": pid,
                            "cenario": cen,
                            "repeticao": rep,
                            "inicio": inicio,
                            "fim": datetime.now(UTC).isoformat(),
                            "commit_projeto": p.commit or _git_head(_origem(p, a.externos)),
                            "llm": llm,
                            "sdqe_commit": _git_head(),
                            "passos": regs,
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                resumo = ", ".join(
                    f"{r['args'][0]}={r['exit_code']} ({r['duracao_s']}s)" for r in regs
                )
                print(f"{pid} {cen}-r{rep}: {resumo}")
    return 0


def custo_acumulado(saida: Path) -> float:
    """Soma o custo registrado nos manifests de todas as execuções já gravadas em ``saida``."""
    total = 0.0
    for m in saida.glob("*/*-r*/projeto/.sdqe/runs/*/manifest.json"):
        try:
            llm = json.loads(m.read_text(encoding="utf-8")).get("llm") or {}
        except (OSError, ValueError):
            continue
        total += float(llm.get("cost_usd") or 0.0)
    return total


def _origem(p: Any, externos: Path | None) -> Path | None:
    return (externos / p.caminho) if p.origem == "clone" and externos else None


def _git_head(onde: Path | None = None) -> str | None:
    if onde is not None and not onde.is_dir():
        return None
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
            cwd=onde or Path(__file__).parent,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def coletar(a: argparse.Namespace) -> int:
    saida: Path = a.saida.resolve()
    linhas = [
        metricas.coletar_execucao(d)
        for d in sorted(saida.glob("*/*-r*"))
        if (d / "execucao.json").is_file()
    ]
    (saida / "resultados.json").write_text(
        json.dumps(linhas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    planas = [metricas.achatar(x) for x in linhas]
    campos = sorted({k for x in planas for k in x}, key=metricas.ordem_coluna)
    with (saida / "resultados.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(planas)
    agg = metricas.agregar(linhas)
    (saida / "agregado.json").write_text(
        json.dumps(agg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    adj = metricas.folha_adjudicacao(linhas)
    with (saida / "adjudicacao.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(adj[0]) if adj else ["vazio"])
        w.writeheader()
        w.writerows(adj)
    print(f"{len(linhas)} execuções coletadas em {saida}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="bench-semantica-opcional")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rodar")
    r.add_argument("--saida", type=Path, required=True)
    r.add_argument("--projetos", nargs="+", choices=sorted(PROJETOS), required=True)
    r.add_argument("--cenarios", nargs="+", choices=["A", "B", "C"], default=["A", "B", "C"])
    r.add_argument("--repeticoes", type=int, default=1)
    r.add_argument("--externos", type=Path)
    r.add_argument("--materiais", type=Path)
    r.add_argument("--executavel", help="Claude CLI (no Windows: claude.exe do prefixo cli336)")
    r.add_argument("--modelo", default="opus", help="mesmo modelo em A e B")
    r.add_argument("--python", help="intérprete com as dependências do Invoice")
    r.add_argument("--timeout", type=int, default=3600)
    r.add_argument("--mutar-spec-ia", action="store_true")
    r.add_argument("--executar", action="store_true", help="autoriza as chamadas pagas")
    r.add_argument("--teto-usd", type=float, help="para antes de passar do teto autorizado")
    r.add_argument(
        "--margem-usd", type=float, default=2.5, help="custo reservado para a próxima execução"
    )
    c = sub.add_parser("coletar")
    c.add_argument("--saida", type=Path, required=True)
    a = ap.parse_args(argv)
    os.environ.setdefault("PYTHONUTF8", "1")
    return rodar(a) if a.cmd == "rodar" else coletar(a)


if __name__ == "__main__":
    raise SystemExit(main())
