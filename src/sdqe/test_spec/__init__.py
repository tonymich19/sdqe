"""P1 — Test Specification (Constituição, Arts. III e IV; ``docs/test-spec/ESPECIFICACAO.md``).

Etapa 2 do fluxo Product Spec → **Test Spec** → Test Implementation → Execution → Qualification.

Escolhas (D-TS-01..04):

* O Agente 2 propõe os cenários com IA, um pedido por requisito, só dos critérios liberados pela
  última análise da spec atual. Cada cenário cita um trecho literal do critério ou da descrição;
  o Python confere o trecho e descarta o cenário que não confere (Art. II: nada inventado).
* Sem IA, sai um esqueleto determinístico (um cenário por critério, ``nao_classificado`` e
  ``nao_definida``) para a pessoa completar.
* Comportamento (Art. IV, funcional), qualidade (não funcional) e estratégia de execução são
  campos separados, com listas fechadas.
* A fonte é ``sdqe-test-spec.json`` (versionado, editável por pessoa); ``test-spec/TEST-SPEC.md``
  é só leitura. Rodar de novo não toca critério inalterado; Test Spec aprovada nunca é
  sobrescrita.
* A aprovação é um ato humano (``sdqe aprovar-test-spec``), presa ao hash do critério e ao hash
  dos cenários: qualquer mudança em um deles faz a aprovação expirar. Nenhum agente aprova.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from sdqe.approvals import criterion_sha
from sdqe.contracts import AnalysisReport, Envelope, SpecDocument, StepError
from sdqe.contracts.spec import AcceptanceCriterion, Requirement
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.project import ConfigError, Project

PROMPT_VERSION = "test-spec-2"

Behavior = Literal[
    "caminho_feliz",
    "caminho_alternativo",
    "negativo",
    "erro",
    "valor_limite",
    "regra_de_negocio",
    "transicao_de_estado",
    "nao_classificado",
]
Quality = Literal[
    "desempenho",
    "seguranca",
    "usabilidade",
    "acessibilidade",
    "confiabilidade",
    "compatibilidade",
    "manutenibilidade",
    "portabilidade",
    "nao_classificada",
]
Strategy = Literal[
    "manual",
    "exploratorio",
    "unitario",
    "componente",
    "integracao",
    "api",
    "e2e",
    "nao_definida",
]
FUNCTIONAL_BEHAVIORS: tuple[str, ...] = (
    "caminho_feliz",
    "caminho_alternativo",
    "negativo",
    "erro",
    "valor_limite",
    "regra_de_negocio",
    "transicao_de_estado",
)
ReviewState = Literal["pendente", "aprovada", "expirada"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _ScenarioBody(_Strict):
    title: str = Field(min_length=1)
    dimension: Literal["funcional", "nao_funcional"]
    behavior: Behavior | None = Field(default=None, description="só para dimension=funcional")
    quality: Quality | None = Field(default=None, description="só para dimension=nao_funcional")
    strategy: Strategy
    quote: str = Field(
        min_length=1, description="trecho literal do critério ou da descrição do requisito"
    )
    preconditions: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    expected: str = Field(min_length=1, description="resultado esperado tirado só da spec")

    @model_validator(mode="after")
    def _dimension(self) -> _ScenarioBody:
        if self.dimension == "funcional" and (self.behavior is None or self.quality is not None):
            raise ValueError("cenário funcional exige 'behavior' e não aceita 'quality'")
        if self.dimension == "nao_funcional" and (
            self.quality is None or self.behavior is not None
        ):
            raise ValueError("cenário não funcional exige 'quality' e não aceita 'behavior'")
        return self


class TestScenario(_ScenarioBody):
    id: str = Field(pattern=r"^CEN-CA-\d+-\d{2,}$")
    origin: Literal["ia", "sem_ia", "humano"]


class CriterionTestSpec(_Strict):
    criterion_id: str
    requirement_id: str
    criterion_sha256: str = Field(description="hash do critério quando os cenários foram feitos")
    scenarios: list[TestScenario]


class DiscardedScenario(_Strict):
    criterion_id: str
    title: str
    quote: str
    reason: str


class TestSpecDocument(Envelope):
    kind: Literal["test_spec"] = "test_spec"
    prompt_version: str = PROMPT_VERSION
    criteria: list[CriterionTestSpec] = Field(default_factory=list)


class TestSpecApprovalRecord(_Strict):
    criterion_id: str
    criterion_sha256: str
    scenarios_sha256: str
    approved_by: str
    approved_at: datetime
    reason: str | None = None


class TestSpecApprovals(Envelope):
    kind: Literal["test_spec_approvals"] = "test_spec_approvals"
    records: list[TestSpecApprovalRecord] = Field(default_factory=list)


class TestSpecRunReport(Envelope):
    """O que uma execução de ``especificar-testes`` fez (artefato da execução)."""

    kind: Literal["test_spec_run"] = "test_spec_run"
    spec_sha256: str
    mode: Literal["ia", "sem_ia"]
    created: list[str] = Field(default_factory=list)
    kept: list[str] = Field(default=[], description="critérios inalterados, não tocados")
    kept_approved: list[str] = Field(default=[], description="aprovados: nunca sobrescritos")
    skipped: dict[str, str] = Field(default={}, description="critério -> motivo")
    discarded: list[DiscardedScenario] = Field(default_factory=list)
    errors: list[StepError] = Field(default_factory=list)


# ------------------------------------------------------------------ IA (Agente 2)


class LLMScenario(_ScenarioBody):
    pass


class LLMCriterionScenarios(_Strict):
    criterion_id: str
    scenarios: list[LLMScenario]


class LLMTestSpec(_Strict):
    criteria: list[LLMCriterionScenarios]


PROMPT = """Você é o Agente 2 do SDQE. Escreva a ESPECIFICAÇÃO DE TESTES (não o código) de UM
requisito: os cenários que verificam cada critério de aceite, para revisão humana antes de
qualquer teste ser implementado. A mesma especificação serve a testes manuais e automatizados.
Regras:
- Cada cenário verifica um único comportamento de um critério listado.
- "quote" é um trecho copiado LITERALMENTE do texto do critério ou da descrição do requisito,
  que justifica o cenário. Cenário sem trecho literal será descartado.
- Nunca invente valores, limites, mensagens, prazos ou regras que a spec não escreve. Se o
  comportamento fora da condição não está escrito, não crie cenário para ele.
- dimension="funcional" exige behavior (caminho_feliz, caminho_alternativo, negativo, erro,
  valor_limite, regra_de_negocio, transicao_de_estado). dimension="nao_funcional" exige quality
  (desempenho, seguranca, usabilidade, acessibilidade, confiabilidade, compatibilidade,
  manutenibilidade, portabilidade) e só quando a spec escreve a exigência.
- strategy é COMO executar, independente do comportamento: manual, exploratorio, unitario,
  componente, integracao, api, e2e.
- expected vem só da spec, nunca do código.
- preconditions e steps usam só entidades, ações e dados que a spec escreve. Não crie fluxo de
  tela, carrinho, login, cadastro, registro ou persistência que a spec não descreve.
- Não repita o mesmo cenário com outro rótulo: um cenário por comportamento distinto.
- behavior: recusa, rejeição ou bloqueio = negativo; use valor_limite só quando o cenário
  verifica o ponto exato de uma fronteira escrita na spec.
- strategy: na dúvida entre níveis, prefira o mais baixo que a spec permite (unitario); só use
  api ou e2e quando a spec descrever essa interface ou esse fluxo de ponta a ponta.
- Responda com todos os critérios listados, cada um com pelo menos um cenário.

REQUISITO:
{requirement}
"""


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def quote_ok(quote: str, req: Requirement, crit: AcceptanceCriterion) -> bool:
    q = _norm(quote).strip(" \"'“”.")
    return bool(q) and (q in _norm(crit.text) or q in _norm(req.description))


def scenarios_sha(scenarios: list[TestScenario]) -> str:
    data = [s.model_dump(mode="json") for s in scenarios]
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ arquivos


def load(project: Project) -> TestSpecDocument:
    path = project.inside(project.config.test_spec.file)
    if not path.is_file():
        return TestSpecDocument()
    try:
        return TestSpecDocument.model_validate_json(path.read_text(encoding="utf-8"))
    except ValidationError as exc:
        raise ConfigError(f"{project.config.test_spec.file} inválido: {exc}") from exc


def save(project: Project, doc: TestSpecDocument) -> None:
    path = project.inside(project.config.test_spec.file)
    path.parent.mkdir(parents=True, exist_ok=True)
    criteria = sorted(doc.criteria, key=lambda c: _id_key(c.criterion_id))
    if path.is_file():
        # Arquivo versionado: sem mudança de conteúdo, não regrava (o diff fica limpo).
        try:
            before = TestSpecDocument.model_validate_json(path.read_text(encoding="utf-8"))
        except ValidationError:
            before = None
        if before is not None and before.criteria == criteria:
            return
    doc = doc.model_copy(
        update={
            "criteria": criteria,
            "generated_at": datetime.now(UTC),
            "prompt_version": PROMPT_VERSION,
        }
    )
    path.write_text(doc.model_dump_json(indent=2) + "\n", encoding="utf-8")


def load_approvals(project: Project) -> TestSpecApprovals:
    path = project.inside(project.config.test_spec.approvals_file)
    if not path.is_file():
        return TestSpecApprovals()
    return TestSpecApprovals.model_validate_json(path.read_text(encoding="utf-8"))


def _id_key(cid: str) -> tuple[int, str]:
    m = re.search(r"\d+", cid)
    return (int(m.group()) if m else 0, cid)


# ------------------------------------------------------------------ situação de revisão


def review_states(project: Project, spec: SpecDocument) -> dict[str, ReviewState]:
    """Situação da revisão humana por critério que tem Test Spec (D-TS-03)."""
    ts = load(project)
    current = {c.id: criterion_sha(r.id, c) for r, c in spec.all_criteria()}
    records: dict[str, TestSpecApprovalRecord] = {}
    for r in load_approvals(project).records:
        records[r.criterion_id] = r  # o mais recente vale
    out: dict[str, ReviewState] = {}
    for entry in ts.criteria:
        rec = records.get(entry.criterion_id)
        if rec is None:
            out[entry.criterion_id] = "pendente"
        elif (
            rec.criterion_sha256 == current.get(entry.criterion_id)
            and rec.scenarios_sha256 == scenarios_sha(entry.scenarios)
            and entry.criterion_sha256 == rec.criterion_sha256
        ):
            out[entry.criterion_id] = "aprovada"
        else:
            out[entry.criterion_id] = "expirada"
    return out


def approved_scenarios(project: Project, spec: SpecDocument) -> dict[str, list[TestScenario]]:
    """Cenários com aprovação humana vigente, por critério (entram no pedido ao gerador)."""
    states = review_states(project, spec)
    return {
        e.criterion_id: e.scenarios
        for e in load(project).criteria
        if states.get(e.criterion_id) == "aprovada"
    }


def generation_inputs(
    project: Project, spec: SpecDocument
) -> tuple[dict[str, list[dict[str, object]]], set[str] | None]:
    """O que a Test Spec passa ao gerador (D-TS-04).

    Devolve os cenários aprovados por critério e, com ``exigir_aprovacao``, os critérios
    retidos por falta de aprovação vigente. Sem Test Spec e sem a trava, nada muda no ciclo.
    """
    exigir = project.config.test_spec.exigir_aprovacao
    if not exigir and not project.inside(project.config.test_spec.file).is_file():
        return {}, None
    approved = approved_scenarios(project, spec)
    scenarios = {
        cid: [s.model_dump(mode="json", exclude={"origin", "quote"}) for s in items]
        for cid, items in approved.items()
    }
    held = {c.id for _, c in spec.all_criteria() if c.id not in approved} if exigir else None
    return scenarios, held


# ------------------------------------------------------------------ proposta


def _skeleton(req: Requirement, crit: AcceptanceCriterion) -> list[TestScenario]:
    """Um cenário por critério, sem classificar: a pessoa completa (D-TS-01, sem IA)."""
    nf = req.kind == "nao_funcional"
    return [
        TestScenario(
            id=f"CEN-{crit.id}-01",
            title=f"Verificar {crit.id}",
            dimension="nao_funcional" if nf else "funcional",
            behavior=None if nf else "nao_classificado",
            quality="nao_classificada" if nf else None,
            strategy="nao_definida",
            quote=crit.text,
            expected=crit.text,
            origin="sem_ia",
        )
    ]


def _released(
    spec: SpecDocument, analysis: AnalysisReport
) -> tuple[list[tuple[Requirement, AcceptanceCriterion]], dict[str, str]]:
    blocked_c = set(analysis.blocked_criteria)
    na = set(analysis.not_applicable_criteria)
    out: list[tuple[Requirement, AcceptanceCriterion]] = []
    skipped: dict[str, str] = {}
    for req, crit in spec.all_criteria():
        if req.id in analysis.blocked_requirements or crit.id in blocked_c:
            skipped[crit.id] = "bloqueado por Critical na análise da spec"
        elif crit.id in na:
            skipped[crit.id] = "marcado como não aplicável na spec"
        else:
            out.append((req, crit))
    return out, skipped


def propose(
    project: Project,
    spec: SpecDocument,
    analysis: AnalysisReport,
    llm: StructuredLLM | None,
    *,
    redo: set[str] | None = None,
) -> TestSpecRunReport:
    if analysis.spec_sha256 != spec.sha256:
        raise ConfigError("a spec mudou desde a última análise; rode 'sdqe analisar' antes")
    redo = redo or set()
    unknown = redo - {c.id for _, c in spec.all_criteria()}
    if unknown:
        raise ConfigError(f"critérios inexistentes na spec: {sorted(unknown)}")
    ts = load(project)
    states = review_states(project, spec)
    existing = {e.criterion_id: e for e in ts.criteria}
    released, skipped = _released(spec, analysis)
    report = TestSpecRunReport(
        spec_sha256=spec.sha256, mode="ia" if llm else "sem_ia", skipped=skipped
    )
    todo: dict[str, list[AcceptanceCriterion]] = {}
    reqs: dict[str, Requirement] = {}
    for req, crit in released:
        sha = criterion_sha(req.id, crit)
        entry = existing.get(crit.id)
        if states.get(crit.id) == "aprovada":
            report.kept_approved.append(crit.id)
            continue
        if entry is not None and entry.criterion_sha256 == sha and crit.id not in redo:
            report.kept.append(crit.id)
            continue
        todo.setdefault(req.id, []).append(crit)
        reqs[req.id] = req
    for req_id, crits in todo.items():
        req = reqs[req_id]
        if llm is None:
            for crit in crits:
                existing[crit.id] = CriterionTestSpec(
                    criterion_id=crit.id,
                    requirement_id=req.id,
                    criterion_sha256=criterion_sha(req.id, crit),
                    scenarios=_skeleton(req, crit),
                )
                report.created.append(crit.id)
            continue
        made = _ask(req, crits, llm, report)
        for crit in crits:
            if made.get(crit.id):
                existing[crit.id] = CriterionTestSpec(
                    criterion_id=crit.id,
                    requirement_id=req.id,
                    criterion_sha256=criterion_sha(req.id, crit),
                    scenarios=made[crit.id],
                )
                report.created.append(crit.id)
            elif not any(e.step == f"test_spec:{req.id}" for e in report.errors):
                report.skipped[crit.id] = "nenhum cenário com trecho literal conferido"
    save(project, ts.model_copy(update={"criteria": list(existing.values())}))
    write_markdown(project, spec)
    return report


def _ask(
    req: Requirement,
    crits: list[AcceptanceCriterion],
    llm: StructuredLLM,
    report: TestSpecRunReport,
) -> dict[str, list[TestScenario]]:
    payload = json.dumps(
        {
            "id": req.id,
            "tipo": req.kind,
            "titulo": req.title,
            "descricao": req.description,
            "criterios": [{"id": c.id, "texto": c.text} for c in crits],
        },
        ensure_ascii=False,
        indent=1,
    )
    try:
        resp = llm.ask(
            PROMPT.format(requirement=payload), LLMTestSpec, task=f"especificar_testes:{req.id}"
        )
    except (LLMError, ValidationError) as exc:
        code = exc.code if isinstance(exc, LLMError) else "resposta_invalida"
        msg = exc.message if isinstance(exc, LLMError) else str(exc)[:500]
        report.errors.append(StepError(step=f"test_spec:{req.id}", code=code, message=msg))
        return {}
    by_id = {c.id: c for c in crits}
    out: dict[str, list[TestScenario]] = {}
    for group in resp.criteria:
        crit = by_id.get(group.criterion_id)
        if crit is None:
            for s in group.scenarios:
                report.discarded.append(
                    DiscardedScenario(
                        criterion_id=group.criterion_id,
                        title=s.title,
                        quote=s.quote,
                        reason="critério não pedido",
                    )
                )
            continue
        for s in group.scenarios:
            if not quote_ok(s.quote, req, crit):
                report.discarded.append(
                    DiscardedScenario(
                        criterion_id=crit.id,
                        title=s.title,
                        quote=s.quote,
                        reason="trecho não encontrado literalmente no critério nem na descrição",
                    )
                )
                continue
            items = out.setdefault(crit.id, [])
            items.append(
                TestScenario(
                    id=f"CEN-{crit.id}-{len(items) + 1:02d}",
                    origin="ia",
                    **s.model_dump(),
                )
            )
    return out


# ------------------------------------------------------------------ aprovação humana


def approve(
    project: Project, spec: SpecDocument, criteria: list[str], by: str, reason: str | None
) -> list[TestSpecApprovalRecord]:
    if not by.strip():
        raise ConfigError("informe quem aprova (--por)")
    approvers = project.config.approval.approvers if project.config.approval else []
    if approvers and by not in approvers:
        raise ConfigError(f"'{by}' não é pessoa designada para aprovar: {approvers}")
    current = {c.id: criterion_sha(r.id, c) for r, c in spec.all_criteria()}
    entries = {e.criterion_id: e for e in load(project).criteria}
    new: list[TestSpecApprovalRecord] = []
    for cid in criteria:
        if cid not in current:
            raise ConfigError(f"{cid} não existe na spec atual")
        entry = entries.get(cid)
        if entry is None:
            raise ConfigError(f"{cid} não tem Test Spec; rode 'sdqe especificar-testes'")
        if entry.criterion_sha256 != current[cid]:
            raise ConfigError(
                f"{cid}: o critério mudou depois da Test Spec; rode 'sdqe especificar-testes'"
            )
        if not entry.scenarios:
            raise ConfigError(f"{cid}: Test Spec sem cenários não pode ser aprovada")
        new.append(
            TestSpecApprovalRecord(
                criterion_id=cid,
                criterion_sha256=current[cid],
                scenarios_sha256=scenarios_sha(entry.scenarios),
                approved_by=by,
                approved_at=datetime.now(UTC),
                reason=reason,
            )
        )
    approvals = load_approvals(project)
    approvals = approvals.model_copy(
        update={"records": [*approvals.records, *new], "generated_at": datetime.now(UTC)}
    )
    path = project.inside(project.config.test_spec.approvals_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(approvals.model_dump_json(indent=2) + "\n", encoding="utf-8")
    write_markdown(project, spec)
    return new


# ------------------------------------------------------------------ leitura humana

_STATE_TEXT = {
    "pendente": "pendente de revisão humana",
    "aprovada": "aprovada por pessoa",
    "expirada": "aprovação expirada (critério ou cenários mudaram)",
}


def render_markdown(project: Project, spec: SpecDocument) -> str:
    ts = load(project)
    states = review_states(project, spec)
    records = {r.criterion_id: r for r in load_approvals(project).records}
    lines = [
        "# Test Specification",
        "",
        f"Gerado pelo SDQE a partir de `{project.config.test_spec.file}` (fonte editável). "
        "Não edite este arquivo: ele é refeito a cada execução.",
        "",
        "Comportamento (funcional) e qualidade (não funcional) descrevem o que é verificado; a "
        "estratégia descreve como executar. Aprovação: `sdqe aprovar-test-spec CA-xxx --por "
        '"Nome"`.',
    ]
    for entry in ts.criteria:
        state = states.get(entry.criterion_id, "pendente")
        lines += ["", f"## {entry.criterion_id} ({entry.requirement_id})", ""]
        status = _STATE_TEXT[state]
        rec = records.get(entry.criterion_id)
        if state == "aprovada" and rec is not None:
            status += f": {rec.approved_by}, {rec.approved_at:%Y-%m-%d %H:%M} UTC"
        lines.append(f"Revisão: **{status}**")
        for s in entry.scenarios:
            what = s.behavior if s.dimension == "funcional" else s.quality
            lines += [
                "",
                f"### {s.id} — {s.title}",
                f"- Dimensão: {s.dimension} · {what} · estratégia: {s.strategy} · "
                f"origem: {s.origin}",
                f"- Trecho da spec: “{s.quote}”",
            ]
            if s.preconditions:
                lines.append("- Condições iniciais: " + "; ".join(s.preconditions))
            if s.steps:
                lines.append("- Passos:")
                lines += [f"  {i}. {p}" for i, p in enumerate(s.steps, 1)]
            lines.append(f"- Resultado esperado: {s.expected}")
    return "\n".join(lines) + "\n"


def write_markdown(project: Project, spec: SpecDocument) -> None:
    path = project.inside(project.config.test_spec.markdown)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(project, spec), encoding="utf-8")


def summary_lines(report: TestSpecRunReport, states: dict[str, ReviewState]) -> list[str]:
    lines = [
        f"Test Spec ({'com IA' if report.mode == 'ia' else 'sem IA: esqueleto para completar'}):"
        f" {len(report.created)} critério(s) com cenários novos, {len(report.kept)} inalterado(s),"
        f" {len(report.kept_approved)} aprovado(s) preservado(s)."
    ]
    for cid, why in sorted(report.skipped.items(), key=lambda kv: _id_key(kv[0])):
        lines.append(f"  sem Test Spec: {cid} — {why}")
    for d in report.discarded:
        lines.append(f"  descartado: {d.criterion_id} “{d.title}” — {d.reason}")
    for e in report.errors:
        lines.append(f"  erro: {e.step} {e.code}: {e.message}")
    pend = sorted((c for c, s in states.items() if s != "aprovada"), key=_id_key)
    if pend:
        lines.append(
            "Revisão humana pendente (nenhum agente aprova): "
            + ", ".join(f"{c} ({states[c]})" for c in pend)
        )
    return lines
