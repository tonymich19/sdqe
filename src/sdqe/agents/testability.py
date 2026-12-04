"""Classificação objetiva de testabilidade (perguntas fixas; a IA responde, o Python decide).

Perguntas fixas, iguais para todo critério:

1. O resultado esperado é identificável no texto? (trecho literal)
2. O resultado é observável por programa? (sim / não / parcial)
3. Por qual interface ele é observado? (api, funcao, arquivo, ui_web, visual_ou_fisico, outro)
4. A integração de testes configurada alcança essa interface? (decidido pelo Python)
5. A verificação exige julgamento humano? (ex.: aparência, legibilidade)
6. Há dependências externas? (serviço, hardware, pessoa)
7. O critério é parcialmente automatizável? (partes, cada uma automatizável ou não)
8. Há limites técnicos ou de ambiente? (ex.: diálogo do sistema operacional, impressora)

Saídas separadas: testabilidade conceitual (o critério, em tese) e capacidade atual (com a
integração e o ambiente configurados). Classes: ``automatico``, ``manual``, ``hibrido`` e
``indeterminado``. No híbrido, cada parte tem rastreabilidade própria. Aprovações humanas
vigentes são preservadas; quando a classificação nova difere, o impacto é registrado e a
aprovação não muda.
"""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe import approvals
from sdqe.adapters.base import TechAdapter
from sdqe.contracts import StepError
from sdqe.contracts.spec import SpecDocument
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.prd.parser import normalize
from sdqe.project import Project
from sdqe.redaction import redact

Interface = Literal["api", "funcao", "arquivo", "ui_web", "visual_ou_fisico", "outro"]
Kind = Literal["automatico", "manual", "hibrido", "indeterminado"]
QUESTIONS_VERSION = "4"

# Interfaces que as integrações de teste do SDQE alcançam hoje (executores de teste de
# código). UI web exige automação de navegador, que nenhuma integração configura.
REACHABLE: set[str] = {"api", "funcao", "arquivo"}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Part(_Strict):
    part: str = Field(min_length=1, description="trecho do critério")
    observable_by_program: bool
    interface: Interface


class Answers(_Strict):
    """Respostas da IA às perguntas fixas, para um critério."""

    criterion_id: str
    result_excerpt: str | None = Field(description="Q1: trecho literal do resultado, ou null")
    observable: Literal["sim", "nao", "parcial"] = Field(description="Q2")
    interface: Interface = Field(description="Q3: interface principal")
    human_judgment: bool = Field(description="Q5")
    human_judgment_reason: str | None = None
    external_dependencies: list[str] = Field(default=[], description="Q6")
    parts: list[Part] = Field(default=[], description="Q7: partes, quando o critério mistura")
    technical_limits: list[str] = Field(default=[], description="Q8: só limites de ambiente")
    spec_gaps: list[str] = Field(
        default=[], description="informação que a spec não define (não muda a classe)"
    )


class AnswerList(_Strict):
    criteria: list[Answers]


class PartTrace(_Strict):
    part: str
    kind: Literal["automatico", "manual"]
    reason: str


class TestabilityDecision(_Strict):
    criterion_id: str
    conceptual: Kind
    current: Kind
    reasons: list[str]
    adapter_reaches: bool
    parts: list[PartTrace] = []
    answers: Answers | None = None
    approved: str | None = None
    approval_impact: str | None = None


class TestabilityReport(_Strict):
    kind: Literal["testability"] = "testability"
    questions_version: str = QUESTIONS_VERSION
    adapter: str
    decisions: list[TestabilityDecision]
    errors: list[StepError] = []


PROMPT = """Responda, para CADA critério de aceite, às perguntas fixas abaixo. Não decida a
classificação: só responda. Use só o texto da especificação.
Q1 result_excerpt: copie literalmente o trecho do critério que diz o resultado esperado;
   null se não houver resultado verificável.
Q2 observable: o resultado pode ser conferido por um programa? "sim", "nao" ou "parcial".
Q3 interface: por onde o resultado é observado: "api" (HTTP), "funcao" (chamada de código),
   "arquivo", "ui_web" (página no navegador), "visual_ou_fisico" (aparência, impressão,
   papel, tela do sistema operacional) ou "outro".
Q5 human_judgment: a conferência exige julgamento humano (aparência, legibilidade,
   "parece correto")? Se sim, diga por quê em human_judgment_reason.
Q6 external_dependencies: só o que está FORA do sistema testado e não pode ser criado pelo
   próprio teste: serviço de terceiros (pagamento, e-mail), hardware ou uma pessoa. A própria
   aplicação, seu banco de dados, dados de teste e o navegador NÃO contam. Documento ou
   informação que falta à especificação também não: vai em spec_gaps.
Q7 parts: se o critério mistura partes observáveis por programa e partes que não são,
   liste cada parte (trecho do critério), se é observável por programa e sua interface.
Q8 technical_limits: SÓ limites de ambiente que impedem um programa de observar o resultado
   (diálogo do sistema, impressora, dispositivo físico). Informação que a especificação
   não define (formato, mensagem, arredondamento) NÃO é limite técnico: vai em spec_gaps.
spec_gaps: o que a especificação deixa indefinido e o teste precisaria saber.
ESPECIFICAÇÃO:
{spec}"""


def _decide(ans: Answers, crit_text: str, adapter_reaches_ui: bool) -> TestabilityDecision:
    reasons: list[str] = []
    reach = REACHABLE | ({"ui_web"} if adapter_reaches_ui else set())
    if ans.result_excerpt is None or normalize(ans.result_excerpt) not in normalize(crit_text):
        why = (
            "sem resultado identificável"
            if ans.result_excerpt is None
            else "o trecho de resultado citado não está no critério"
        )
        return TestabilityDecision(
            criterion_id=ans.criterion_id,
            conceptual="indeterminado",
            current="indeterminado",
            reasons=[why],
            adapter_reaches=False,
            answers=ans,
        )
    parts = [
        PartTrace(
            part=p.part,
            kind="automatico" if p.observable_by_program and p.interface in reach else "manual",
            reason=(
                f"observável por programa via {p.interface}"
                if p.observable_by_program and p.interface in reach
                else (
                    f"observável via {p.interface}, mas a integração não alcança"
                    if p.observable_by_program
                    else "não é observável por programa"
                )
            ),
        )
        for p in ans.parts
        if normalize(p.part) in normalize(crit_text)
    ]
    dropped = len(ans.parts) - len(parts)
    if dropped:
        reasons.append(f"{dropped} parte(s) citada(s) não estão no critério e foram ignoradas")
    conceptual_parts = {p.observable_by_program for p in ans.parts}
    if ans.observable == "parcial" or len(conceptual_parts) > 1:
        conceptual: Kind = "hibrido"
        reasons.append("parte do resultado é observável por programa e parte não")
    elif ans.observable == "nao" or ans.interface == "visual_ou_fisico":
        conceptual = "manual"
        reasons.append("resultado não observável por programa")
    elif ans.human_judgment:
        conceptual = "hibrido"
        reasons.append(f"exige julgamento humano: {ans.human_judgment_reason or 'sem motivo'}")
    else:
        conceptual = "automatico"
    reaches = ans.interface in reach
    if ans.spec_gaps:
        reasons.append("lacunas da spec (não mudam a classe): " + "; ".join(ans.spec_gaps))
    blocking = list(ans.technical_limits) + list(ans.external_dependencies)
    current: Kind = conceptual
    if conceptual == "automatico" and (not reaches or blocking):
        current = "manual"
        if not reaches:
            reasons.append(f"a integração configurada não alcança a interface '{ans.interface}'")
        if blocking:
            reasons.append("limites ou dependências: " + "; ".join(blocking))
    if conceptual == "hibrido":
        auto = [p for p in parts if p.kind == "automatico"]
        current = "hibrido" if auto else "manual"
        if not auto:
            reasons.append("nenhuma parte é automatizável com a integração atual")
    return TestabilityDecision(
        criterion_id=ans.criterion_id,
        conceptual=conceptual,
        current=current,
        reasons=reasons or ["resultado observável por programa pela integração configurada"],
        adapter_reaches=reaches,
        parts=parts,
        answers=ans,
    )


def classify(
    doc: SpecDocument,
    project: Project,
    adapter: TechAdapter,
    llm: StructuredLLM,
    *,
    adapter_reaches_ui: bool = False,
) -> TestabilityReport:
    crits = [{"requisito": r.id, "id": c.id, "texto": c.text} for r, c in doc.all_criteria()]
    errors: list[StepError] = []
    try:
        resp = llm.ask(
            redact(PROMPT.format(spec=json.dumps(crits, ensure_ascii=False, indent=1))),
            AnswerList,
            task="testabilidade",
        )
    except LLMError as exc:
        return TestabilityReport(
            adapter=adapter.name,
            decisions=[],
            errors=[StepError(step="testabilidade", code="ia_falhou", message=str(exc)[:300])],
        )
    texts = {c.id: c.text for _, c in doc.all_criteria()}
    by_id = {a.criterion_id: a for a in resp.criteria if a.criterion_id in texts}
    approved = approvals.valid_approvals(project, doc) or {}
    decisions: list[TestabilityDecision] = []
    for cid, text in texts.items():
        ans = by_id.get(cid)
        if ans is None:
            errors.append(
                StepError(step="testabilidade", code="sem_resposta", message=f"{cid} sem resposta")
            )
            dec = TestabilityDecision(
                criterion_id=cid,
                conceptual="indeterminado",
                current="indeterminado",
                reasons=["a IA não respondeu às perguntas deste critério"],
                adapter_reaches=False,
            )
        else:
            dec = _decide(ans, text, adapter_reaches_ui)
        rec = approved.get(cid)
        if rec is not None:
            impact = None
            if dec.current in ("automatico", "manual") and dec.current != rec.decided:
                impact = (
                    f"a classificação aprovada por {rec.approved_by} é '{rec.decided}' e a "
                    f"nova análise indica '{dec.current}'; a aprovação continua valendo até "
                    "uma pessoa revisar"
                )
            elif dec.current == "hibrido":
                impact = (
                    f"a aprovação de {rec.approved_by} ('{rec.decided}') vale para o critério "
                    "inteiro; a análise sugere separar as partes"
                )
            dec = dec.model_copy(update={"approved": rec.decided, "approval_impact": impact})
        decisions.append(dec)
    return TestabilityReport(adapter=adapter.name, decisions=decisions, errors=errors)


def summarize(report: TestabilityReport) -> list[str]:
    lines = [f"Testabilidade (perguntas v{report.questions_version}, integração {report.adapter}):"]
    for d in report.decisions:
        appr = f" · aprovado: {d.approved}" if d.approved else ""
        lines.append(
            f"  {d.criterion_id}: conceitual {d.conceptual}, atual {d.current}{appr} — "
            + "; ".join(d.reasons)[:200]
        )
        lines += [f"    parte [{p.kind}] {p.part[:80]}: {p.reason}" for p in d.parts]
        if d.approval_impact:
            lines.append(f"    impacto: {d.approval_impact}")
    return lines
