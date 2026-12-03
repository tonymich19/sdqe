"""Agente 2 — Gerador de Testes (RF02).

Fronteira (escolha de implementação):

* O Claude Code CLI recebe o requisito, seus critérios, as instruções da integração e o
  contexto da aplicação; devolve o *conteúdo* do arquivo e um plano por critério
  (automatizável ou não, com motivo). Ele não grava arquivos.
* O Python valida o plano (todos os critérios cobertos, nome de cada teste contém o ID
  do critério), grava o arquivo, confere a sintaxe e confirma que o executor reconhece
  os testes (RF02.3). Se falhar, devolve o erro ao modelo uma vez; se falhar de novo, o
  arquivo anterior é restaurado e o requisito fica ``rejeitado``.
* Requisitos com alerta ``Critical`` não recebem testes; os demais seguem (decisão D08).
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
from sdqe.contracts import (
    AnalysisReport,
    CriterionPlan,
    GeneratedTestFile,
    GenerationReport,
    Requirement,
    SpecDocument,
    StepError,
)
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.project import Project, iter_files
from sdqe.redaction import redact

MARKER = "SDQE-GERADO"
_HEADER = re.compile(rf"^(?:#|//)\s*{MARKER}\s+(?P<json>\{{.*\}})\s*$", re.M)
MAX_CONTEXT_CHARS = 60_000


class LLMCriterionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    criterion_id: str
    automatable: bool
    reason: str | None = Field(default=None, description="Obrigatório se não automatizável")
    test_names: list[str] = Field(
        default_factory=list, description="Nomes/títulos exatos dos testes deste critério"
    )


class LLMTestFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(description="Conteúdo completo do arquivo de teste")
    criteria: list[LLMCriterionPlan]


PROMPT = """Você é o Agente 2 do SDQE. Gere testes automatizados para UM requisito.
O resultado esperado de cada teste deve vir do critério de aceite, nunca do comportamento
atual do código: o objetivo é revelar divergências entre especificação e implementação.
Se um critério exigir avaliação humana ou faltar informação para automatizá-lo, marque
automatable=false e explique o motivo. Não invente valores de negócio ausentes.

{guidance}

Arquivo que será criado (relativo à raiz do projeto): {test_path}

REQUISITO:
{requirement}

CONTEXTO DA APLICAÇÃO (interfaces; use apenas para saber como chamar o código):
{context}
{feedback}"""


def fingerprint(req: Requirement) -> str:
    data = {
        "id": req.id,
        "title": req.title,
        "description": req.description,
        "criteria": [[c.id, c.text] for c in req.criteria],
    }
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
    return "#" if adapter.language == "python" else "//"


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


def validate_plan(req: Requirement, resp: LLMTestFile) -> list[CriterionPlan]:
    expected = [c.id for c in req.criteria]
    got = [p.criterion_id for p in resp.criteria]
    if sorted(got) != sorted(expected):
        raise ValueError(f"plano deve cobrir exatamente {expected}; recebido {got}")
    plans: list[CriterionPlan] = []
    for p in resp.criteria:
        plan = CriterionPlan(
            criterion_id=p.criterion_id,
            automatable=p.automatable,
            reason=p.reason,
            test_names=p.test_names if p.automatable else [],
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


def _generate_one(
    req: Requirement,
    project: Project,
    adapter: TechAdapter,
    llm: StructuredLLM,
    context: str,
    fp: str,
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
            "criterios": [{"id": c.id, "texto": c.text} for c in req.criteria],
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
                ),
                LLMTestFile,
                task=f"gerar_testes:{req.id}",
            )
            plans = validate_plan(req, resp)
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
                criteria=plans,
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
                criteria=plans,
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


def generate(
    doc: SpecDocument,
    analysis: AnalysisReport,
    project: Project,
    adapter: TechAdapter,
    llm: StructuredLLM,
    *,
    force: set[str] | None = None,
) -> GenerationReport:
    force = force or set()
    files: list[GeneratedTestFile] = []
    errors: list[StepError] = []
    blocked = set(analysis.blocked_requirements)
    context: str | None = None
    for req in doc.requirements:
        if req.id in blocked or not req.criteria:
            continue
        fp = fingerprint(req)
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
            files.append(
                GeneratedTestFile(
                    requirement_id=req.id,
                    path=rel,
                    sha256=_sha(target),
                    fingerprint=fp,
                    criteria=_plans_from_header(header),
                    status="mantido",
                )
            )
            continue
        if context is None:
            context = app_context(project, adapter)
        f, errs = _generate_one(req, project, adapter, llm, context, fp)
        files.append(f)
        errors += errs
    return GenerationReport(
        adapter=adapter.name,
        files=files,
        skipped_blocked=sorted(blocked & {r.id for r in doc.requirements}),
        errors=errors,
    )
