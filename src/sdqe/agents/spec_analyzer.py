"""Agente 1 — Analisador da Especificação (RF01).

Fronteira (escolha de implementação):

* Verificações estruturais são determinísticas, feitas em Python.
* A revisão semântica (ambiguidade, contradição, informação essencial ausente) é
  pedida ao Claude Code CLI. O modelo escolhe apenas a *categoria*; a severidade é
  derivada da categoria por regra fixa que segue a semântica aprovada:
  informação essencial ausente ou contradição -> ``Critical``; possível ambiguidade
  -> ``Warning``; sugestão de clareza -> ``Info``.
* Alertas do modelo que citem requisitos ou critérios inexistentes são descartados e
  contados em ``errors``; a localização (linha) é sempre calculada pelo SDQE.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.contracts import Alert, AnalysisReport, Location, Severity, SpecDocument, StepError
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.spec.parser import ParseIssue, ParseResult

_ISSUE_SEVERITY: dict[str, Severity] = {
    "REQ_SEM_TITULO": Severity.WARNING,
    "REQ_ID_FORA_DO_PADRAO": Severity.WARNING,
    "SECAO_DESCONHECIDA": Severity.INFO,
    "CA_SEM_IDENTIFICADOR": Severity.WARNING,
    "CA_ID_FORA_DO_PADRAO": Severity.WARNING,
}

SemanticCategory = Literal[
    "INFORMACAO_ESSENCIAL_AUSENTE",
    "CONTRADICAO",
    "CRITERIO_SEM_CONDICAO_OU_RESULTADO",
    "AMBIGUIDADE",
    "SUGESTAO_CLAREZA",
]

CATEGORY_SEVERITY: dict[str, Severity] = {
    "INFORMACAO_ESSENCIAL_AUSENTE": Severity.CRITICAL,
    "CONTRADICAO": Severity.CRITICAL,
    "CRITERIO_SEM_CONDICAO_OU_RESULTADO": Severity.CRITICAL,
    "AMBIGUIDADE": Severity.WARNING,
    "SUGESTAO_CLAREZA": Severity.INFO,
}


class SemanticFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: SemanticCategory
    requirement_id: str = Field(description="ID exato do requisito, ex.: RF-001")
    criterion_id: str | None = Field(
        default=None, description="ID exato do critério, ex.: CA-002, ou null"
    )
    message: str = Field(description="Problema em uma ou duas frases, em português")
    suggestion: str | None = Field(
        default=None,
        description="Pergunta ou reescrita sugerida; nunca invente valores de negócio",
    )


class SemanticReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    findings: list[SemanticFinding]


PROMPT = """Você é o Agente 1 do SDQE, revisor de especificações escritas para SDD.
Analise SOMENTE os requisitos do JSON abaixo e aponte problemas que afetem a criação de
testes automatizados confiáveis. Categorias:
- INFORMACAO_ESSENCIAL_AUSENTE: falta dado sem o qual não há teste confiável
  (ex.: valor limite não informado, termo vago como "rápido" ou "razoável").
- CONTRADICAO: regras ou critérios incompatíveis entre si.
- CRITERIO_SEM_CONDICAO_OU_RESULTADO: critério sem condição ou sem resultado esperado.
- AMBIGUIDADE: mais de uma leitura possível, mas ainda dá para testar a leitura provável.
- SUGESTAO_CLAREZA: melhoria de redação que não impede entender a regra.
Regras: use exatamente os IDs existentes; não invente valores de negócio (limites,
idades, percentuais) nem nas sugestões; formule a dúvida como pergunta. Se não houver
problema, devolva lista vazia. Responda em português.

ESPECIFICAÇÃO:
{spec}
"""


def _structural(doc: SpecDocument, issues: tuple[ParseIssue, ...]) -> list[Alert]:
    alerts: list[Alert] = []

    def add(
        sev: Severity,
        code: str,
        msg: str,
        line: int | None,
        req: str | None = None,
        ca: str | None = None,
        suggestion: str | None = None,
    ) -> None:
        alerts.append(
            Alert(
                id="",
                severity=sev,
                code=code,
                message=msg,
                location=Location(line=line, requirement_id=req, criterion_id=ca),
                source="estrutural",
                suggestion=suggestion,
            )
        )

    for issue in issues:
        add(
            _ISSUE_SEVERITY.get(issue.code, Severity.WARNING),
            issue.code,
            issue.message,
            issue.line,
            issue.requirement_id,
            issue.criterion_id,
        )
    if not doc.requirements:
        add(
            Severity.CRITICAL,
            "SEM_REQUISITOS",
            "Nenhum requisito no formato 'RF-000 — Título' ou 'RNF-000 — Título' foi encontrado.",
            1,
        )
    req_count = Counter(r.id for r in doc.requirements)
    ca_owner: dict[str, list[str]] = {}
    for r in doc.requirements:
        for c in r.criteria:
            ca_owner.setdefault(c.id, []).append(r.id)
    for r in doc.requirements:
        if req_count[r.id] > 1:
            add(
                Severity.CRITICAL,
                "REQ_ID_DUPLICADO",
                f"O identificador {r.id} aparece {req_count[r.id]} vezes no documento.",
                r.line,
                r.id,
            )
        if not r.has_description_section or not r.description.strip():
            add(
                Severity.WARNING,
                "REQ_SEM_DESCRICAO",
                "Requisito sem a seção 'Descrição' preenchida.",
                r.line,
                r.id,
            )
        if not r.criteria:
            add(
                Severity.CRITICAL,
                "REQ_SEM_CRITERIOS",
                "Requisito sem critérios de aceite identificados; não há base para testes.",
                r.line,
                r.id,
                suggestion="Inclua ao menos um critério 'CA-000: condição e resultado esperado'.",
            )
        seen_in_req: set[str] = set()
        for c in r.criteria:
            if not c.text.strip():
                add(
                    Severity.CRITICAL,
                    "CA_VAZIO",
                    "Critério de aceite sem texto.",
                    c.line,
                    r.id,
                    c.id,
                )
            if len(ca_owner[c.id]) > 1 and c.id not in seen_in_req:
                add(
                    Severity.CRITICAL,
                    "CA_ID_DUPLICADO",
                    f"O critério {c.id} aparece {len(ca_owner[c.id])} vezes no documento; "
                    "os IDs de critério devem ser únicos.",
                    c.line,
                    r.id,
                    c.id,
                )
            seen_in_req.add(c.id)
    return alerts


def _semantic(doc: SpecDocument, llm: StructuredLLM) -> tuple[list[Alert], list[StepError]]:
    payload = [
        {
            "id": r.id,
            "titulo": r.title,
            "descricao": r.description,
            "criterios": [{"id": c.id, "texto": c.text} for c in r.criteria],
        }
        for r in doc.requirements
    ]
    review = llm.ask(
        PROMPT.format(spec=json.dumps(payload, ensure_ascii=False, indent=1)),
        SemanticReview,
        task="analise_semantica",
    )
    alerts: list[Alert] = []
    errors: list[StepError] = []
    for f in review.findings:
        req = doc.requirement(f.requirement_id)
        crit = next((c for c in req.criteria if c.id == f.criterion_id), None) if req else None
        if req is None or (f.criterion_id and crit is None):
            errors.append(
                StepError(
                    step="analise",
                    code="alerta_semantico_descartado",
                    message=f"O revisor citou um ID inexistente ({f.requirement_id} "
                    f"/ {f.criterion_id}); alerta descartado.",
                    detail=f.message,
                )
            )
            continue
        alerts.append(
            Alert(
                id="",
                severity=CATEGORY_SEVERITY[f.category],
                code=f.category,
                message=f.message,
                location=Location(
                    line=crit.line if crit else req.line,
                    requirement_id=req.id,
                    criterion_id=crit.id if crit else None,
                ),
                source="semantica",
                suggestion=f.suggestion,
            )
        )
    return alerts, errors


_ORDER = {Severity.CRITICAL: 0, Severity.WARNING: 1, Severity.INFO: 2}


def analyze(parsed: ParseResult, llm: StructuredLLM | None) -> AnalysisReport:
    doc = parsed.document
    alerts = _structural(doc, parsed.issues)
    errors: list[StepError] = []
    semantic: Literal["executada", "nao_executada", "falhou"] = "nao_executada"
    if llm is not None and doc.requirements:
        try:
            extra, errs = _semantic(doc, llm)
            alerts += extra
            errors += errs
            semantic = "executada"
        except LLMError as exc:
            semantic = "falhou"
            errors.append(
                StepError(step="analise", code=exc.code, message=exc.message, detail=exc.detail)
            )
    alerts.sort(key=lambda a: (_ORDER[a.severity], a.location.line or 0, a.code))
    numbered = [a.model_copy(update={"id": f"AL-{i:03d}"}) for i, a in enumerate(alerts, 1)]
    blocked = sorted(
        {
            a.location.requirement_id
            for a in numbered
            if a.severity is Severity.CRITICAL and a.location.requirement_id
        }
    )
    return AnalysisReport(
        spec_path=doc.path,
        spec_sha256=doc.sha256,
        requirements_found=[r.id for r in doc.requirements],
        criteria_found=[c.id for _, c in doc.all_criteria()],
        alerts=numbered,
        blocked_requirements=blocked,
        semantic_review=semantic,
        errors=errors,
    )
