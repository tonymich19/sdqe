"""Linha de comando do SDQE.

Comandos: ``prd`` (perguntas antes da spec), ``ciclo`` (fluxo principal), ``analisar``,
``aprovar`` (classificação automático/manual), ``impacto``, ``mutar``, ``mutar-spec``,
``aprovar-testes`` e ``aprovar-suite`` (atos humanos), ``golden``, ``iniciar``,
``diagnosticar`` (isolamento da IA, só com dados sintéticos).
Códigos de saída: 0 sem problemas; 1 problemas de qualidade; 2 execução incompleta ou erro
de configuração.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from sdqe import (
    __version__,
    alert_normalization,
    approvals,
    benchmark,
    decision_log,
    failure_reviews,
    golden,
    golden_v2,
    indicadores,
    rastreabilidade,
)
from sdqe.adapters import REGISTRY
from sdqe.agents import test_quality
from sdqe.build_info import version_text
from sdqe.contracts import AnalysisReport
from sdqe.contracts.indicators import IndicatorsDocument, dump, rule_violations
from sdqe.contracts.spec_mutation import SuiteApproval
from sdqe.intake.aplicacao import read_spec
from sdqe.llm import isolamento, registro
from sdqe.llm.claude_cli import ISOLATION_CODES, ClaudeCLI, diagnose, from_config
from sdqe.mutation.spec_engine import suite_fingerprint
from sdqe.pipeline import (
    build_context,
    exit_code,
    run_cycle,
    run_impact,
    run_mutation_only,
    run_prd,
    run_quality_only,
    run_spec_mutation_only,
    run_testability_only,
    summarize,
)
from sdqe.project import CONFIG_NAME, ConfigError, LLMConfig, Project, input_versions
from sdqe.semantica import reuso


def _parser() -> argparse.ArgumentParser:  # noqa: PLR0915
    p = argparse.ArgumentParser(prog="sdqe", description=__doc__.splitlines()[0])
    p.add_argument("--version", action="version", version=version_text())
    p.add_argument("--projeto", type=Path, default=Path("."), help="raiz da aplicação avaliada")
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("prd", help="analisa o PRD e lista as perguntas antes da spec")
    q.add_argument("--sem-ia", action="store_true")
    ap = sub.add_parser("aprovar", help="aprova ou corrige a classificação de critérios")
    ap.add_argument("criterios", nargs="+", help="IDs, ex.: CA-001 CA-002")
    ap.add_argument("--por", required=True, help="pessoa designada que decide")
    ap.add_argument("--tipo", choices=["automatico", "manual"], help="corrige a proposta")
    ap.add_argument("--motivo", help="obrigatório quando corrige a proposta")
    c = sub.add_parser("ciclo", help="especificação -> alertas -> testes -> resultados")
    c.add_argument("--sem-ia", action="store_true", help="só análise estrutural e execução")
    c.add_argument("--sem-execucao", action="store_true")
    c.add_argument("--mutacao", action="store_true", help="inclui testes de mutação")
    c.add_argument(
        "--exigir-oficial",
        action="store_true",
        help="sai com 1 se algum critério estiver coberto só por testes não oficiais",
    )
    a = sub.add_parser("analisar", help="somente análise da especificação")
    a.add_argument("--sem-ia", action="store_true")
    i = sub.add_parser("impacto", help="compara a especificação atual com uma anterior")
    i.add_argument("anterior", type=Path)
    sub.add_parser("mutar", help="testes de mutação e Mutation Score")
    ms = sub.add_parser("mutar-spec", help="mutação da especificação (testes de referência)")
    ms.add_argument("--sem-ia", action="store_true", help="só operadores determinísticos")
    ms.add_argument("--criterios", nargs="+", help="limita a mutação a estes critérios")
    at = sub.add_parser(
        "aprovar-testes", help="registra que uma pessoa revisou estes arquivos de teste"
    )
    at.add_argument("arquivos", nargs="+", help="caminhos relativos à raiz do projeto")
    at.add_argument("--por", required=True, help="pessoa que revisou")
    sp = sub.add_parser(
        "aprovar-suite", help="registra que uma pessoa aprovou a suíte atual como oficial"
    )
    sp.add_argument("--por", required=True, help="pessoa que aprova")
    qa = sub.add_parser("qualificar", help="qualifica os testes gerados (escada de níveis)")
    qa.add_argument("--repeticoes", type=int, default=3, help="execuções para medir estabilidade")
    sub.add_parser("testabilidade", help="perguntas fixas de testabilidade por critério")
    sub.add_parser("divergencias", help="decisões por critério ao longo das execuções")
    na = sub.add_parser(
        "normalizar-alertas", help="agrupa alertas equivalentes entre execuções e mede"
    )
    na.add_argument("arquivos", nargs="+", type=Path, help="analysis.json ou benchmark")
    bm = sub.add_parser("benchmark", help="benchmark de estabilidade da análise da spec")
    bm.add_argument("--execucoes", type=int, default=30)
    bm.add_argument("--paralelo", type=int, default=1)
    g = sub.add_parser("golden", help="avalia os agentes do SDQE com o Golden Dataset")
    g.add_argument("--arquivo", type=Path, default=Path("golden/casos.json"))
    g.add_argument("--com-ia", action="store_true", help="roda também os casos que usam IA")
    g.add_argument(
        "--executavel", default="claude", help="Claude CLI validado a usar (padrão: claude)"
    )
    g.add_argument(
        "--incluir-reservada", action="store_true", help="roda a divisão reservada (avaliação)"
    )
    g.add_argument("--saida", type=Path, help="grava o relatório JSON neste arquivo")
    dg = sub.add_parser(
        "diagnosticar",
        help="verifica o isolamento do Claude CLI com uma sonda sintética (sem dados do projeto)",
    )
    dg.add_argument(
        "--avisar",
        action="store_true",
        help="só informa: sai com 0 mesmo se o isolamento falhar (não libera o envio de dados)",
    )
    dg.add_argument(
        "--guardar-log",
        type=Path,
        help="copia o log de depuração da sessão sintética (pode conter dados do ambiente)",
    )
    rf = sub.add_parser(
        "revisar-falha", help="registra a origem confirmada por pessoa de uma falha do critério"
    )
    rf.add_argument("criterio", help="ID do critério com falha no último ciclo, ex.: CA-001")
    rf.add_argument("--origem", required=True, choices=["codigo", "teste", "spec"])
    rf.add_argument("--por", required=True, help="pessoa que revisou")
    rf.add_argument("--motivo", required=True, help="o que a pessoa verificou")
    rt = sub.add_parser(
        "rastrear",
        help="registra a revisão humana das asserções de um teste, com os hashes revisados",
    )
    rt.add_argument("teste", help="ID do teste, ex.: tests/x.py::test_ca_001")
    rt.add_argument("--criterio", required=True, action="append", help="ID do critério")
    rt.add_argument("--cobertura", required=True, choices=["completa", "parcial", "sem_cobertura"])
    rt.add_argument("--por", required=True, help="pessoa que revisou as asserções")
    ind = sub.add_parser(
        "indicadores", help="gera o documento indicators.v1 a partir das execuções gravadas"
    )
    ind.add_argument("--saida", type=Path, help="arquivo de saída (padrão: .sdqe/indicadores/)")
    ind.add_argument("--verificar", type=Path, help="verifica um documento já gravado")
    dc = sub.add_parser(
        "decidir", help="responde a uma pergunta da análise (decisão humana reaproveitável)"
    )
    dc.add_argument("pergunta", help="ID da pergunta, ex.: QS-1a2b3c4d")
    dc.add_argument("--versao", required=True, help="versão da pergunta que você leu")
    dc.add_argument(
        "--obrigacao",
        action="append",
        required=True,
        metavar="OB=liberado|bloqueado",
        help="decisão para uma obrigação da pergunta (repita para várias)",
    )
    dc.add_argument("--por", required=True, help="pessoa que decide")
    dc.add_argument("--nota", help="motivo ou referência da decisão")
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
        # Aprovação humana da classificação automático/manual (etapa 6). Liste as pessoas
        # designadas em "approvers"; vazio aceita qualquer nome informado em `sdqe aprovar`.
        "approval": {"file": "sdqe-aprovacoes.json", "approvers": []},
        # Modelo fixo para resultados reproduzíveis; sem o campo vale o padrão da conta.
        "llm": {"model": "opus"},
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


def _approve(root: Path, args: argparse.Namespace) -> int:
    project = Project.load(root)
    doc = read_spec(project).document
    records = approvals.approve(project, doc, args.criterios, args.por, args.tipo, args.motivo)
    for r in records:
        what = f"corrigida de {r.proposed} para {r.decided}" if r.corrected else r.decided
        print(f"{r.criterion_id}: classificação {what}, registrada por {r.approved_by}")
    return 0


def _latest_analysis(project: Project) -> AnalysisReport:
    runs = project.state_dir / "runs"
    for d in sorted(runs.iterdir(), reverse=True) if runs.is_dir() else []:
        path = d / "analysis.json"
        if path.is_file():
            return AnalysisReport.model_validate_json(path.read_text(encoding="utf-8"))
    raise ConfigError("nenhuma análise registrada; rode 'sdqe analisar' antes")


def _decide(root: Path, args: argparse.Namespace) -> int:
    """REQ-12.4 / REQ-16: resposta de pessoa, presa à versão da pergunta e à chave completa."""
    project = Project.load(root)
    analysis = _latest_analysis(project)
    if analysis.reuse_context is None:
        raise ConfigError("a última análise não registrou a chave de reaproveitamento")
    doc = read_spec(project).document
    if doc.sha256 != analysis.spec_sha256:
        raise ConfigError("a spec mudou desde a última análise; rode 'sdqe analisar' antes")
    chosen: dict[str, Literal["liberado", "bloqueado"]] = {}
    for item in args.obrigacao:
        ob, _, value = item.partition("=")
        if value not in {"liberado", "bloqueado"}:
            raise ConfigError(f"use OB=liberado ou OB=bloqueado (recebido: {item})")
        chosen[ob.strip()] = value
    rc = analysis.reuse_context
    try:
        dec = reuso.record_answer(
            project.state_dir / reuso.LOG_NAME,
            doc,
            analysis,
            reuso.KeyContext(rc.config_sha256, rc.prompt_version, rc.model, rc.sources_sha256),
            question_id=args.pergunta,
            question_version=args.versao,
            obligations=chosen,
            by=args.por,
            on=datetime.now(UTC).date(),
            note=args.nota,
        )
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    print(
        f"{dec.id}: decisão de {dec.by} para {dec.criterion_id} registrada "
        f"(pergunta {dec.question_id} v{dec.question_version}). Vale enquanto a chave do "
        "critério não mudar."
    )
    return 0


def _indicators(root: Path, out: Path | None, check: Path | None) -> int:
    """Gera (ou verifica) o documento indicators.v1. Códigos: 0 ok; 1 violação de integridade
    no --verificar; 2 documento inválido ou violação ao gerar (nada é gravado)."""
    if check is not None:
        try:
            data = json.loads(check.read_text(encoding="utf-8"))
            IndicatorsDocument.model_validate(data)
        except (OSError, ValueError) as exc:
            loc = exc.errors()[0]["loc"] if isinstance(exc, ValidationError) else ()
            msg = exc.errors()[0]["msg"] if isinstance(exc, ValidationError) else str(exc)
            print(f"documento_invalido /{'/'.join(str(p) for p in loc)}: {msg}")
            return 2
        rules = rule_violations(data)
        for ptr, msg in rules:
            print(f"documento_invalido {ptr}: {msg}")
        if rules:
            return 2
        bad = indicadores.verificar(data, root.resolve())
        for v in bad:
            print(v.line())
        print("Integridade: " + (f"{len(bad)} violação(ões)" if bad else "sem violações"))
        return 1 if bad else 0
    reference: dict[str, str | None] | None = None
    spec_ids: set[str] | None = None
    origin: str | None = None
    try:
        project = Project.load(root)
        doc = read_spec(project).document
        inputs = input_versions(project, doc.sha256).model_dump()
        reference = {k: v for k, v in inputs.items() if k.endswith("_sha256")}
        spec_ids = {c.id for _, c in doc.all_criteria()} | {r.id for r in doc.requirements}
        origin = project.config.data_origin
    except (ConfigError, OSError):
        print("Aviso: arquivos do projeto inacessíveis; referência = último ciclo gravado")
    result = indicadores.calcular(
        root.resolve(), reference=reference, spec_ids=spec_ids, data_origin=origin,
        generator_version=__version__,
    )  # fmt: skip
    data = dump(result)
    problems = [f"documento_invalido {p}: {m}" for p, m in rule_violations(data)]
    problems += [v.line() for v in indicadores.verificar(data, root.resolve())]
    if problems:
        print("\n".join(problems))
        print("Documento não gravado: há violação de integridade ou de contrato")
        return 2
    path = out or root / ".sdqe" / "indicadores" / "indicators.v1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(indicadores.canonical_json(result), encoding="utf-8")
    for i in data["indicators"].values():
        value = i["metric"]["display"]
        print(
            f"{i['label']}: {value} · {i['classification'] or 'sem classificação'} · "
            f"{i['availability']} · {i['freshness'] or '-'}"
        )
    snap = data["snapshot"]
    print(
        f"Snapshot: consistente={snap['temporal']['consistent']}, "
        f"completo={snap['completeness']['complete']}, "
        f"Critical sem resolução={len(snap['quality']['unresolved_critical'])}"
    )
    print(f"Documento: {path}")
    return 0


def _review_failure(root: Path, args: argparse.Namespace) -> int:
    """Comando humano: confirma a origem de uma falha (código, teste ou spec)."""
    project = Project.load(root)
    doc = read_spec(project).document
    recs = failure_reviews.review(project, doc, args.criterio, args.origem, args.por, args.motivo)
    for r in recs:
        print(
            f"{r.criterion_id}: falha de {r.item} revisada por {r.reviewed_by}, origem "
            f"{r.confirmed_origin}; vale enquanto critério, teste e código não mudarem."
        )
    return 0


def _trace(root: Path, args: argparse.Namespace) -> int:
    """Comando humano: registra o que as asserções de um teste verificam (RF-009)."""
    project = Project.load(root)
    doc = read_spec(project).document
    e = rastreabilidade.rastrear(project, doc, args.teste, args.criterio, args.cobertura, args.por)
    print(
        f"{e.test}: asserções revisadas por {e.author} ({', '.join(e.criteria)}, "
        f"{args.cobertura}); vale enquanto o teste e os critérios não mudarem."
    )
    return 0


def _approve_tests(root: Path, files: list[str], by: str) -> int:
    """Comando humano: aprova arquivos de teste com o conteúdo atual (nível aprovado_humano)."""
    project = Project.load(root)
    when = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        recs = test_quality.approve_test_files(project, files, by, when)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    for r in recs:
        print(f"{r.file}: aprovado por {r.approved_by} ({r.sha256[:12]}); mudou, perde o selo.")
    return 0


def _approve_suite(root: Path, by: str) -> int:
    """Comando humano: congela o conteúdo atual dos testes como suíte oficial."""
    project = Project.load(root)
    sha = suite_fingerprint(project)
    record = SuiteApproval(
        approved_by=by,
        approved_at=datetime.now(UTC).isoformat(timespec="seconds"),
        tests_sha256=sha,
    )
    path = project.inside(project.config.spec_mutation.suite_approval)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.model_dump_json(indent=2) + "\n", encoding="utf-8")
    print(f"Suíte oficial registrada por {by} (testes {sha[:12]}). Mudou um teste, perde o selo.")
    return 0


def _golden(args: argparse.Namespace) -> int:
    llm = ClaudeCLI(executable=args.executavel) if args.com_ia else None
    if golden_v2.is_v2(args.arquivo):
        rep2 = golden_v2.run(
            golden_v2.load(args.arquivo), llm, include_held_out=args.incluir_reservada
        )
        if args.saida:
            args.saida.write_text(rep2.model_dump_json(indent=2) + "\n", encoding="utf-8")
        print(golden_v2.summarize(rep2))
        failed = any(
            r.outcome in ("falhou", "nao_avaliado", "fixture_invalida")
            for r in rep2.cases
            if r.approval == "aprovado"
        )
        return 1 if failed else 0
    report = golden.run_golden(
        golden.load(args.arquivo), llm, include_held_out=args.incluir_reservada
    )
    if args.saida:
        args.saida.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    print(golden.summarize_golden(report))
    return 0 if report.scored_passed == report.scored_total else 1


def _diagnose(root: Path, args: argparse.Namespace) -> int:
    """Sonda isolada com dado sintético. Nunca lê nem envia arquivos do projeto."""
    cfg = LLMConfig()  # sem projeto: perfil padrão
    with contextlib.suppress(ConfigError, FileNotFoundError, OSError):
        cfg = Project.load(root).config.llm
    model = cfg.model
    cli = from_config(cfg)
    rec, err = diagnose(cli, args.guardar_log)
    iso = registro.isolation_summary_from(rec, err)
    print(f"{version_text()} · diagnóstico do isolamento da IA (dado sintético)")
    print(
        f"Claude CLI: {rec.cli_version or 'não lido'} · validadas: "
        f"{', '.join(sorted(isolamento.VALIDATED_CLI_VERSIONS))}"
    )
    print(
        f"Modelo pedido: {model or 'padrao_da_conta'} · efetivo: "
        f"{', '.join(sorted(rec.models)) or rec.model_init or 'não informado'}"
    )
    print(f"Variáveis repassadas (só nomes): {', '.join(cli.last_env_names) or 'nenhuma'}")
    print(f"Resultado: {iso.verdict}")
    codes = {f.get("code") for f in iso.findings}
    for f in iso.findings:
        print(f"  {f.get('code')}: {f.get('detail', '')}")
    if err is not None and err.code not in codes:
        print(f"  {err.code}: {err.message}")
    if args.guardar_log:
        print(
            f"Log de depuração em {args.guardar_log} (trate como sensível; não anexe a "
            "chamados sem revisar)"
        )
    print("Nota: a sonda reduz riscos; não é garantia absoluta de isolamento.")
    if iso.verdict == "isolada":
        return 0
    if args.avisar:
        print(
            "Modo --avisar: só informativo. Os comandos do SDQE continuam sem enviar dados "
            "do projeto enquanto o isolamento falhar."
        )
        return 0
    # 1: isolamento não confirmado (inclui versão não validada); 2: o CLI não pôde ser usado.
    return (
        2
        if err is not None and err.code.startswith("cli_") and err.code not in ISOLATION_CODES
        else 1
    )


def _benchmark(root: Path, runs: int, parallel: int) -> int:
    if runs < 1 or parallel < 1:
        print("execuções e paralelo devem ser pelo menos 1", file=sys.stderr)
        return 2
    project = Project.load(root)
    rep = benchmark.run_benchmark(project, runs, parallel)
    out = project.state_dir / "benchmarks"
    out.mkdir(parents=True, exist_ok=True)
    name = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + ".json"
    (out / name).write_text(rep.model_dump_json(indent=2), encoding="utf-8")
    print(benchmark.summarize(rep))
    print(f"Relatório: .sdqe/benchmarks/{name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    root: Path = args.projeto
    if args.cmd == "iniciar":
        return _init(root, args.integracao)
    if args.cmd == "golden":
        return _golden(args)
    if args.cmd == "normalizar-alertas":
        runs = [r for f in args.arquivos for r in alert_normalization.keys_from_file(f)]
        print(alert_normalization.summarize(alert_normalization.normalize_runs(runs)))
        return 0
    if args.cmd == "diagnosticar":
        return _diagnose(root, args)
    if args.cmd == "benchmark":
        return _benchmark(root, args.execucoes, args.paralelo)
    if args.cmd == "indicadores":
        return _indicators(root, args.saida, args.verificar)
    if args.cmd == "divergencias":
        project = Project.load(root)
        history = decision_log.read(project.state_dir / decision_log.LOG_NAME)
        print(decision_log.summarize(decision_log.divergences(history)))
        return 0
    try:
        if args.cmd == "aprovar":
            return _approve(root, args)
        if args.cmd == "decidir":
            return _decide(root, args)
        if args.cmd == "aprovar-testes":
            return _approve_tests(root, args.arquivos, args.por)
        if args.cmd == "aprovar-suite":
            return _approve_suite(root, args.por)
        if args.cmd == "revisar-falha":
            return _review_failure(root, args)
        if args.cmd == "rastrear":
            return _trace(root, args)
        if args.cmd == "prd":
            ctx = build_context(root, "prd", use_llm=not args.sem_ia)
            manifest = run_prd(ctx)
        elif args.cmd == "ciclo":
            ctx = build_context(
                root, "ciclo", use_llm=not args.sem_ia, require_official=args.exigir_oficial
            )
            manifest = run_cycle(
                ctx, generate=not args.sem_ia, execute=not args.sem_execucao, mutate=args.mutacao
            )
        elif args.cmd == "analisar":
            ctx = build_context(root, "analisar", use_llm=not args.sem_ia)
            manifest = run_cycle(ctx, generate=False, execute=False)
        elif args.cmd == "impacto":
            ctx = build_context(root, "impacto", use_llm=False)
            manifest = run_impact(ctx, args.anterior)
        elif args.cmd == "testabilidade":
            ctx = build_context(root, "testabilidade", use_llm=True)
            manifest = run_testability_only(ctx)
        elif args.cmd == "qualificar":
            ctx = build_context(root, "qualificar", use_llm=False)
            manifest = run_quality_only(ctx, max(1, args.repeticoes))
        elif args.cmd == "mutar-spec":
            ctx = build_context(root, "mutar-spec", use_llm=not args.sem_ia)
            manifest = run_spec_mutation_only(ctx, set(args.criterios or []) or None)
        else:
            ctx = build_context(root, "mutar", use_llm=False)
            manifest = run_mutation_only(ctx)
    except ConfigError as exc:
        print(f"Erro de configuração: {exc}", file=sys.stderr)
        return 2
    print(summarize(ctx, manifest))
    return exit_code(ctx, manifest, require_official=bool(getattr(args, "exigir_oficial", False)))


if __name__ == "__main__":
    raise SystemExit(main())
