"""M6 (plano de validação, seção 4): roda `sdqe painel` e `--painel` nos cenários de projeto e grava
a evidência em docs/dashboard/m6/evidencias/cenarios.md (e .json).

Cada cenário é montado numa pasta temporária a partir das demos do repositório (reais) ou de uma
alteração declarada delas (sintéticos). Nada é inventado: a tabela traz os comandos, os códigos de
saída e os campos copiados do documento gravado em dados.js.

Uso: python scripts/m6_cenarios.py [--saida docs/dashboard/m6/evidencias]
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEMO_PY = ROOT / "exemplos" / "demo-estoque-python"
DEMO_TS = ROOT / "exemplos" / "demo-estoque-ts"
PREFIXO = "window.SDQE_INDICADORES = Object.freeze("


def sdqe(root: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run(
        [sys.executable, "-m", "sdqe.cli", "--projeto", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return r.returncode, r.stdout + r.stderr


def ler_dados(root: Path) -> dict[str, Any] | None:
    js = root / ".sdqe" / "painel" / "dados.js"
    if not js.is_file():
        return None
    t = js.read_text(encoding="utf-8")
    return json.loads(t[len(PREFIXO) : -3])


def resumo_doc(doc: dict[str, Any] | None) -> dict[str, Any]:
    if doc is None:
        return {}
    inds = doc["indicators"]
    gate = inds["quality_gate"].get("gate")
    return {
        "schema_version": doc["schema_version"],
        "gate": gate["status"] if gate else None,
        "disponibilidade": {k: v["availability"] for k, v in inds.items()},
        "atualidade": {k: v["freshness"] for k, v in inds.items()},
        "change_impact": (doc.get("change_impact") or {}).get("availability"),
    }


def linhas_chave(out: str) -> list[str]:
    chaves = ("Dashboard", "Quality Gate:", "estatico_", "hash_divergente", "documento_", "sem_")
    return [x for x in out.splitlines() if x.startswith(chaves)]


def copia(origem: Path, base: Path, nome: str) -> Path:
    dst = base / nome
    shutil.copytree(origem, dst, ignore=shutil.ignore_patterns(".sdqe", "node_modules"))
    return dst


def cenarios(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def registrar(nome: str, tipo: str, root: Path, passos: list[list[str]], nota: str) -> None:
        execs = []
        for p in passos:
            code, texto = sdqe(root, *p)
            execs.append(
                {"comando": "sdqe " + " ".join(p), "codigo": code, "saida": linhas_chave(texto)}
            )
        out.append(
            {
                "cenario": nome,
                "tipo": tipo,
                "execucoes": execs,
                "documento": resumo_doc(ler_dados(root)),
                "nota": nota,
            }
        )

    r = copia(DEMO_PY, base, "so-spec")
    registrar(
        "Especificação sem código executado",
        "sintético (demo Python só com `analisar`)",
        r,
        [["analisar", "--sem-ia"], ["painel"]],
        "só a análise da spec foi executada",
    )
    r = copia(DEMO_PY, base, "sem-testes")
    for t in (r / "tests").rglob("test_*.py"):
        t.unlink()
    registrar(
        "Código sem testes",
        "sintético (demo Python sem arquivos de teste)",
        r,
        [["ciclo", "--sem-ia", "--painel"]],
        "arquivos tests/**/test_*.py removidos da cópia",
    )
    r = copia(DEMO_PY, base, "completa-py")
    registrar(
        "Execução completa (Python)",
        "real (demo do repositório)",
        r,
        [["ciclo", "--sem-ia"], ["mutar"], ["qualificar"], ["painel"]],
        "ciclo sem IA, mutação de código e qualidade dos testes; o gate reprova pelo estado da demo",
    )
    if DEMO_TS.is_dir() and shutil.which("node"):
        r = copia(DEMO_TS, base, "completa-ts")
        registrar(
            "Execução completa (TypeScript)",
            "real (demo do repositório)",
            r,
            [["ciclo", "--sem-ia", "--painel"]],
            "ciclo sem IA com --painel",
        )
    r = copia(DEMO_PY, base, "incompleta")
    cfg = json.loads((r / "sdqe.json").read_text(encoding="utf-8"))
    cfg["timeout_s"] = 0.01
    (r / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    registrar(
        "Execução incompleta",
        "sintético (timeout de 0,01 s na execução dos testes)",
        r,
        [["ciclo", "--sem-ia", "--painel"]],
        "o código de saída do ciclo continua 2 com --painel",
    )
    r = copia(DEMO_PY, base, "adulterado")
    sdqe(r, "ciclo", "--sem-ia")
    sdqe(r, "indicadores")
    doc = json.loads((r / ".sdqe" / "indicadores" / "indicators.v1.json").read_text("utf-8"))
    art = next(a for a in doc["artifacts"] if a["id"] == doc["evidence"][0]["artifact"])
    alvo = r / art["path"]
    alvo.write_bytes(alvo.read_bytes() + b" ")
    registrar(
        "Dados adulterados",
        "sintético (um byte acrescentado a um artefato citado)",
        r,
        [["painel"]],
        f"artefato alterado: {art['path']}",
    )
    r = copia(DEMO_PY, base, "desatualizado")
    sdqe(r, "ciclo", "--sem-ia")
    spec = r / "spec" / "requisitos.md"
    spec.write_text(spec.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    registrar(
        "Dados desatualizados",
        "sintético (spec alterada depois do ciclo)",
        r,
        [["painel"]],
        "o documento é calculado com a referência atual do projeto",
    )
    return out


def markdown(res: list[dict[str, Any]], amb: dict[str, str]) -> str:
    l = [
        "# M6 — Cenários de projeto (evidência gerada por scripts/m6_cenarios.py)",
        "",
        f"Ambiente: Python {amb['python']}, {amb['sistema']}, commit `{amb['commit']}`. Sem CI/CD: "
        "todos os cenários rodaram localmente, sem rede e sem repositório git nas cópias.",
        "",
        "| Cenário | Tipo | Comandos (código de saída) | Gate no documento | Observação |",
        "|---|---|---|---|---|",
    ]
    for c in res:
        cmds = "<br>".join(f"`{e['comando']}` ({e['codigo']})" for e in c["execucoes"])
        gate = (
            (c["documento"].get("gate") or "não disponível no documento")
            if c["documento"]
            else "dashboard não gerado"
        )
        l.append(f"| {c['cenario']} | {c['tipo']} | {cmds} | {gate} | {c['nota']} |")
    l += ["", "## Detalhe por cenário", ""]
    for c in res:
        l.append(f"### {c['cenario']}")
        l.append("")
        for e in c["execucoes"]:
            l.append(f"- `{e['comando']}` → {e['codigo']}")
            l += [f"  - {x}" for x in e["saida"]]
        if c["documento"]:
            d = c["documento"]
            l.append(f"- disponibilidade: {d['disponibilidade']}")
            l.append(f"- atualidade: {d['atualidade']}")
            l.append(f"- change_impact: {d['change_impact']}")
        l.append("")
    l += [
        "Outras tecnologias (Salesforce, Kotlin/Android, JavaScript web): não validadas; sem projeto real "
        "autorizado não há evidência, e o suporte não é declarado.",
        "",
    ]
    return "\n".join(l)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", type=Path, default=ROOT / "docs" / "dashboard" / "m6" / "evidencias")
    a = ap.parse_args()
    commit = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    amb = {"python": platform.python_version(), "sistema": platform.platform(), "commit": commit}
    with tempfile.TemporaryDirectory() as tmp:
        res = cenarios(Path(tmp))
    a.saida.mkdir(parents=True, exist_ok=True)
    (a.saida / "cenarios.json").write_text(
        json.dumps({"ambiente": amb, "cenarios": res}, ensure_ascii=False, indent=2) + "\n", "utf-8"
    )
    (a.saida / "cenarios.md").write_text(markdown(res, amb), encoding="utf-8")
    print(markdown(res, amb))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
