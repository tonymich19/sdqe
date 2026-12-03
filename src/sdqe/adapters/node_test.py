"""Integração TypeScript/Node.js (``node:test``), pensada para a aplicação de descontos.

Escolha de implementação: usa o executor nativo ``node --test`` com relatório JUnit e
a remoção de tipos nativa do Node 22.18+, sem dependências externas. Projetos que usem
outro executor (vitest, jest) podem registrar outra integração com a mesma interface.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from sdqe.adapters.base import TechAdapter, parse_junit, run_command

_SYNTAX_JS = (
    "const m=require('node:module');const fs=require('node:fs');"
    "process.removeAllListeners('warning');"
    "try{m.stripTypeScriptTypes(fs.readFileSync(process.argv[1],'utf8'));}"
    "catch(e){console.error(e.message);process.exit(1)}"
)


class NodeTestAdapter(TechAdapter):
    name = "node-test"
    language = "typescript"
    source_suffixes = (".ts", ".mts", ".js", ".mjs")

    @staticmethod
    def default_executable() -> str:
        return shutil.which("node") or "node"

    def test_file_name(self, requirement_id: str) -> str:
        return f"sdqe-{requirement_id.lower()}.test.ts"

    def is_test_file(self, path: Path) -> bool:
        n = path.name
        return (
            ".test." in n
            or ".spec." in n
            or any(p in {"test", "tests", "__tests__"} for p in path.parts)
        )

    def generation_guidance(self) -> str:
        return (
            "Framework: node:test com TypeScript executado pelo Node 22 (remoção de tipos "
            "nativa: use apenas anotações de tipo apagáveis; sem enum, namespace ou parameter "
            "properties). Importe { test } de 'node:test' e assert de 'node:assert/strict'. "
            "Importe o código da aplicação com caminho relativo terminado em '.ts'. O título de "
            "cada teste DEVE começar com o ID do critério, ex.: test('CA-001 recusa valor "
            "inválido', ...). Não use rede externa, não leia variáveis de ambiente, não grave "
            "arquivos."
        )

    def check_syntax(self, path: Path) -> str | None:
        res = run_command([self.executable, "-e", _SYNTAX_JS, str(path)], path.parent, 60)
        if res.exit_code == 0:
            return None
        return (res.stderr or res.stdout).strip()[-1000:] or "erro de sintaxe"

    def collect(self, project_root: Path, test_file: Path) -> tuple[list[str], str | None]:
        # node:test não tem modo "só listar"; o arquivo é executado e os casos reportados
        # pelo executor contam como reconhecidos, mesmo que falhem.
        with tempfile.TemporaryDirectory(prefix="sdqe-collect-") as tmp:
            junit = Path(tmp) / "collect.xml"
            res = run_command(
                self.test_command([str(test_file)], junit), project_root, self.timeout_s
            )
            if not junit.exists():
                return [], (res.stderr or "sem relatório")[-2000:]
            results = parse_junit(
                junit.read_text(encoding="utf-8"), self.file_level_names([str(test_file)])
            )
        loaded = [r for r in results if not r.message or "não carregou" not in r.message]
        if not loaded:
            msg = results[0].message if results else "nenhum teste reconhecido"
            return [], msg
        return [r.name for r in loaded], None

    def file_level_names(self, test_paths: list[str]) -> set[str]:
        return {Path(p).name for p in test_paths} | set(test_paths)

    def expand_paths(self, project_root: Path, test_paths: list[str]) -> list[str]:
        # node --test não aceita diretório como argumento: lista os arquivos de teste.
        out: list[str] = []
        for rel in test_paths:
            base = project_root / rel
            if base.is_dir():
                out += sorted(
                    f.relative_to(project_root).as_posix()
                    for f in base.rglob("*")
                    if f.is_file()
                    and f.suffix in self.source_suffixes
                    and self.is_test_file(f.relative_to(project_root))
                    and "node_modules" not in f.parts
                )
            else:
                out.append(rel)
        return out

    def test_command(self, test_paths: list[str], junit_path: Path) -> list[str]:
        return [
            self.executable,
            "--test",
            "--test-reporter=junit",
            f"--test-reporter-destination={junit_path}",
            *test_paths,
        ]
