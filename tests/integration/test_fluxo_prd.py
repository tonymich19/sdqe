"""Fluxo PRD -> esclarecimento -> spec -> validação -> testes -> aprovação -> resultados.

IA SIMULADA: as respostas do Claude Code CLI vêm do ``FakeLLM`` (roteiro fixo). O que é
real: a leitura do PRD, das decisões e da spec, as regras de bloqueio, a gravação dos
arquivos, o pytest executando os testes gerados e a leitura dos roteiros manuais. Estes
testes provam as regras do SDQE, não a qualidade das perguntas de um modelo real nem o
fluxo de ponta a ponta com pessoas.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from sdqe.agents import test_generator
from sdqe.agents.prd_analysis import question_version
from sdqe.cli import main
from sdqe.contracts import (
    AnalysisReport,
    ClassificationApprovals,
    CoverageReport,
    ExecutionReport,
    GenerationReport,
    ImpactReport,
    ManualExecutionReport,
    PrdAnalysisReport,
    Severity,
)
from sdqe.pipeline import build_context, exit_code, run_cycle, run_prd, summarize
from sdqe.prd.parser import parse_prd
from sdqe.project import Project
from sdqe.spec.parser import parse_file

SENTINELA = "FRASE-SENTINELA-SO-DO-PRD"

PRD = f"""# PRD de exemplo (valores fictícios)

Contexto da loja de teste.

## RN-001 — Reserva limitada ao estoque
Uma reserva só pode ser feita se houver estoque suficiente.
Reservar exatamente o estoque disponível é permitido. {SENTINELA}

## RN-002 — Frete grátis
Clientes cadastrados com pedido de pelo menos 100 têm frete grátis.
O valor mínimo vale para pedidos em qualquer moeda.

## RN-003 — Mensagem de recusa
Quando o frete grátis for recusado, mostrar uma mensagem clara ao cliente.
"""

SPEC = """# Spec de exemplo (valores fictícios)

## RF-001 — Reserva limitada ao estoque

### Descrição
Uma reserva só pode ser feita se houver estoque suficiente.

### Origem no PRD
- RN-001

### Critérios de aceite
- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.
- CA-002: Ao reservar 5 unidades de um item com 5 em estoque, a reserva deve ser aceita.

## RF-002 — Frete grátis

### Descrição
Pedidos de clientes cadastrados com valor de pelo menos 100 têm frete grátis.

### Origem no PRD
- RN-002

### Critérios de aceite
- CA-003: Dado um cliente cadastrado, quando o pedido vale 100, então o frete é grátis.
- CA-004: Dado um cliente não cadastrado, quando o pedido vale 150, então o frete é cobrado.
"""

QUESTION_RN002 = {
    "rule_id": "RN-002",
    "category": "ambigua",
    "blocking": True,
    "question": "O mínimo de 100 é convertido de outras moedas ou vale o número em qualquer moeda?",
    "excerpt": "O valor mínimo vale para pedidos em qualquer moeda.",
}

CODE = {
    "CA-001": ("test_ca_001_recusa", "assert reservar(6, 5) is False"),
    "CA-002": ("test_ca_002_aceita", "assert reservar(5, 5) is True"),
    "CA-003": ("test_ca_003_gratis", "assert frete_gratis(100, True) is True"),
    "CA-004": ("test_ca_004_cobrado", "assert frete_gratis(150, False) is False"),
}


def gen_handler(prompt: str) -> dict[str, Any]:
    """Gerador simulado: propõe CA-004 como manual, salvo decisão humana em contrário."""
    req = json.loads(prompt.split("REQUISITO:\n", 1)[1].split("\n\nCONTEXTO", 1)[0])
    approved = dict(re.findall(r"(CA-\d+)=(automatico|manual)", prompt))
    code = "from app.estoque import frete_gratis, reservar\n"
    criteria: list[dict[str, Any]] = []
    for c in req["criterios"]:
        cid = c["id"]
        manual = approved.get(cid, "manual" if cid == "CA-004" else "automatico") == "manual"
        if manual:
            criteria.append(
                {
                    "criterion_id": cid,
                    "automatable": False,
                    "reason": "precisa conferir o valor cobrado na tela de pagamento",
                    "dependencies": ["ambiente de homologação", "cliente não cadastrado"],
                    "manual_script": {
                        "preconditions": ["cliente não cadastrado", "carrinho com pedido de 150"],
                        "steps": ["abrir o pagamento", "conferir a linha de frete"],
                        "expected": c["texto"],
                    },
                }
            )
            continue
        name, body = CODE[cid]
        code += f"\n\ndef {name}():\n    {body}\n"
        criteria.append(
            {
                "criterion_id": cid,
                "automatable": True,
                "reason": "chamada direta à função",
                "test_names": [name],
            }
        )
    return {"code": code, "criteria": criteria}


def _setup(app: Path, *, approval: bool = False) -> None:
    shutil.rmtree(app / "tests" / "sdqe")
    (app / "docs").mkdir()
    (app / "docs" / "prd.md").write_text(PRD, encoding="utf-8")
    (app / "spec" / "requisitos.md").write_text(SPEC, encoding="utf-8")
    cfg = json.loads((app / "sdqe.json").read_text("utf-8"))
    cfg["prd"] = {
        "path": "docs/prd.md",
        "decisions": "docs/decisoes-prd.md",
        "questions": "docs/prd-perguntas.json",
    }
    if approval:
        cfg["approval"] = {"file": "docs/aprovacoes.json", "approvers": ["Ana (QA)"]}
    (app / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")


def _llm(fake_llm, **over: Any):  # type: ignore[no-untyped-def]
    handlers: dict[str, Any] = {
        "analise_prd": {"questions": [QUESTION_RN002]},
        "analise_semantica": {"findings": []},
        "comparar_prd": {"findings": []},
        "gerar_testes": gen_handler,
    }
    handlers.update(over)
    return fake_llm(handlers)


def _cycle(app: Path, llm: Any):  # type: ignore[no-untyped-def]
    ctx = build_context(app, "ciclo", llm=llm)
    manifest = run_cycle(ctx)
    return ctx, manifest


def _version(question: dict[str, Any] = QUESTION_RN002) -> str:
    rule = parse_prd(PRD, "docs/prd.md").rule(str(question["rule_id"]))
    assert rule is not None
    return question_version(
        rule.id, rule.sha256, str(question["question"]), str(question["excerpt"])
    )


def _answer(
    app: Path, owner: str = "Maria (Produto)", rule: str = "RN-002", version: str | None = None
) -> None:
    (app / "docs" / "decisoes-prd.md").write_text(
        "# Decisões do PRD\n\n## DEC-001 — Moeda do mínimo\n"
        "- Pergunta: PQ-RN-002-01\n"
        f"- Regra: {rule}\n"
        f"- Versão: {version or _version()}\n"
        f"- Responsável: {owner}\n"
        "- Data: 2026-12-04\n"
        "- Resposta: o mínimo é 100 reais; pedidos em outra moeda são convertidos.\n",
        encoding="utf-8",
    )


# ------------------------------------------------------------------ etapas 1 e 2


def test_duvida_do_prd_e_registrada_antes_da_spec_e_partes_claras_seguem(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    bogus = {**QUESTION_RN002, "rule_id": "RN-001", "excerpt": "texto que não está no PRD"}
    llm = _llm(fake_llm, analise_prd={"questions": [QUESTION_RN002, bogus]})

    # Etapa 1: o SDQE analisa o PRD e mostra a pergunta com o trecho e a linha.
    ctx = build_context(app_python, "prd", llm=llm)
    manifest = run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert [q.id for q in prd.questions] == ["PQ-RN-002-01"]
    q = prd.questions[0]
    assert q.severity is Severity.CRITICAL
    assert q.excerpt == QUESTION_RN002["excerpt"]
    assert q.line == 11  # linha do trecho no PRD, calculada pelo SDQE
    assert q.status == "aberta"
    assert any(e.code == "pergunta_descartada" for e in prd.errors)  # trecho inventado
    assert prd.pending_rules == ["RN-002"]
    assert prd.ready_rules == ["RN-001", "RN-003"]  # as regras claras seguem
    assert prd.premature_spec == ["RF-002"]  # spec escrita antes da resposta
    assert exit_code(ctx, manifest) == 1
    text = summarize(ctx, manifest)
    assert f"PQ-RN-002-01 (RN-002, linha 11, versão {_version()})" in text
    assert 'trecho: "O valor mínimo vale para pedidos em qualquer moeda."' in text
    saved = json.loads((app_python / "docs" / "prd-perguntas.json").read_text("utf-8"))
    assert saved["kind"] == "prd_questions"

    # Etapas 3 e 4: a parte escrita antes do esclarecimento é Critical; a parte clara segue.
    llm.prompts.clear()
    ctx, _m = _cycle(app_python, llm)
    analysis = ctx.reports["analysis"]
    assert isinstance(analysis, AnalysisReport)
    early = [a for a in analysis.alerts if a.code == "ESCRITA_ANTES_DO_ESCLARECIMENTO"]
    assert len(early) == 1
    assert early[0].severity is Severity.CRITICAL
    assert early[0].prd_reference is not None
    assert early[0].prd_reference.excerpt == QUESTION_RN002["excerpt"]
    assert analysis.blocked_criteria == ["CA-003", "CA-004"]
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    assert [f.requirement_id for f in gen.files] == ["RF-001"]
    assert not any(t == "gerar_testes:RF-002" for t, _ in llm.prompts)
    assert not any(t == "analise_prd" for t, _ in llm.prompts)  # PRD igual: nada a refazer

    # Uma "resposta" sem pessoa responsável não vale: a dúvida continua aberta.
    _answer(app_python, owner="")
    ctx = build_context(app_python, "prd", llm=llm)
    run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert prd.pending_rules == ["RN-002"]
    assert any(e.code == "decisao_incompleta" for e in prd.errors)

    # Etapa 2: a pessoa responsável respondeu e o time registrou a decisão vinculada.
    _answer(app_python)
    llm.prompts.clear()
    ctx, manifest = _cycle(app_python, llm)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert prd.pending_rules == []
    assert prd.questions[0].status == "respondida"
    assert prd.questions[0].decision_id == "DEC-001"
    assert {r.rule_id: r.status for r in prd.rules}["RN-002"] == "esclarecida"
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    assert {f.requirement_id for f in gen.files} == {"RF-001", "RF-002"}
    comparison = [p for t, p in llm.prompts if t == "comparar_prd"]
    assert "o mínimo é 100 reais" in comparison[0]  # a decisão entra na comparação


def test_decisao_antiga_nao_responde_pergunta_nova(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _setup(app_python)
    _answer(app_python)
    llm = _llm(fake_llm)
    run_prd(build_context(app_python, "prd", llm=llm))
    prd_file = app_python / "docs" / "prd.md"
    prd_file.write_text(PRD.replace("qualquer moeda", "qualquer moeda e país"), "utf-8")
    other = {**QUESTION_RN002, "excerpt": "qualquer moeda e país", "question": "Que países?"}
    llm2 = _llm(fake_llm, analise_prd={"questions": [other]})
    ctx = build_context(app_python, "prd", llm=llm2)
    run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert [q.id for q in prd.questions] == ["PQ-RN-002-02"]  # numeração continua
    assert prd.questions[0].status == "aberta"
    assert prd.pending_rules == ["RN-002"]
    assert any(e.code == "decisao_sem_pergunta" for e in prd.errors)
    assert "DEC-001" in json.dumps([p for t, p in llm2.prompts if t == "analise_prd"])


def test_decisao_so_responde_com_pergunta_regra_e_versao_que_conferem(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    """Regressão do ensaio de 04/12 (invoice-application): o arquivo de perguntas se perdeu,
    a numeração recomeçou e a DEC-001, escrita para a pergunta antiga sobre phone e address,
    fechou em silêncio uma pergunta nova sobre name só porque o ID PQ-RN-001-01 coincidia."""
    _setup(app_python)
    _answer(app_python)
    ctx = build_context(app_python, "prd", llm=_llm(fake_llm))
    run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert prd.questions[0].status == "respondida"  # vínculo completo confere

    # O arquivo de perguntas se perde e a IA faz outra pergunta, que recebe o mesmo ID.
    (app_python / "docs" / "prd-perguntas.json").unlink()
    other = {**QUESTION_RN002, "question": "O frete grátis vale para retirada na loja?"}
    ctx = build_context(app_python, "prd", llm=_llm(fake_llm, analise_prd={"questions": [other]}))
    run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert [q.id for q in prd.questions] == ["PQ-RN-002-01"]  # mesmo ID reutilizado
    assert prd.questions[0].status == "aberta"  # mas a DEC-001 não responde a pergunta nova
    assert prd.pending_rules == ["RN-002"]
    assert [e.code for e in prd.errors] == ["vinculo_nao_confere"]
    assert "versão citada" in prd.errors[0].message

    # Versão certa, regra errada: também não confere.
    _answer(app_python, rule="RN-001", version=_version(other))
    ctx = build_context(app_python, "prd", llm=_llm(fake_llm))
    run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert prd.questions[0].status == "aberta"
    assert "regra citada RN-001" in prd.errors[0].message

    # Sem regra ou sem versão, a decisão também não fecha a pergunta.
    (app_python / "docs" / "decisoes-prd.md").write_text(
        "## DEC-001 — Frete\n- Pergunta: PQ-RN-002-01\n- Responsável: Maria\n- Resposta: vale.\n",
        encoding="utf-8",
    )
    ctx = build_context(app_python, "prd", llm=_llm(fake_llm))
    run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert prd.questions[0].status == "aberta"

    # Com pergunta, regra e versão atuais, a pergunta nova é respondida.
    _answer(app_python, version=_version(other))
    ctx = build_context(app_python, "prd", llm=_llm(fake_llm))
    run_prd(ctx)
    prd = ctx.reports["prd_analysis"]
    assert isinstance(prd, PrdAnalysisReport)
    assert prd.questions[0].status == "respondida"
    assert prd.pending_rules == []


def test_sem_ia_regra_nova_fica_nao_analisada(app_python: Path) -> None:
    _setup(app_python)
    assert main(["--projeto", str(app_python), "prd", "--sem-ia"]) == 2


# ------------------------------------------------------------------ etapa 4


def test_comparacao_spec_prd_aponta_divergencias_com_trecho(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    _answer(app_python)
    findings = [
        {
            "category": "CONTRADICAO",
            "requirement_id": "RF-001",
            "criterion_id": "CA-002",
            "rule_id": "RN-001",
            "prd_excerpt": "Reservar exatamente o estoque disponível é permitido.",
            "message": "Exemplo de contradição para o teste.",
        },
        {
            "category": "ACRESCIMO_SEM_RESPALDO",
            "requirement_id": "RF-002",
            "criterion_id": "CA-004",
            "rule_id": "RN-002",
            "message": "O PRD não fala de cliente não cadastrado.",
        },
        {
            "category": "OMISSAO",
            "requirement_id": "RF-002",
            "rule_id": "RN-002",
            "prd_excerpt": "pedidos em outra moeda são convertidos",
            "message": "A spec não diz que outras moedas são convertidas.",
        },
        {
            "category": "OMISSAO",
            "requirement_id": "RF-001",
            "rule_id": "RN-001",
            "prd_excerpt": "trecho que não existe",
            "message": "descartar",
        },
    ]
    llm = _llm(fake_llm, comparar_prd={"findings": findings})
    ctx, manifest = _cycle(app_python, llm)
    analysis = ctx.reports["analysis"]
    assert isinstance(analysis, AnalysisReport)
    assert analysis.prd_comparison == "executada"
    by_code = {a.code: a for a in analysis.alerts if a.source == "comparacao_prd"}
    contra = by_code["CONTRADICAO"]
    assert contra.severity is Severity.CRITICAL
    assert contra.location.criterion_id == "CA-002"
    assert contra.prd_reference is not None
    assert contra.prd_reference.line == 7
    assert by_code["ACRESCIMO_SEM_RESPALDO"].severity is Severity.CRITICAL
    omission = by_code["OMISSAO"]
    assert omission.severity is Severity.WARNING
    assert omission.prd_reference is not None
    assert omission.prd_reference.excerpt == "pedidos em outra moeda são convertidos"
    assert by_code["REGRA_SEM_SPEC"].prd_reference.rule_id == "RN-003"  # type: ignore[union-attr]
    assert any(e.code == "alerta_semantico_descartado" for e in analysis.errors)
    # Critical bloqueia só o critério afetado; os demais seguem.
    assert analysis.blocked_criteria == ["CA-002", "CA-004"]
    assert analysis.blocked_requirements == []
    prompts = {t: p for t, p in llm.prompts if t.startswith("gerar_testes")}
    assert '"CA-001"' in prompts["gerar_testes:RF-001"]
    assert '"CA-002"' not in prompts["gerar_testes:RF-001"]
    assert '"CA-004"' not in prompts["gerar_testes:RF-002"]
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert (
        cov.summary
        == "2 de 2 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial); 0 para avaliação humana; 2 bloqueados por alerta Critical"
    )
    assert exit_code(ctx, manifest) == 1
    assert 'PRD RN-001, linha 7: "Reservar exatamente' in summarize(ctx, manifest)


# ------------------------------------------------------------------ etapa 5


def test_testes_vem_so_da_spec_validada(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _setup(app_python)
    _answer(app_python)
    llm = _llm(fake_llm)
    ctx, _m = _cycle(app_python, llm)
    gen = ctx.reports["generation"]
    analysis = ctx.reports["analysis"]
    assert isinstance(gen, GenerationReport)
    assert isinstance(analysis, AnalysisReport)
    assert gen.spec_sha256 == analysis.spec_sha256
    gen_prompts = [p for t, p in llm.prompts if t.startswith("gerar_testes")]
    assert gen_prompts
    assert all(SENTINELA not in p for p in gen_prompts)  # o PRD nunca alimenta os testes
    assert any(SENTINELA in p for t, p in llm.prompts if t == "comparar_prd")

    # Uma análise de outra versão da spec não autoriza gerar testes.
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(SPEC.replace("6 unidades", "7 unidades"), encoding="utf-8")
    project = Project.load(app_python)
    doc = parse_file(spec).document
    with pytest.raises(ValueError, match="outra versão da spec"):
        test_generator.generate(doc, analysis, project, ctx.adapter, llm)


# ------------------------------------------------------------------ etapas 6 e 7


def test_aprovacao_da_classificacao_e_resultados_manuais_separados(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm, capsys
) -> None:
    _setup(app_python, approval=True)
    _answer(app_python)
    root = str(app_python)
    llm = _llm(fake_llm)

    # Proposta: CA-004 manual com motivo e dependências; tudo aguardando aprovação.
    ctx, manifest = _cycle(app_python, llm)
    gen = ctx.reports["generation"]
    assert isinstance(gen, GenerationReport)
    prop = {p.criterion_id: p for p in gen.proposals}
    assert prop["CA-004"].proposed == "manual"
    assert prop["CA-004"].dependencies == ["ambiente de homologação", "cliente não cadastrado"]
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert cov.pending_approval == ["CA-001", "CA-002", "CA-003", "CA-004"]
    assert exit_code(ctx, manifest) == 1
    script = app_python / "testes-manuais" / "CA-004.md"
    body = script.read_text("utf-8")
    for section in (
        "## Condições iniciais",
        "## Passos",
        "## Resultado esperado",
        "- Resultado observado:",
        "- Evidência:",
    ):
        assert section in body

    # Só pessoa designada aprova; correção sem motivo é recusada.
    assert main(["--projeto", root, "aprovar", "CA-001", "--por", "Beto"]) == 2
    assert (
        main(["--projeto", root, "aprovar", "CA-004", "--tipo", "automatico", "--por", "Ana (QA)"])
        == 2
    )
    assert (
        main(["--projeto", root, "aprovar", "CA-001", "CA-002", "CA-003", "--por", "Ana (QA)"]) == 0
    )
    capsys.readouterr()
    assert main(["--projeto", root, "aprovar", "CA-004", "--por", "Ana (QA)"]) == 0
    assert "CA-004: classificação manual, registrada por Ana (QA)" in capsys.readouterr().out
    saved = ClassificationApprovals.model_validate_json(
        (app_python / "docs" / "aprovacoes.json").read_text("utf-8")
    )
    assert [(r.criterion_id, r.decided, r.corrected) for r in saved.records] == [
        ("CA-001", "automatico", False),
        ("CA-002", "automatico", False),
        ("CA-003", "automatico", False),
        ("CA-004", "manual", False),
    ]
    assert all(r.approved_by == "Ana (QA)" for r in saved.records)

    # Resultados separados: automáticos no execution.json; o manual aguarda a pessoa.
    ctx, manifest = _cycle(app_python, llm)
    cov = ctx.reports["coverage"]
    ex = ctx.reports["execution"]
    man = ctx.reports["manual_execution"]
    assert isinstance(cov, CoverageReport)
    assert isinstance(ex, ExecutionReport)
    assert isinstance(man, ManualExecutionReport)
    assert cov.pending_approval == []
    assert (
        cov.summary
        == "3 de 3 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial); 1 para avaliação humana"
    )
    assert cov.manual_summary == (
        "1 cenários manuais: 0 passaram, 0 falharam, 1 aguardando execução humana"
    )
    assert {i for r in ex.results for i in r.criterion_ids} == {"CA-001", "CA-002", "CA-003"}
    assert [(r.criterion_id, r.status) for r in man.results] == [("CA-004", "pendente")]
    assert exit_code(ctx, manifest) == 0
    out = summarize(ctx, manifest)
    assert "Cobertura automática: 3 de 3" in out
    assert "Testes manuais: 1 cenários manuais" in out

    # A pessoa registra "passou" sem evidência: o resultado não vale.
    filled = body.replace("- Situação: pendente", "- Situação: passou").replace(
        "- Resultado observado:", "- Resultado observado: frete de 15 cobrado"
    )
    script.write_text(filled, encoding="utf-8")
    ctx, manifest = _cycle(app_python, llm)
    man = ctx.reports["manual_execution"]
    assert isinstance(man, ManualExecutionReport)
    assert man.results[0].status == "invalido"
    assert "evidência" in (man.results[0].message or "")
    assert exit_code(ctx, manifest) == 1

    filled = filled.replace("- Evidência:", "- Evidência: captura-ca-004.png").replace(
        "- Executado por:", "- Executado por: Ana (QA)"
    )
    script.write_text(filled, encoding="utf-8")
    ctx, manifest = _cycle(app_python, llm)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert (
        cov.manual_summary
        == "1 cenários manuais: 1 passaram, 0 falharam, 0 aguardando execução humana"
    )
    assert (
        cov.summary
        == "3 de 3 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial); 1 para avaliação humana"
    )
    assert exit_code(ctx, manifest) == 0

    # Correção da classificação: CA-004 passa a automático, com motivo registrado.
    assert (
        main(
            [
                "--projeto",
                root,
                "aprovar",
                "CA-004",
                "--tipo",
                "automatico",
                "--motivo",
                "dá para verificar o valor do frete pela função",
                "--por",
                "Ana (QA)",
            ]
        )
        == 0
    )
    llm.prompts.clear()
    ctx, manifest = _cycle(app_python, llm)
    prompt = next(p for t, p in llm.prompts if t == "gerar_testes:RF-002")
    assert "CA-004=automatico" in prompt  # a decisão humana manda na geração
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert (
        cov.summary
        == "4 de 4 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial); 0 para avaliação humana"
    )
    assert cov.manual_summary is None

    # Mudar o critério expira a aprovação.
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(SPEC.replace("vale 150", "vale 160"), encoding="utf-8")
    ctx, manifest = _cycle(app_python, llm)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert cov.pending_approval == ["CA-004"]


def test_roteiro_preenchido_fica_desatualizado_quando_o_criterio_muda(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    _answer(app_python)
    llm = _llm(fake_llm)
    _cycle(app_python, llm)
    script = app_python / "testes-manuais" / "CA-004.md"
    filled = (
        script.read_text("utf-8")
        .replace("- Situação: pendente", "- Situação: falhou")
        .replace("- Resultado observado:", "- Resultado observado: frete grátis aplicado")
        .replace("- Evidência:", "- Evidência: video.mp4")
        .replace("- Executado por:", "- Executado por: Ana")
    )
    script.write_text(filled, encoding="utf-8")
    ctx, manifest = _cycle(app_python, llm)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    fail = [f for f in cov.failures if f.kind == "manual"]
    assert [(f.criterion_id, f.origin) for f in fail] == [("CA-004", "codigo")]
    assert exit_code(ctx, manifest) == 1

    # O critério muda: o roteiro novo substitui o antigo, que vai para o histórico.
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(SPEC.replace("vale 150", "vale 160"), encoding="utf-8")
    ctx, _m = _cycle(app_python, llm)
    assert "vale 160" in script.read_text("utf-8")
    assert "- Situação: pendente" in script.read_text("utf-8")
    old = list((app_python / "testes-manuais" / "historico").glob("CA-004-*.md"))
    assert len(old) == 1
    assert "frete grátis aplicado" in old[0].read_text("utf-8")


def test_configuracao_do_roteiro_vale_so_para_o_teste_e_exige_ambiente_usado(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    _answer(app_python)
    cfg = json.loads((app_python / "sdqe.json").read_text("utf-8"))
    cfg["manual_settings"] = {"CA-004": "Papel A4, orientação retrato"}
    (app_python / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    llm = _llm(fake_llm)
    _cycle(app_python, llm)
    script = app_python / "testes-manuais" / "CA-004.md"
    body = script.read_text("utf-8")
    assert "## Configuração definida para esta execução" in body
    assert "Papel A4, orientação retrato" in body
    assert "não é requisito do produto" in body
    assert "- Ambiente usado:" in body
    spec_text = (app_python / "spec" / "requisitos.md").read_text("utf-8")
    assert "A4" not in spec_text  # a configuração não vira requisito

    # Sem o ambiente usado, o resultado não vale.
    filled = (
        body.replace("- Situação: pendente", "- Situação: passou")
        .replace("- Resultado observado:", "- Resultado observado: frete de 15 cobrado")
        .replace("- Evidência:", "- Evidência: captura.png")
        .replace("- Executado por:", "- Executado por: Ana (QA)")
    )
    script.write_text(filled, encoding="utf-8")
    ctx, _m = _cycle(app_python, llm)
    man = ctx.reports["manual_execution"]
    assert isinstance(man, ManualExecutionReport)
    assert man.results[0].status == "invalido"
    assert "ambiente usado" in (man.results[0].message or "")

    filled = filled.replace("- Ambiente usado:", "- Ambiente usado: Chrome 131, escala 100%")
    script.write_text(filled, encoding="utf-8")
    ctx, _m = _cycle(app_python, llm)
    man = ctx.reports["manual_execution"]
    assert isinstance(man, ManualExecutionReport)
    assert man.results[0].status == "passou"
    assert man.results[0].environment == "Chrome 131, escala 100%"

    # Outra configuração: o resultado anterior não vale para ela; vai para o histórico.
    cfg["manual_settings"] = {"CA-004": "Papel Carta, orientação paisagem"}
    (app_python / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    ctx, _m = _cycle(app_python, llm)
    man = ctx.reports["manual_execution"]
    assert isinstance(man, ManualExecutionReport)
    assert man.results[0].status == "pendente"
    assert "Papel Carta" in script.read_text("utf-8")
    old = list((app_python / "testes-manuais" / "historico").glob("CA-004-*.md"))
    assert len(old) == 1
    assert "Chrome 131" in old[0].read_text("utf-8")


def test_origem_da_falha_e_revalidacao_apos_mudanca_no_prd(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    _answer(app_python)
    (app_python / "app" / "estoque.py").write_text(
        "def reservar(q, e):\n    return q < e\n\n\ndef frete_gratis(v, c):\n"
        "    return c and v >= 100\n",
        encoding="utf-8",
    )
    llm = _llm(fake_llm)
    ctx, _manifest = _cycle(app_python, llm)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert [(f.criterion_id, f.origin) for f in cov.failures] == [("CA-002", "codigo")]
    assert "rodar de novo os testes de CA-002" in cov.failures[0].recheck[0]

    # Com alerta de clareza no critério, a origem provável passa a ser a spec.
    ambiguous = {
        "findings": [
            {
                "category": "detalhe_em_aberto",
                "requirement_id": "RF-001",
                "criterion_id": "CA-002",
                "message": "Não diz se a reserva consome o estoque inteiro.",
            }
        ]
    }
    llm2 = _llm(fake_llm, analise_semantica=ambiguous)
    ctx, _m = _cycle(app_python, llm2)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert [(f.criterion_id, f.origin) for f in cov.failures] == [("CA-002", "spec")]
    assert "validar a spec de novo" in cov.failures[0].recheck

    # Spec mudou sem regenerar os testes (--sem-ia): a falha aponta para o teste.
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(
        SPEC.replace("5 unidades de um item com 5", "5 unidades de um item com 6"), "utf-8"
    )
    ctx = build_context(app_python, "ciclo", use_llm=False)
    run_cycle(ctx, generate=False)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert [(f.criterion_id, f.origin) for f in cov.failures] == [("CA-002", "teste")]

    # Mudança só no PRD: os critérios das partes que vieram da regra são revalidados.
    prd = app_python / "docs" / "prd.md"
    prd.write_text(PRD.replace("pelo menos 100", "pelo menos 120"), encoding="utf-8")
    llm3 = _llm(fake_llm, analise_prd={"questions": []})
    ctx, _m = _cycle(app_python, llm3)
    imp = ctx.reports["impact"]
    assert isinstance(imp, ImpactReport)
    assert imp.prd_rules_changed == ["RN-002"]
    assert imp.criteria_to_revalidate == ["CA-003", "CA-004"]
    assert any(t == "analise_prd" for t, _ in llm3.prompts)  # a regra alterada é reanalisada
    # Só a RN-002 é revisada, mas as outras regras vão como contexto, para que uma
    # contradição entre a regra alterada e uma regra intacta possa ser apontada
    # (bug achado no invoice-application: EUR na RN-008 contra "só USD" na RN-016).
    prd_prompt = next(p for t, p in llm3.prompts if t == "analise_prd")
    revisar, contexto = prd_prompt.split("OUTRAS REGRAS DO PRD", 1)
    assert '"RN-002"' in revisar
    assert '"RN-001"' not in revisar
    assert '"RN-001"' in contexto.split("DECISÕES")[0]
    assert any(t == "comparar_prd" for t, _ in llm3.prompts)  # e a spec é comparada de novo
    assert ctx.reports["analysis"].prd_sha256 != imp.previous.prd_sha256  # type: ignore[union-attr]


# ------------------------------------------------------------------ sem PRD (opcional)


def test_sem_prd_valida_so_a_spec_e_encaminha_so_o_criterio_com_lacuna(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    shutil.rmtree(app_python / "tests" / "sdqe")
    (app_python / "spec" / "requisitos.md").write_text(SPEC, encoding="utf-8")
    gap = {
        "criteria": [
            {"criterion_id": c, "result_excerpt": r, "undefined_terms": t, "contradicts": []}
            for c, r, t in (
                ("CA-001", "a reserva deve ser recusada", []),
                ("CA-002", "a reserva deve ser aceita", []),
                ("CA-003", "o frete é grátis", [{"term": "100", "why": "Não diz a moeda."}]),
                ("CA-004", "o frete é cobrado", []),
            )
        ]
    }
    llm = fake_llm(
        {
            "analise_semantica": gap,
            "gerar_testes": gen_handler,
        }
    )
    ctx, manifest = _cycle(app_python, llm)
    analysis = ctx.reports["analysis"]
    assert isinstance(analysis, AnalysisReport)
    assert analysis.prd_comparison == "nao_aplicavel"
    assert "prd_analysis" not in manifest.steps
    assert not any(a.source == "comparacao_prd" for a in analysis.alerts)
    # Só o critério com lacuna é encaminhado e bloqueado; os demais seguem.
    assert [c.criterion_id for c in analysis.clarifications] == ["CA-003"]
    assert '"100"' in analysis.clarifications[0].question
    assert analysis.clarifications[0].excerpt.startswith("Dado um cliente cadastrado")
    assert analysis.blocked_criteria == ["CA-003"]
    prompts = {t: p for t, p in llm.prompts if t.startswith("gerar_testes")}
    assert set(prompts) == {"gerar_testes:RF-001", "gerar_testes:RF-002"}
    assert '"CA-003"' not in prompts["gerar_testes:RF-002"]
    assert '"CA-004"' in prompts["gerar_testes:RF-002"]
    assert manifest.status.value == "completa"  # a falta de PRD não bloqueia o fluxo
    text = summarize(ctx, manifest)
    assert "Comparação com PRD: não aplicável" in text
    assert "Esclarecer CA-003" in text


def test_parte_testada_nao_faz_o_criterio_inteiro_aparecer_como_validado(  # type: ignore[no-untyped-def]
    app_python: Path, fake_llm
) -> None:
    """[04/12, pedido do Tony] Regressão do CA-012 ("permitted details") e do CA-004 ("valid
    email format"): o teste dos casos inequívocos passa, mas a fronteira não escrita deixa o
    critério como teste parcial, fora da contagem de completamente cobertos."""
    shutil.rmtree(app_python / "tests" / "sdqe")
    (app_python / "spec" / "requisitos.md").write_text(SPEC, encoding="utf-8")

    def review(open_term: bool) -> dict[str, Any]:
        crits = []
        for c, r in (
            ("CA-001", "a reserva deve ser recusada"),
            ("CA-002", "a reserva deve ser aceita"),
            ("CA-003", "o frete é grátis"),
            ("CA-004", "o frete é cobrado"),
        ):
            chk: dict[str, Any] = {
                "criterion_id": c,
                "result_excerpt": r,
                "undefined_terms": [],
                "contradicts": [],
            }
            if c == "CA-003" and open_term:
                chk["open_boundary_terms"] = [
                    {
                        "term": "cliente cadastrado",
                        "clear_cases": "cliente com cadastro completo e ativo é cadastrado",
                        "open_question": "Cadastro incompleto conta como cadastrado?",
                    }
                ]
            crits.append(chk)
        return {"criteria": crits}

    llm = fake_llm({"analise_semantica": review(True), "gerar_testes": gen_handler})
    ctx, manifest = _cycle(app_python, llm)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    ca003 = next(c for r in cov.requirements for c in r.criteria if c.criterion_id == "CA-003")
    assert ca003.tests
    assert all(t.outcome.value == "passou" for t in ca003.tests)
    assert ca003.status == "coberto_parcial"
    assert ca003.open_parts == ["cliente cadastrado"]
    assert cov.partial_criteria == ["CA-003"]
    assert cov.automatable_with_test == 2  # CA-003 não entra na contagem de completos
    assert cov.summary.startswith(
        "2 de 3 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial); 1 com teste parcial"
    )
    assert "CA-003" not in cov.uncovered_criteria
    assert "teste parcial" in summarize(ctx, manifest)

    # Com a fronteira escrita na spec, o mesmo teste passa a cobrir o critério inteiro.
    llm2 = fake_llm({"analise_semantica": review(False), "gerar_testes": gen_handler})
    ctx, _m = _cycle(app_python, llm2)
    cov = ctx.reports["coverage"]
    assert isinstance(cov, CoverageReport)
    assert cov.partial_criteria == []
    assert cov.automatable_with_test == 3
