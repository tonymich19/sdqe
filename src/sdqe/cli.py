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
    alert_normalization,
    approvals,
    benchmark,
    decision_log,
    failure_reviews,
    golden,
    golden_v2,
    indicadores,
    painel,
    rastreabilidade,
    test_spec,
)
from sdqe.adapters import REGISTRY
from sdqe.agents import test_quality
from sdqe.build_info import version_text
from sdqe.contracts import AnalysisReport
from sdqe.contracts.indicators import IndicatorsDocument, rule_violations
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
from sdqe.test_spec import recomendacoes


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
    ts = sub.add_parser(
        "especificar-testes",
        help="Test Specification: cenários por critério para revisão humana (P1, Art. III)",
    )
    ts.add_argument("--sem-ia", action="store_true", help="esqueleto determinístico")
    ts.add_argument("--refazer", nargs="+", default=[], help="critérios a refazer, ex.: CA-001")
    ats = sub.add_parser(
        "aprovar-test-spec", help="registra que uma pessoa revisou e aprovou a Test Spec"
    )
    ats.add_argument("criterios", nargs="+", help="IDs, ex.: CA-001 CA-002")
    ats.add_argument("--por", required=True, help="pessoa que aprova")
    ats.add_argument("--motivo", help="observação da revisão (opcional)")
    sub.add_parser(
        "recomendar", help="recomendações de testes manuais, exploratórios, E2E e lacunas (P1)"
    )
    c = sub.add_parser("ciclo", help="especificação -> alertas -> testes -> resultados")
    modo = c.add_mutually_exclusive_group()
    modo.add_argument("--sem-ia", action="store_true", help="só análise estrutural e execução")
    modo.add_argument(
        "--sem-analise-semantica",
        action="store_true",
        help="EXPERIMENTAL: desliga a análise, a decomposição e a revisão semânticas por IA; "
        "a geração de testes por IA continua; o gate lista as dimensões não avaliadas",
    )
    c.add_argument("--sem-execucao", action="store_true")
    c.add_argument("--mutacao", action="store_true", help="inclui testes de mutação")
    c.add_argument(
        "--exigir-oficial",
        action="store_true",
        help="sai com 1 se algum critério estiver coberto só por testes não oficiais",
    )
    c.add_argument(
        "--gate-risco",
        action="store_true",
        help="P2: aplica as evidências exigidas pelo bloco 'risk' do sdqe.json (só endurece)",
    )
    a = sub.add_parser("analisar", help="somente análise da especificação")
    a.add_argument("--sem-ia", action="store_true")
    mu = sub.add_parser("mutar", help="testes de mutação e Mutation Score")
    i = sub.add_parser("impacto", help="compara a especificação atual com uma anterior")
    i.add_argument("anterior", type=Path)
    ms = sub.add_parser("mutar-spec", help="mutação da especificação (testes de referência)")
    ms.add_argument("--sem-ia", action="store_true", help="só operadores determinísticos")
    ms.add_argument("--criterios", nargs="+", help="limita a mutação a estes critérios")
    for fluxo in (c, a, mu, ms):
        fluxo.add_argument(
            "--painel",
            action="store_true",
            help="M5: gera o dashboard local ao fim (não muda o código de saída)",
        )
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
    pn = sub.add_parser(
        "painel",
        help="monta o dashboard local a partir do documento de indicadores (sem refazer análise)",
    )
    pn.add_argument("--dados", type=Path, help="documento de indicadores (padrão: o do projeto)")
    pn.add_argument("--saida", type=Path, help="pasta do dashboard (padrão: .sdqe/painel/)")
    pn.add_argument("--json", action="store_true", help="saída num único objeto JSON")
    dc = sub.add_parser(
        "decidir",
        help="responde a uma pergunta da análise (decisão humana reaproveitável)",
        description=DECIDIR_DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    dc.add_argument("pergunta", nargs="?", help="ID da pergunta, ex.: QS-1a2b3c4d")
    dc.add_argument("--versao", help="versão da pergunta que você leu")
    dc.add_argument(
        "--obrigacao",
        action="append",
        metavar="OB=liberado|bloqueado",
        help="decisão para uma obrigação da pergunta (repita para várias)",
    )
    dc.add_argument("--por", help="pessoa que decide (texto declarado, não autenticado)")
    dc.add_argument("--nota", help="referência da decisão (opcional)")
    dc.add_argument("--justificativa", help="obrigatória para liberar: por que a exceção é aceita")
    dc.add_argument(
        "--confirmar",
        metavar="DH-…",
        help="confirma, num terminal, uma decisão gravada como não confirmada",
    )
    sub.add_parser(
        "excecoes",
        help="lista as decisões humanas que liberam obrigações e o estado de cada uma",
        description=EXCECOES_DESCRIPTION,
    )
    _p2_parsers(sub)
    n = sub.add_parser("iniciar", help=f"cria um {CONFIG_NAME} de exemplo")
    n.add_argument("--integracao", choices=sorted(REGISTRY), required=True)
    return p


RECLASSIFICAR_DESCRIPTION = """\
Reclassifica a severidade de uma obrigação (OB-…) ou de um alerta (A-…) da última análise.

Só informa: a severidade original continua no relatório e nada é liberado por isso (para
liberar, use 'sdqe decidir'). A justificativa é obrigatória. Num terminal, digite o ID do alvo
para confirmar; fora de terminal a reclassificação fica "não confirmada" e não muda nada até
'sdqe reclassificar --confirmar RS-…' num terminal. Reclassificar de volta para a severidade
original revoga.

Limitação: o registro identifica um ato feito em terminal e não autentica quem digitou. Um
agente ou script pode operar um pseudoterminal; --por é texto declarado."""


def _p2_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """P2: reclassificar (RF-P2-01) e calibrar (RF-P2-02)."""
    rs = sub.add_parser(
        "reclassificar",
        help="registra a reclassificação humana da severidade (não libera nada)",
        description=RECLASSIFICAR_DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    rs.add_argument("alvo", nargs="?", help="ID da obrigação ou do alerta")
    rs.add_argument("--para", choices=["Critical", "Warning", "Info"])
    rs.add_argument("--por", help="pessoa que decide (texto declarado, não autenticado)")
    rs.add_argument("--justificativa", help="obrigatória: por que a severidade muda")
    rs.add_argument("--confirmar", metavar="RS-…", help="confirma, num terminal, uma pendente")
    cb = sub.add_parser(
        "calibrar", help="mede a calibração das decisões (só leitura, sem IA, sem metas)"
    )
    cb.add_argument("--golden", type=Path, help="Golden Dataset (ex.: golden/semantica-v2.json)")
    cb.add_argument("--golden-relatorio", type=Path, help="saída de 'sdqe golden --saida'")


def _reclass_confirm(
    log: Path, doc: object, analysis: AnalysisReport, key_ctx: reuso.KeyContext, rid: str
) -> int:
    """CA-P2-003: só num terminal, digitando o ID do alvo."""
    from sdqe.calibracao import reclassificacao as rc  # noqa: PLC0415

    target = rc.find(log, rid)
    if target is None:
        raise ConfigError(f"reclassificação {rid} não existe em {rc.LOG_NAME}")
    if not _terminal_interativo():
        print("--confirmar só funciona num terminal interativo; nada foi gravado.", file=sys.stderr)
        return 2
    if not _confirma_digitando(target.target_id):
        print("Confirmação não confere com o ID do alvo; nada foi gravado.", file=sys.stderr)
        return 2
    try:
        conf = rc.record_confirmation(
            log,
            doc,  # type: ignore[arg-type]
            analysis,
            key_ctx,
            reclass_id=rid,
            on=datetime.now(UTC).date(),
        )
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    print(
        f"{conf.id}: reclassificação {rid} confirmada em terminal. Vale na próxima análise. "
        "O registro não autentica quem confirmou."
    )
    return 0


def _reclassify(root: Path, args: argparse.Namespace) -> int:
    """RF-P2-01: mesmas barreiras do Human Override (D-HO-03); não autentica a pessoa."""
    from sdqe.calibracao import reclassificacao as rc  # noqa: PLC0415

    project = Project.load(root)
    analysis = _latest_analysis(project)
    if analysis.reuse_context is None:
        raise ConfigError("a última análise não registrou a chave de reaproveitamento")
    doc = read_spec(project).document
    if doc.sha256 != analysis.spec_sha256:
        raise ConfigError("a spec mudou desde a última análise; rode 'sdqe analisar' antes")
    r = analysis.reuse_context
    key_ctx = reuso.KeyContext(r.config_sha256, r.prompt_version, r.model, r.sources_sha256)
    log = project.state_dir / rc.LOG_NAME
    today = datetime.now(UTC).date()
    if args.confirmar:
        return _reclass_confirm(log, doc, analysis, key_ctx, args.confirmar)
    missing = [
        flag
        for flag, value in (("ALVO", args.alvo), ("--para", args.para), ("--por", args.por))
        if not value
    ]
    if missing:
        raise ConfigError(f"faltam: {', '.join(missing)}")
    if not (args.justificativa or "").strip():
        raise ConfigError(
            "toda reclassificação exige --justificativa (texto com algo além de espaços)"
        )
    try:
        rc.target_criterion(analysis, args.alvo)
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    origin: Literal["terminal_interativo", "nao_interativo"] = "nao_interativo"
    if _terminal_interativo():
        try:
            typed = input(f"Para confirmar, digite o ID do alvo ({args.alvo}): ")
        except EOFError:
            typed = ""
        if typed.strip() != args.alvo:
            print("Confirmação não confere com o ID do alvo; nada foi gravado.", file=sys.stderr)
            return 2
        origin = "terminal_interativo"
    try:
        rec = rc.record(
            log,
            doc,
            analysis,
            key_ctx,
            target_id=args.alvo,
            to=args.para,
            by=args.por,
            on=today,
            justification=args.justificativa,
            origin=origin,
        )
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    if rec.status == "confirmada":
        print(
            f"{rec.id}: {rec.target_id} {rec.original} → {rec.to} registrada em terminal por "
            f"{rec.by}. Não libera nada; vale enquanto o critério {rec.criterion_id} não mudar. "
            "O registro não autentica quem decidiu."
        )
    else:
        print(
            f"{rec.id}: reclassificação gravada como não confirmada (origem: nao_interativo). "
            f"Ela não muda nada até alguém rodar 'sdqe reclassificar --confirmar {rec.id}' "
            "num terminal."
        )
    return 0


def _calibrate(root: Path, args: argparse.Namespace) -> int:
    """RF-P2-02: só leitura; nenhuma meta, nenhum limite, nenhuma aprovação gravada."""
    from sdqe.calibracao import relatorio  # noqa: PLC0415

    project = Project.load(root)
    rep, path = relatorio.write(project, golden=args.golden, golden_report=args.golden_relatorio)
    print(relatorio.text(rep))
    print(f"Relatório: {path.relative_to(project.root).as_posix()}")
    return 0


def _risk_flag(project: Project, requested: bool) -> bool:
    """CA-P2-030: --gate-risco sem o bloco 'risk' é erro de configuração."""
    if requested and project.config.risk is None:
        raise ConfigError(
            "--gate-risco exige o bloco 'risk' no sdqe.json (níveis e políticas declarados "
            "por pessoa)"
        )
    return requested


P2_COMMANDS = {"reclassificar": _reclassify, "calibrar": _calibrate}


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


DECIDIR_DESCRIPTION = """Registra a decisão de uma pessoa sobre obrigações de uma pergunta.

Liberar uma obrigação que a análise bloqueou é uma exceção (Human Override): exige
--justificativa, nunca conta como cobertura e não muda a severidade original.

Num terminal, o comando pede que você digite o ID da pergunta para confirmar; a decisão
fica com origem "terminal_interativo". Fora de um terminal, ela é gravada como
"não confirmada" e não muda nada até 'sdqe decidir --confirmar DH-…' num terminal.

Limitação: esse registro identifica um ato feito em terminal e não autentica quem
digitou. Um agente ou script pode operar um pseudoterminal; --por é texto declarado.
O registro não é garantia de que uma pessoa agiu."""

MISMATCH = "Confirmação não confere com o ID da pergunta; nada foi gravado."
EXCECOES_DESCRIPTION = (
    "Uma linha por decisão que libera obrigações, na ordem do arquivo, com o estado: ativa, "
    "nao_confirmada, expirada ou revogada. A origem descreve o canal do registro e não "
    "autentica quem decidiu."
)


def _terminal_interativo() -> bool:
    """Entrada e saída padrão são um terminal. Nenhuma opção ou variável de ambiente muda isto
    (CA-011); um pseudoterminal também passa (limitação declarada, D-HO-03)."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def _confirma_digitando(question_id: str) -> bool:
    try:
        typed = input(f"Para confirmar, digite o ID da pergunta ({question_id}): ")
    except EOFError:
        return False
    return typed.strip() == question_id


def _latest_analysis(project: Project) -> AnalysisReport:
    runs = project.state_dir / "runs"
    found = [d / "analysis.json" for d in runs.iterdir()] if runs.is_dir() else []
    found = [p for p in found if p.is_file()]
    if not found:
        raise ConfigError("nenhuma análise registrada; rode 'sdqe analisar' antes")
    # Duas execuções no mesmo segundo têm o mesmo prefixo de data no ID: desempata pela hora
    # de gravação do arquivo.
    path = max(found, key=lambda p: (p.parent.name[:16], p.stat().st_mtime_ns))
    return AnalysisReport.model_validate_json(path.read_text(encoding="utf-8"))


def _decide(root: Path, args: argparse.Namespace) -> int:
    """REQ-12.4 / REQ-16 e Human Override (RF-001, RF-002): resposta de pessoa, presa à versão
    da pergunta e à chave completa, com justificativa e origem registradas."""
    project = Project.load(root)
    analysis = _latest_analysis(project)
    if analysis.reuse_context is None:
        raise ConfigError("a última análise não registrou a chave de reaproveitamento")
    doc = read_spec(project).document
    if doc.sha256 != analysis.spec_sha256:
        raise ConfigError("a spec mudou desde a última análise; rode 'sdqe analisar' antes")
    rc = analysis.reuse_context
    key_ctx = reuso.KeyContext(rc.config_sha256, rc.prompt_version, rc.model, rc.sources_sha256)
    log = project.state_dir / reuso.LOG_NAME
    today = datetime.now(UTC).date()
    if args.confirmar:
        return _confirm(log, doc, analysis, key_ctx, args.confirmar, today)
    missing = [
        flag
        for flag, value in (
            ("PERGUNTA", args.pergunta),
            ("--versao", args.versao),
            ("--obrigacao", args.obrigacao),
            ("--por", args.por),
        )
        if not value
    ]
    if missing:
        raise ConfigError(f"faltam: {', '.join(missing)}")
    chosen: dict[str, Literal["liberado", "bloqueado"]] = {}
    for item in args.obrigacao:
        ob, _, value = item.partition("=")
        if value not in {"liberado", "bloqueado"}:
            raise ConfigError(f"use OB=liberado ou OB=bloqueado (recebido: {item})")
        chosen[ob.strip()] = value
    if "liberado" in chosen.values() and not (args.justificativa or "").strip():
        raise ConfigError("toda liberação exige --justificativa (texto com algo além de espaços)")
    q = next((q for q in analysis.questions if q.id == args.pergunta), None)
    if q is None:
        raise ConfigError(f"pergunta {args.pergunta} não existe na última análise")
    if q.version != args.versao:
        raise ConfigError(
            f"a versão da pergunta {q.id} mudou ({args.versao} -> {q.version}); "
            "leia a pergunta atual antes de responder"
        )
    origin: Literal["terminal_interativo", "nao_interativo"] = "nao_interativo"
    if _terminal_interativo():
        if not _confirma_digitando(q.id):
            print(MISMATCH, file=sys.stderr)
            return 2
        origin = "terminal_interativo"
    try:
        dec = reuso.record_answer(
            log,
            doc,
            analysis,
            key_ctx,
            question_id=args.pergunta,
            question_version=args.versao,
            obligations=chosen,
            by=args.por,
            on=today,
            note=args.nota,
            justification=args.justificativa,
            origin=origin,
        )
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    if dec.status == "confirmada":
        print(
            f"{dec.id}: decisão de {dec.by} para {dec.criterion_id} registrada em terminal "
            f"(pergunta {dec.question_id} v{dec.question_version}). Vale enquanto a chave do "
            "critério não mudar. O registro não autentica quem decidiu."
        )
    else:
        print(
            f"{dec.id}: decisão gravada como não confirmada (origem: nao_interativo). Ela não "
            f"muda nada até alguém rodar 'sdqe decidir --confirmar {dec.id}' num terminal."
        )
    return 0


def _confirm(
    log: Path,
    doc: object,
    analysis: AnalysisReport,
    key_ctx: reuso.KeyContext,
    decision_id: str,
    today: object,
) -> int:
    """CA-010, CA-031, CA-046: só num terminal, digitando o ID da pergunta da decisão."""
    target = next((d for d in reuso.load(log) if d.id == decision_id), None)
    if target is None:
        raise ConfigError(f"decisão {decision_id} não existe em {reuso.LOG_NAME}")
    if not _terminal_interativo():
        print("--confirmar só funciona num terminal interativo; nada foi gravado.", file=sys.stderr)
        return 2
    if not _confirma_digitando(target.question_id):
        print(MISMATCH, file=sys.stderr)
        return 2
    try:
        conf, _ = reuso.record_confirmation(
            log,
            doc,  # type: ignore[arg-type]
            analysis,
            key_ctx,
            decision_id=decision_id,
            on=today,  # type: ignore[arg-type]
        )
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    print(
        f"{conf.id}: decisão {decision_id} confirmada em terminal. Ela passa a valer na próxima "
        "análise. O registro não autentica quem confirmou."
    )
    return 0


def _exceptions(root: Path) -> int:
    """RF-006: histórico das exceções humanas, com o estado de cada uma."""
    project = Project.load(root)
    analysis = _latest_analysis(project)
    entries = reuso.load_entries(project.state_dir / reuso.LOG_NAME)
    rows = reuso.exception_history(entries, analysis)
    if not rows:
        print("Nenhuma decisão humana libera obrigações.")
        return 0
    for r in rows:
        print(r.line())
    print("A origem descreve o canal do registro; não autentica quem decidiu.")
    return 0


PAINEL_COMMANDS = frozenset({"ciclo", "analisar", "mutar", "mutar-spec"})


def _painel(root: Path, dados: Path | None, saida: Path | None, *, as_json: bool) -> int:
    """``sdqe painel`` (M5). Códigos: 0 gerado; 2 não gerado (D-DASH-07)."""
    res = painel.gerar(root, dados=dados, saida=saida)
    if as_json:
        print(json.dumps(res.como_json(), ensure_ascii=False))
    else:
        print("\n".join(res.linhas()))
    return 0 if res.generated else 2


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
    data, problems, avisos = painel.calcular_documento(root)
    for a in avisos:
        print(a)
    if problems:
        print("\n".join(problems))
        print("Documento não gravado: há violação de integridade ou de contrato")
        return 2
    path = out or root / ".sdqe" / "indicadores" / "indicators.v1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(indicadores.canonical_json(data), encoding="utf-8")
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


def _specify_tests(root: Path, sem_ia: bool, redo: set[str]) -> int:
    """P1 (D-TS-01/02): propõe a Test Spec dos critérios liberados pela última análise."""
    ctx = build_context(root, "especificar-testes", use_llm=not sem_ia)
    project = ctx.project
    analysis = _latest_analysis(project)
    doc = read_spec(project).document
    if doc.sha256 != analysis.spec_sha256:
        raise ConfigError("a spec mudou desde a última análise; rode 'sdqe analisar' antes")
    report = ctx.step(
        "test_spec", lambda: test_spec.propose(project, doc, analysis, ctx.llm, redo=redo)
    )
    if report is not None and report.errors:
        ctx.steps["test_spec"] = "parcial"
    manifest = ctx.finish(input_versions(project, doc.sha256))
    if report is None:
        for e in ctx.errors:
            print(f"Erro: {e.message}", file=sys.stderr)
        return 2
    for line in test_spec.summary_lines(report, test_spec.review_states(project, doc)):
        print(line)
    cfg = project.config.test_spec
    print(f"Test Spec: {cfg.file} · leitura: {cfg.markdown}")
    print(f"Execução: {manifest.run_id}")
    return 2 if report.errors else 0


def _approve_test_spec(root: Path, criteria: list[str], by: str, reason: str | None) -> int:
    """P1 (D-TS-03): ato humano; nenhum agente chama este comando por conta própria."""
    project = Project.load(root)
    doc = read_spec(project).document
    for rec in test_spec.approve(project, doc, criteria, by, reason):
        print(f"{rec.criterion_id}: Test Spec aprovada por {rec.approved_by}")
    return 0


def _recommend(root: Path) -> int:
    """P1 (D-TS-05): recomendações determinísticas; não mudam o código de saída do ciclo."""
    ctx = build_context(root, "recomendar", use_llm=False)
    doc = read_spec(ctx.project).document
    rep = ctx.step("recommendations", lambda: recomendacoes.recommend(ctx.project, doc))
    ctx.finish(input_versions(ctx.project, doc.sha256))
    if rep is None:
        for e in ctx.errors:
            print(f"Erro: {e.message}", file=sys.stderr)
        return 2
    md = ctx.run_dir / "RECOMENDACOES.md"
    md.write_text(recomendacoes.render_markdown(rep), encoding="utf-8")
    for line in recomendacoes.summary_lines(rep, md.relative_to(ctx.project.root)):
        print(line)
    return 0


def main(argv: list[str] | None = None) -> int:  # noqa: PLR0915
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
    if args.cmd == "painel":
        return _painel(root, args.dados, args.saida, as_json=args.json)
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
        if args.cmd == "excecoes":
            return _exceptions(root)
        if args.cmd == "aprovar-testes":
            return _approve_tests(root, args.arquivos, args.por)
        if args.cmd == "aprovar-suite":
            return _approve_suite(root, args.por)
        if args.cmd == "revisar-falha":
            return _review_failure(root, args)
        if args.cmd == "rastrear":
            return _trace(root, args)
        if args.cmd in P2_COMMANDS:
            return P2_COMMANDS[args.cmd](root, args)
        if args.cmd == "especificar-testes":
            return _specify_tests(root, args.sem_ia, set(args.refazer))
        if args.cmd == "aprovar-test-spec":
            return _approve_test_spec(root, args.criterios, args.por, args.motivo)
        if args.cmd == "recomendar":
            return _recommend(root)
        if args.cmd == "prd":
            ctx = build_context(root, "prd", use_llm=not args.sem_ia)
            manifest = run_prd(ctx)
        elif args.cmd == "ciclo":
            ctx = build_context(
                root, "ciclo", use_llm=not args.sem_ia, require_official=args.exigir_oficial
            )
            ctx.risk_gate = _risk_flag(ctx.project, args.gate_risco)
            ctx.semantic_disabled = args.sem_analise_semantica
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
    code = exit_code(ctx, manifest, require_official=bool(getattr(args, "exigir_oficial", False)))
    cfg = ctx.project.config.painel
    if args.cmd in PAINEL_COMMANDS and (args.painel or (cfg is not None and cfg.gerar_ao_final)):
        # D-DASH-07: a geração não muda o código de saída do comando de qualidade
        saida = ctx.project.root / (cfg.saida if cfg else ".sdqe/painel")
        print()
        print("\n".join(painel.gerar(root, saida=saida, recalcular=True).linhas()))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
