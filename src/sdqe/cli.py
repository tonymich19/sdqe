"""Linha de comando do SDQE.

Comandos: ``ciclo`` (fluxo principal), ``analisar``, ``impacto``, ``mutar``, ``iniciar``.
Códigos de saída: 0 sem problemas; 1 problemas de qualidade; 2 execução incompleta ou erro
de configuração.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sdqe import __version__
from sdqe.adapters import REGISTRY
from sdqe.pipeline import (
    build_context,
    exit_code,
    run_cycle,
    run_impact,
    run_mutation_only,
    summarize,
)
from sdqe.project import CONFIG_NAME, ConfigError


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sdqe", description=__doc__.splitlines()[0])
    p.add_argument("--version", action="version", version=f"sdqe {__version__}")
    p.add_argument("--projeto", type=Path, default=Path("."), help="raiz da aplicação avaliada")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("ciclo", help="especificação -> alertas -> testes -> resultados")
    c.add_argument("--sem-ia", action="store_true", help="só análise estrutural e execução")
    c.add_argument("--sem-execucao", action="store_true")
    c.add_argument("--mutacao", action="store_true", help="inclui testes de mutação")
    a = sub.add_parser("analisar", help="somente análise da especificação")
    a.add_argument("--sem-ia", action="store_true")
    i = sub.add_parser("impacto", help="compara a especificação atual com uma anterior")
    i.add_argument("anterior", type=Path)
    sub.add_parser("mutar", help="testes de mutação e Mutation Score")
    n = sub.add_parser("iniciar", help=f"cria um {CONFIG_NAME} de exemplo")
    n.add_argument("--integracao", choices=sorted(REGISTRY), required=True)
    return p


def _init(root: Path, adapter: str) -> int:
    path = root / CONFIG_NAME
    if path.exists():
        print(f"{CONFIG_NAME} já existe; nada foi alterado.", file=sys.stderr)
        return 2
    py = adapter == "python-pytest"
    cfg: dict[str, object] = {
        "schema_version": "1.0",
        "spec": "spec/requisitos.md",
        "adapter": adapter,
        "source_paths": ["app" if py else "src"],
        "generated_tests_dir": "tests/sdqe" if py else "test/sdqe",
        "app_context": "spec/contexto.md",
    }
    if adapter == "comando":
        # Exemplo para Gradle (Kotlin/Java); troque pelo executor do seu projeto.
        cfg["generated_tests_dir"] = "src/test/kotlin/sdqe"
        cfg["source_paths"] = ["src/main"]
        cfg["command"] = {
            "language": "Kotlin (JUnit 5)",
            "run": ["./gradlew", "test", "--rerun", "--tests", "sdqe.*"],
            "junit_reports": ["build/test-results/test/*.xml"],
            "source_suffixes": [".kt"],
            "test_file": "Sdqe{Id}Test.kt",
            "example_test": "src/test/kotlin/CAMINHO/DE/UM/TesteExistente.kt",
            "mutation": "familia-c",
        }
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"{CONFIG_NAME} criado. Ajuste os caminhos para o seu projeto.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    root: Path = args.projeto
    if args.cmd == "iniciar":
        return _init(root, args.integracao)
    try:
        if args.cmd == "ciclo":
            ctx = build_context(root, "ciclo", use_llm=not args.sem_ia)
            manifest = run_cycle(
                ctx, generate=not args.sem_ia, execute=not args.sem_execucao, mutate=args.mutacao
            )
        elif args.cmd == "analisar":
            ctx = build_context(root, "analisar", use_llm=not args.sem_ia)
            manifest = run_cycle(ctx, generate=False, execute=False)
        elif args.cmd == "impacto":
            ctx = build_context(root, "impacto", use_llm=False)
            manifest = run_impact(ctx, args.anterior)
        else:
            ctx = build_context(root, "mutar", use_llm=False)
            manifest = run_mutation_only(ctx)
    except ConfigError as exc:
        print(f"Erro de configuração: {exc}", file=sys.stderr)
        return 2
    print(summarize(ctx, manifest))
    return exit_code(ctx, manifest)


if __name__ == "__main__":
    raise SystemExit(main())
