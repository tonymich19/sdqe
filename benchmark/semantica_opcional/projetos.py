"""Projetos do benchmark e como montar o estado inicial de cada um (protocolo, seção 3).

Nada de projeto privado ou sem licença é gravado no repositório: o Invoice e o SpecDD vêm de
clones locais (URL + commit fixos) e as specs SDQE deles vêm da pasta de materiais
(``--materiais``), fora do repositório. O PricePulse só entra com autorização do Tony.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Projeto:
    id: str
    origem: str  # "repo" (exemplos/ do SDQE) ou "clone" (pasta --externos/<clone>)
    caminho: str  # relativo à raiz do SDQE (repo) ou a --externos (clone)
    commit: str | None
    url: str | None
    licenca: str
    # arquivos copiados da pasta de materiais: destino no projeto -> origem em --materiais
    materiais: dict[str, str] = field(default_factory=dict)
    # pastas com testes gerados pelo SDQE que saem do estado inicial (S0)
    limpar: tuple[str, ...] = ()
    config: dict[str, Any] = field(default_factory=dict)
    # pasta de dependências já instaladas, ligada por symlink (só leitura)
    dependencias: str | None = None
    # cenário C ("testes existentes"): test_paths com a suíte própria do projeto. None: o C
    # mantém a suíte de referência já versionada (demos: testes do SDQE, reutilização declarada).
    testes_existentes: tuple[str, ...] | None = None


PROJETOS: dict[str, Projeto] = {
    p.id: p
    for p in (
        Projeto(
            id="demo-py",
            origem="repo",
            caminho="exemplos/demo-estoque-python",
            commit=None,
            url=None,
            licenca="do SDQE",
            limpar=("tests/sdqe",),
        ),
        Projeto(
            id="demo-ts",
            origem="repo",
            caminho="exemplos/demo-estoque-ts",
            commit=None,
            url=None,
            licenca="do SDQE",
            limpar=("test/sdqe",),
        ),
        Projeto(
            id="invoice",
            origem="clone",
            caminho="invoice/backend",
            commit="adea49f",
            url="https://github.com/okidijimmy200/-invoice-application",
            licenca="sem licença declarada: uso local, nada gravado no repositório",
            materiais={
                "spec-sdqe/requisitos.md": "rodada-6-estabilidade/invoice-spec-v6.md",
                "docs-prd/prd.md": "rodada-4-estresse/invoice-prd.md",
                "docs-prd/decisoes.md": "rodada-6-estabilidade/invoice-decisoes-v3.md",
                "docs-prd/prd-perguntas.json": "rodada-5-ensaio/invoice-prd-perguntas.json",
                "docs-prd/aprovacoes.json": "rodada-6-estabilidade/aprovacoes.json",
            },
            limpar=("tests/sdqe",),
            testes_existentes=("tests",),
            config={
                "schema_version": "1.0",
                "spec": "spec-sdqe/requisitos.md",
                "adapter": "python-pytest",
                "source_paths": ["app"],
                "generated_tests_dir": "tests/sdqe",
                "test_paths": ["tests/sdqe"],
                "timeout_s": 300,
                "llm": {"timeout_s": 900},
                "prd": {
                    "path": "docs-prd/prd.md",
                    "decisions": "docs-prd/decisoes.md",
                    "questions": "docs-prd/prd-perguntas.json",
                },
                "approval": {"file": "docs-prd/aprovacoes.json", "approvers": ["Tony"]},
                "mutation": {"timeout_s": 120, "max_mutants": 20},
            },
        ),
        Projeto(
            id="specdd",
            origem="clone",
            caminho="specdd",
            commit="ef01dc7",
            url="https://github.com/specdd/benchmark",
            licenca="Apache-2.0",
            materiais={
                "spec-sdqe/requisitos.md": "rodada-3-fluxo-prd/specdd-benchmark-convertido.md",
            },
            limpar=("tests/sdqe",),
            testes_existentes=("tests",),
            dependencias="node_modules",
            config={
                "schema_version": "1.0",
                "spec": "spec-sdqe/requisitos.md",
                "adapter": "comando",
                "source_paths": ["src"],
                "generated_tests_dir": "tests/sdqe",
                "test_paths": ["tests/sdqe"],
                "timeout_s": 300,
                "llm": {"timeout_s": 900},
                "command": {
                    "language": "JavaScript (ES modules), Jest 30 com jsdom",
                    "run": [
                        "node",
                        "--experimental-vm-modules",
                        "node_modules/jest/bin/jest.js",
                        "{tests}",
                        "--ci",
                        "--no-cache",
                        "--coverage=false",
                        "--reporters=default",
                        "--reporters=jest-junit",
                    ],
                    "junit_reports": ["junit.xml"],
                    "source_suffixes": [".js"],
                    "test_file": "sdqe-{id}.test.js",
                    "test_globs": ["*.test.js"],
                    "comment_prefix": "//",
                    "mutation": "familia-c",
                    "ignore_dirs": ["node_modules", "coverage"],
                    "guidance": "Importe de '../../src/...' com extensão .js (ESM). Use "
                    "describe/test do Jest; o nome de cada teste começa pelo ID do critério.",
                },
                "mutation": {"timeout_s": 300, "max_mutants": 20},
            },
        ),
        Projeto(
            id="pricepulse-s5",
            origem="clone",
            caminho="pricepulse-s5",
            commit=None,  # o executor local registra o commit em execucao.json (sem publicar)
            url=None,
            licenca="privado do Tony: só cópia local; nada do projeto vai para o repositório",
            limpar=("src/test/kotlin/com/tonycorreia/pricepulsebackend/sdqe",),
        ),
    )
}

# Projeto local preparado à mão (PricePulse): o sdqe.json fica na própria pasta; o C usa
# ``sdqe.C.json`` quando existe (suíte existente com outro filtro de teste).
CONFIG_C = "sdqe.C.json"


def _ligar(origem: Path, destino: Path) -> None:
    """Dependências só para leitura; no Windows sem permissão de symlink, copia."""
    try:
        destino.symlink_to(origem, target_is_directory=True)
    except OSError:
        shutil.copytree(origem, destino, symlinks=True)


def preparar(
    p: Projeto,
    destino: Path,
    *,
    externos: Path | None,
    materiais: Path | None,
    llm: dict[str, Any],
    cenario: str = "A",
) -> Path:
    """Copia o projeto para ``destino`` no estado inicial e grava o sdqe.json do benchmark.

    A e B partem de S0 (sem testes gerados pelo SDQE); C parte de S0 mais os testes existentes
    (protocolo, seção 4). ``llm`` (modelo, executável, timeout) é igual em A e B.
    """
    if destino.exists():
        shutil.rmtree(destino)
    if p.origem == "repo":
        origem = RAIZ / p.caminho
    else:
        if externos is None:
            raise SystemExit(f"{p.id}: informe --externos (clone de {p.url} em {p.commit})")
        origem = externos / p.caminho
    ignorar = shutil.ignore_patterns(".git", ".sdqe", "node_modules", "__pycache__", ".venv")
    shutil.copytree(origem, destino, ignore=ignorar)
    manter_suite = cenario == "C" and p.testes_existentes is None
    for rel in () if manter_suite else p.limpar:
        alvo = destino / rel
        if alvo.exists():
            shutil.rmtree(alvo)
    for dst, src in p.materiais.items():
        if materiais is None:
            raise SystemExit(f"{p.id}: informe --materiais (pasta com {src})")
        (destino / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(materiais / src, destino / dst)
    if p.dependencias and externos is not None:
        dep = (externos / p.caminho / p.dependencias).resolve()
        if dep.is_dir():
            _ligar(dep, destino / p.dependencias)
    cfg_path = destino / "sdqe.json"
    cfg = dict(p.config) if p.config else json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["llm"] = {**cfg.get("llm", {}), **llm}
    if cenario == "C" and p.testes_existentes is not None:
        cfg["test_paths"] = list(p.testes_existentes)
    alt = destino / CONFIG_C
    if alt.is_file():
        if cenario == "C":
            cfg = json.loads(alt.read_text(encoding="utf-8"))
            cfg["llm"] = {**cfg.get("llm", {}), **llm}
        alt.unlink()
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destino
