"""Agente 2 — Gerador de Testes (RF02).

Fronteira (escolha de implementação):

* O Claude Code CLI recebe o requisito, seus critérios, as instruções da integração e o
  contexto da aplicação; devolve o *conteúdo* do arquivo e um plano por critério
  (automatizável ou não, com motivo). Ele não grava arquivos.
* O Python valida o plano (todos os critérios cobertos, nome de cada teste contém o ID
  do critério), grava o arquivo, confere a sintaxe e confirma que o executor reconhece
  os testes (RF02.3). Se falhar, devolve o erro ao modelo uma vez; se falhar de novo, o
  arquivo anterior é restaurado e o requisito fica ``rejeitado``.
* Só a spec validada alimenta a geração: o PRD nunca entra no pedido ao modelo. Critérios
  com alerta ``Critical`` ficam de fora; os demais critérios do mesmo requisito seguem
  (D08 redefinida em 04/12/2026).
* Para cada critério o modelo propõe a classificação (automático ou manual) com motivo e
  dependências. Um critério manual recebe um roteiro em Markdown com condições iniciais,
  passos, resultado esperado e campos para resultado observado e evidência.
* Se uma pessoa já aprovou ou corrigiu a classificação, a decisão dela é obrigatória.
* Arquivos gerados levam um cabeçalho ``SDQE-GERADO`` com a impressão digital do
  requisito. Se o requisito não mudou, o arquivo é mantido; arquivos sem o cabeçalho
  (escritos por pessoas) nunca são sobrescritos.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from sdqe.adapters.base import TechAdapter, criterion_ids_in
from sdqe.approvals import criterion_sha
from sdqe.contracts import (
    AcceptanceCriterion,
    AnalysisReport,
    ClassificationProposal,
    CriterionPlan,
    GeneratedTestFile,
    GenerationReport,
    ManualScript,
    Requirement,
    SpecDocument,
    StepError,
    TestKind,
)
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.project import Project, iter_files
from sdqe.redaction import redact

MARKER = "SDQE-GERADO"
_HEADER = re.compile(rf"^(?:#|//)\s*{MARKER}\s+(?P<json>\{{.*\}})\s*$", re.M)
MAX_CONTEXT_CHARS = 60_000


class LLMManualScript(BaseModel):
    model_config = ConfigDict(extra="forbid")
    preconditions: list[str] = Field(description="Condições iniciais para executar")
    steps: list[str] = Field(description="Passos numeráveis, um por item")
    expected: str = Field(description="Resultado esperado, tirado só do critério")


class LLMCriterionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    criterion_id: str
    automatable: bool
    reason: str | None = Field(
        default=None,
        description="Motivo da classificação, sempre (automático ou manual), em uma frase",
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="O que o cenário exige para rodar: dados, ambiente, aparelho, pessoa",
    )
    test_names: list[str] = Field(
        default_factory=list, description="Nomes/títulos exatos dos testes deste critério"
    )
    manual_script: LLMManualScript | None = Field(
        default=None, description="Obrigatório se não automatizável"
    )


class LLMTestFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(description="Conteúdo completo do arquivo de teste")
    criteria: list[LLMCriterionPlan]


PROMPT = """Você é o Agente 2 do SDQE. Gere testes automatizados para UM requisito.
O resultado esperado de cada teste deve vir do critério de aceite, nunca do comportamento
atual do código: o objetivo é revelar divergências entre especificação e implementação.
Para cada critério, proponha a classificação: automatable=true (teste automático) ou
automatable=false (roteiro manual), sempre com motivo (também quando automático) e
dependências. Critério manual precisa de
manual_script com condições iniciais, passos e resultado esperado tirado do critério.
Não invente valores de negócio ausentes.
Quando um critério trouxer "testar_somente", escreva testes só desses comportamentos e nunca
dos listados em "nao_testar": eles estão bloqueados ou pendentes de esclarecimento.
Quando um critério trouxer "execucao_condicionada", a spec não escreve a janela, o gatilho ou a
conclusão do processo assíncrono: escreva o cenário lógico disparando o processamento de forma
explícita no teste e verificando o estado final; nunca invente prazo, espera, tolerância ou
gatilho que a spec não escreve.
Quando um critério trouxer "propriedade_atomica", os efeitos só valem juntos. Escreva:
sucesso de os dois efeitos juntos; falha do segundo efeito depois do primeiro;
falha do primeiro efeito; falha parcial; desfazimento (rollback); e confira nenhuma alteração
nos dois lados quando a operação falha. Nunca teste um efeito isolado como se bastasse.
Quando um critério trouxer "tipo_de_condicao": "suficiente" = teste o efeito dentro da
condição e nunca afirme o complemento (o que acontece fora dela a spec não diz);
"necessaria" = teste que fora da condição o efeito não acontece e não afirme que a condição,
sozinha, basta; "necessaria_e_suficiente" = teste os dois lados, dentro e fora.
{approved}
{guidance}

Arquivo que será criado (relativo à raiz do projeto): {test_path}

REQUISITO:
{requirement}

CONTEXTO DA APLICAÇÃO (interfaces; use apenas para saber como chamar o código):
{context}
{feedback}"""


def fingerprint(
    req: Requirement,
    approved: dict[str, TestKind] | None = None,
    restrictions: dict[str, dict[str, list[str]]] | None = None,
    scenarios: dict[str, list[dict[str, object]]] | None = None,
) -> str:
    data: dict[str, object] = {
        "id": req.id,
        "title": req.title,
        "description": req.description,
        "criteria": [[c.id, c.text] for c in req.criteria],
    }
    mine_r = {
        c.id: restrictions[c.id] for c in req.criteria if restrictions and c.id in restrictions
    }
    if mine_r:
        data["restrictions"] = mine_r
    mine = {c.id: approved[c.id] for c in req.criteria if approved and c.id in approved}
    if mine:
        data["approved"] = mine
    # P1 (D-TS-04): só entra quando há Test Spec aprovada; sem ela a impressão não muda.
    mine_s = {c.id: scenarios[c.id] for c in req.criteria if scenarios and c.id in scenarios}
    if mine_s:
        data["test_spec"] = mine_s
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()[:16]


def read_header(path: Path) -> dict[str, object] | None:
    try:
        head = path.read_text(encoding="utf-8")[:4000]
    except OSError:
        return None
    m = _HEADER.search(head)
    if not m:
        return None
    try:
        data = json.loads(m["json"])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _comment(adapter: TechAdapter) -> str:
    return adapter.comment_prefix()


def app_context(project: Project, adapter: TechAdapter) -> str:
    parts: list[str] = []
    if project.config.app_context:
        ctx = project.inside(project.config.app_context)
        if ctx.is_file():
            parts.append(f"--- {project.config.app_context}\n{ctx.read_text(encoding='utf-8')}")
    for rel in project.config.source_paths:
        for f in iter_files(project.inside(rel), project.root):
            if f.suffix in adapter.source_suffixes and not adapter.is_test_file(
                f.relative_to(project.root)
            ):
                parts.append(
                    f"--- {f.relative_to(project.root).as_posix()}\n"
                    + f.read_text(encoding="utf-8")
                )
    text = "\n\n".join(parts)
    if len(text) > MAX_CONTEXT_CHARS:
        text = text[:MAX_CONTEXT_CHARS] + "\n[contexto truncado]"
    return redact(text) or "(nenhum contexto informado)"


def validate_plan(
    req: Requirement, resp: LLMTestFile, approved: dict[str, TestKind] | None = None
) -> list[CriterionPlan]:
    expected = [c.id for c in req.criteria]
    got = [p.criterion_id for p in resp.criteria]
    if sorted(got) != sorted(expected):
        raise ValueError(f"plano deve cobrir exatamente {expected}; recebido {got}")
    approved = approved or {}
    plans: list[CriterionPlan] = []
    for p in resp.criteria:
        kind = approved.get(p.criterion_id)
        if kind is not None and p.automatable != (kind == "automatico"):
            raise ValueError(
                f"{p.criterion_id} foi aprovado por pessoa como '{kind}'; respeite a decisão"
            )
        if not p.automatable and p.manual_script is None:
            raise ValueError(f"{p.criterion_id} é manual e precisa de manual_script")
        try:
            script = (
                ManualScript.model_validate(p.manual_script.model_dump())
                if not p.automatable and p.manual_script
                else None
            )
        except ValidationError as exc:
            raise ValueError(f"{p.criterion_id}: roteiro manual incompleto: {exc}") from exc
        plan = CriterionPlan(
            criterion_id=p.criterion_id,
            automatable=p.automatable,
            reason=p.reason,
            test_names=p.test_names if p.automatable else [],
            dependencies=p.dependencies,
            manual_script=script,
            approved_kind=kind,
        )
        for name in plan.test_names:
            if p.criterion_id not in criterion_ids_in(name):
                raise ValueError(f"o teste '{name}' não contém o ID {p.criterion_id} no nome")
            if name not in resp.code:
                raise ValueError(f"o teste '{name}' não aparece no código gerado")
        plans.append(plan)
    return plans


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _plans_from_header(header: dict[str, object]) -> list[CriterionPlan]:
    raw = header.get("plan")
    if not isinstance(raw, list):
        return []
    try:
        return [CriterionPlan.model_validate(p) for p in raw]
    except ValidationError:
        return []


# ---------------------------------------------------------------- roteiros manuais

MANUAL_HEADER = re.compile(rf"^<!--\s*{MARKER}\s+(?P<json>\{{.*\}})\s*-->\s*$", re.M)
RESULT_FILLED = re.compile(r"^-\s*Situa[cç][aã]o:\s*(passou|falhou)\s*$", re.M | re.I)


def manual_header(path: Path) -> dict[str, object] | None:
    try:
        m = MANUAL_HEADER.search(path.read_text(encoding="utf-8")[:2000])
    except OSError:
        return None
    if not m:
        return None
    try:
        data = json.loads(m["json"])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def settings_sha(settings: str | None) -> str | None:
    return hashlib.sha256(settings.encode("utf-8")).hexdigest()[:16] if settings else None


def render_manual(
    req: Requirement,
    crit: AcceptanceCriterion,
    plan: CriterionPlan,
    sha: str,
    settings: str | None = None,
) -> str:
    script = plan.manual_script
    if script is None:  # pragma: no cover - validate_plan garante o roteiro
        raise ValueError("roteiro ausente")
    header: dict[str, str] = {"criterion": crit.id, "requirement": req.id, "criterion_sha256": sha}
    if settings:
        header["settings_sha256"] = settings_sha(settings) or ""
    setting_lines = (
        [
            "## Configuração definida para esta execução",
            settings,
            "",
            "Vale só para este teste: não é requisito do produto e não valida outras "
            "configurações. Registre abaixo, em 'Ambiente usado', o que foi realmente usado.",
            "",
        ]
        if settings
        else []
    )
    lines = [
        f"<!-- {MARKER} {json.dumps(header, ensure_ascii=False)} -->",
        f"# Roteiro manual — {crit.id}",
        "",
        f"- Requisito: {req.id} — {req.title}",
        f"- Critério: {crit.text}",
        (
            "- Classificação: manual, aprovada por pessoa"
            if plan.approved_kind == "manual"
            else f"- Classificação proposta: manual — {plan.reason or ''}".rstrip()
        ),
        *([f"- Motivo informado pelo gerador: {plan.reason}"] if plan.approved_kind else []),
        f"- Dependências: {'; '.join(plan.dependencies) or 'nenhuma informada'}",
        "",
        *setting_lines,
        "## Condições iniciais",
        *[f"- {c}" for c in script.preconditions],
        "",
        "## Passos",
        *[f"{i}. {step}" for i, step in enumerate(script.steps, 1)],
        "",
        "## Resultado esperado",
        script.expected,
        "",
        "## Execução (preenchida por quem executa)",
        "- Situação: pendente",
        "- Resultado observado:",
        "- Evidência:",
        *(["- Ambiente usado:"] if settings else []),
        "- Executado por:",
        "- Data:",
        "",
    ]
    return "\n".join(lines)


def write_manual(
    project: Project, req: Requirement, crit: AcceptanceCriterion, plan: CriterionPlan
) -> str | None:
    """Grava o roteiro sem apagar resultado humano; devolve o caminho relativo."""
    target = project.manual_dir / f"{crit.id}.md"
    rel = target.relative_to(project.root).as_posix()
    sha = criterion_sha(req.id, crit)
    settings = project.config.manual_settings.get(crit.id)
    if target.exists():
        header = manual_header(target)
        if header is None:
            return rel  # escrito por pessoa: nunca sobrescrito
        same = header.get("criterion_sha256") == sha and header.get(
            "settings_sha256"
        ) == settings_sha(settings)
        filled = bool(RESULT_FILLED.search(target.read_text(encoding="utf-8")))
        if same and filled:
            return rel  # mesmo critério e mesma configuração: preserva o resultado
        if filled:
            old = (
                project.manual_dir / "historico" / f"{crit.id}-{header.get('criterion_sha256')}.md"
            )
            old.parent.mkdir(parents=True, exist_ok=True)
            target.replace(old)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_manual(req, crit, plan, sha, settings), encoding="utf-8")
    return rel


def _with_manual(
    project: Project, req: Requirement, plans: list[CriterionPlan]
) -> list[CriterionPlan]:
    by_id = {c.id: c for c in req.criteria}
    out: list[CriterionPlan] = []
    for plan in plans:
        crit = by_id.get(plan.criterion_id)
        if not plan.automatable and plan.manual_script is not None and crit is not None:
            path = write_manual(project, req, crit, plan)
            out.append(plan.model_copy(update={"manual_path": path}))
        else:
            out.append(plan)
    return out


def _approved_text(req: Requirement, approved: dict[str, TestKind]) -> str:
    mine = {c.id: approved[c.id] for c in req.criteria if c.id in approved}
    if not mine:
        return ""
    items = ", ".join(f"{cid}={kind}" for cid, kind in sorted(mine.items()))
    return f"Classificação aprovada por pessoa (obrigatória): {items}.\n"


def _scenarios_text(req: Requirement, scenarios: dict[str, list[dict[str, object]]]) -> str:
    """P1 (D-TS-04): cenários da Test Spec aprovada por pessoa entram no pedido ao gerador."""
    mine = {c.id: scenarios[c.id] for c in req.criteria if c.id in scenarios}
    if not mine:
        return ""
    return (
        "Test Specification aprovada por pessoa: implemente os cenários automatizáveis abaixo, "
        "um teste por cenário, com o ID do critério e o do cenário (ex.: CEN-CA-001-01) no "
        "nome. Cenários de estratégia manual ou exploratório ficam no roteiro manual. Não "
        "acrescente comportamento que a Test Spec e o critério não escrevem.\n"
        + json.dumps(mine, ensure_ascii=False, indent=1)
        + "\n"
    )


def _generate_one(
    req: Requirement,
    project: Project,
    adapter: TechAdapter,
    llm: StructuredLLM,
    context: str,
    fp: str,
    approved: dict[str, TestKind],
    restrictions: dict[str, dict[str, list[str]]] | None = None,
    scenarios: dict[str, list[dict[str, object]]] | None = None,
) -> tuple[GeneratedTestFile, list[StepError]]:
    target = project.generated_dir / adapter.test_file_name(req.id)
    rel = target.relative_to(project.root).as_posix()
    previous = target.read_bytes() if target.exists() else None
    errors: list[StepError] = []
    feedback = ""
    req_text = json.dumps(
        {
            "id": req.id,
            "titulo": req.title,
            "descricao": req.description,
            "criterios": [
                {"id": c.id, "texto": c.text, **(restrictions or {}).get(c.id, {})}
                for c in req.criteria
            ],
        },
        ensure_ascii=False,
        indent=1,
    )
    last_reason = "falha desconhecida"
    for attempt in (1, 2):
        try:
            resp = llm.ask(
                PROMPT.format(
                    guidance=adapter.generation_guidance(),
                    test_path=rel,
                    requirement=req_text,
                    context=context,
                    feedback=feedback,
                    approved=_approved_text(req, approved) + _scenarios_text(req, scenarios or {}),
                ),
                LLMTestFile,
                task=f"gerar_testes:{req.id}",
            )
            plans = validate_plan(req, resp, approved)
        except LLMError as exc:
            errors.append(
                StepError(
                    step="geracao",
                    code=exc.code,
                    message=f"{req.id}: {exc.message}",
                    detail=exc.detail,
                )
            )
            last_reason = exc.message
            break
        except ValueError as exc:
            last_reason = str(exc)
            feedback = f"\nA tentativa anterior foi recusada: {last_reason}. Corrija.\n"
            continue
        if not any(p.automatable for p in plans):
            if target.exists() and read_header(target) is not None:
                target.unlink()
            return GeneratedTestFile(
                requirement_id=req.id,
                path=None,
                sha256=None,
                fingerprint=fp,
                criteria=_with_manual(project, req, plans),
                status="gerado",
            ), errors
        header = {"requirement": req.id, "fingerprint": fp, "plan": [p.model_dump() for p in plans]}
        content = (
            f"{_comment(adapter)} {MARKER} {json.dumps(header, ensure_ascii=False)}\n"
            f"{resp.code.rstrip()}\n"
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        problem = adapter.check_syntax(target)
        if problem is None:
            _ids, collect_err = adapter.collect(project.root, target)
            problem = None if collect_err is None else f"executor não reconheceu: {collect_err}"
        if problem is None:
            return GeneratedTestFile(
                requirement_id=req.id,
                path=rel,
                sha256=_sha(target),
                fingerprint=fp,
                criteria=_with_manual(project, req, plans),
                status="gerado",
            ), errors
        last_reason = problem
        feedback = (
            f"\nA tentativa {attempt} gerou um arquivo inválido: "
            f"{redact(problem)[:1500]}\n(As linhas contam o cabeçalho SDQE-GERADO como "
            "linha 1; o seu código começa na linha 2.) Corrija.\n"
        )
    # Restaura o estado anterior: um teste inválido nunca é entregue.
    if previous is None:
        target.unlink(missing_ok=True)
    else:
        target.write_bytes(previous)
    return GeneratedTestFile(
        requirement_id=req.id,
        path=None,
        sha256=None,
        fingerprint=fp,
        criteria=[],
        status="rejeitado",
        rejection_reason=redact(last_reason)[:2000],
    ), errors


def generation_restrictions(analysis: AnalysisReport) -> dict[str, dict[str, list[str]]]:
    """Critérios liberados só em parte: o que testar e o que não testar (REQ-09.1).

    Só entram critérios com obrigação retida (bloqueada ou pendente). O parcial por
    testabilidade (fronteira aberta) segue como na 0.1.3: casos inequívocos.
    """
    out: dict[str, dict[str, list[str]]] = {}
    for o in analysis.obligations:
        if o.decision == "liberado" and "propriedade_atomica" in o.reasons:
            entry = out.setdefault(o.criterion_id, {})
            entry.setdefault("propriedade_atomica", []).append(o.excerpt)  # G2-039
        if o.decision == "liberado" and "assincrono_incompleto" in o.reasons:
            entry = out.setdefault(o.criterion_id, {})
            entry.setdefault("execucao_condicionada", []).append(o.excerpt)  # RC-05
    for cid in analysis.partially_released_criteria:
        obs = [o for o in analysis.obligations if o.criterion_id == cid]
        held = [o.excerpt for o in obs if o.decision in ("bloqueado", "pendente_revisao")]
        if held:
            out.setdefault(cid, {}).update(
                {
                    "testar_somente": [o.excerpt for o in obs if o.decision == "liberado"],
                    "nao_testar": held,
                }
            )
    return out


def condition_restrictions(analysis: AnalysisReport) -> dict[str, dict[str, list[str]]]:
    """Tipo da condição de cada critério com obrigação liberada (MUD-06, DV-14).

    Orienta a geração (o que testar fora da condição) e não é obrigação retida: fica fora de
    ``generation_restrictions``, que alimenta o gate.
    """
    out: dict[str, dict[str, list[str]]] = {}
    for o in analysis.obligations:
        if o.decision == "liberado" and o.condition_kind is not None:
            kinds = out.setdefault(o.criterion_id, {}).setdefault("tipo_de_condicao", [])
            if o.condition_kind not in kinds:
                kinds.append(o.condition_kind)
    return out


def _merged_restrictions(analysis: AnalysisReport) -> dict[str, dict[str, list[str]]]:
    out = generation_restrictions(analysis)
    for cid, extra in condition_restrictions(analysis).items():
        out.setdefault(cid, {}).update(extra)
    return out


def validated_requirement(
    req: Requirement, analysis: AnalysisReport, held: set[str] | None = None
) -> Requirement | None:
    """O requisito só com os critérios liberados pela validação, ou None se nada sobrou.

    ``held`` (P1, D-TS-04): critérios retidos por falta de Test Spec aprovada.
    """
    if req.id in analysis.blocked_requirements:
        return None
    blocked = set(analysis.blocked_criteria) | set(analysis.not_applicable_criteria)
    blocked |= held or set()
    allowed = tuple(c for c in req.criteria if c.id not in blocked)
    if not allowed:
        return None
    return req.model_copy(update={"criteria": allowed})


def _proposals(req: Requirement, plans: list[CriterionPlan]) -> list[ClassificationProposal]:
    by_id = {c.id: c for c in req.criteria}
    return [
        ClassificationProposal(
            criterion_id=p.criterion_id,
            requirement_id=req.id,
            criterion_sha256=criterion_sha(req.id, by_id[p.criterion_id]),
            proposed="automatico" if p.automatable else "manual",
            reason=p.reason,
            dependencies=p.dependencies,
        )
        for p in plans
        if p.criterion_id in by_id
    ]


def generate(
    doc: SpecDocument,
    analysis: AnalysisReport,
    project: Project,
    adapter: TechAdapter,
    llm: StructuredLLM,
    *,
    force: set[str] | None = None,
    approved: dict[str, TestKind] | None = None,
    scenarios: dict[str, list[dict[str, object]]] | None = None,
    held: set[str] | None = None,
) -> GenerationReport:
    if analysis.spec_sha256 != doc.sha256:
        raise ValueError("a análise é de outra versão da spec; valide a spec antes de gerar")
    force = force or set()
    approved = approved or {}
    files: list[GeneratedTestFile] = []
    errors: list[StepError] = []
    proposals: list[ClassificationProposal] = []
    context: str | None = None
    skipped_criteria: list[str] = []
    restrictions = _merged_restrictions(analysis)
    for original in doc.requirements:
        req = validated_requirement(original, analysis, held)
        skipped_criteria += [
            c.id for c in original.criteria if req is None or c not in req.criteria
        ]
        if req is None:
            continue
        fp = fingerprint(req, approved, restrictions, scenarios)
        target = project.generated_dir / adapter.test_file_name(req.id)
        rel = target.relative_to(project.root).as_posix()
        header = read_header(target) if target.exists() else None
        if target.exists() and header is None:
            files.append(
                GeneratedTestFile(
                    requirement_id=req.id,
                    path=rel,
                    sha256=_sha(target),
                    fingerprint=fp,
                    criteria=[],
                    status="mantido",
                    rejection_reason="arquivo sem cabeçalho SDQE-GERADO: escrito por pessoa, "
                    "não foi sobrescrito",
                )
            )
            continue
        if header is not None and header.get("fingerprint") == fp and req.id not in force:
            # O código não muda, mas o roteiro manual acompanha a configuração atual.
            plans = _with_manual(project, req, _plans_from_header(header))
            files.append(
                GeneratedTestFile(
                    requirement_id=req.id,
                    path=rel,
                    sha256=_sha(target),
                    fingerprint=fp,
                    criteria=plans,
                    status="mantido",
                )
            )
            proposals += _proposals(req, plans)
            continue
        if context is None:
            context = app_context(project, adapter)
        f, errs = _generate_one(
            req, project, adapter, llm, context, fp, approved, restrictions, scenarios
        )
        files.append(f)
        errors += errs
        proposals += _proposals(req, f.criteria)
    return GenerationReport(
        adapter=adapter.name,
        files=files,
        skipped_blocked=sorted(
            set(analysis.blocked_requirements) & {r.id for r in doc.requirements}
        ),
        skipped_criteria=sorted(skipped_criteria),
        awaiting_test_spec=sorted(held & set(skipped_criteria)) if held else [],
        proposals=proposals,
        spec_sha256=doc.sha256,
        errors=errors,
    )
