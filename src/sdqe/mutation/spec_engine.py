"""Mutação da especificação (Specification Mutation Testing).

Fluxo por mutante: a spec original fica intacta; uma cópia experimental recebe o critério
mutado; uma implementação experimental (IA ou arquivo) obedece à regra mutada; os MESMOS
testes de referência rodam sem mudar nenhum resultado esperado; o resultado é comparado
com a linha de base e classificado; a cópia é descartada.

Regras de classificação (determinísticas, aplicadas pelo Python):

* implementação ausente, fora de ``source_paths``, em arquivo de teste, trecho não único,
  grande demais, que não compila ou que a revisão rejeita -> ``Invalid``;
* nenhum teste do critério passou na linha de base -> ``Invalid`` (bloqueado por falha
  preexistente) ou ``Invalid`` (sem teste ligado ao critério);
* tempo esgotado -> sem classificação; a execução fica incompleta (decisão de 03/12);
* algum teste do critério que passava na linha de base falhou por asserção -> ``Killed``;
* testes do critério só "não executaram" -> ``Invalid``;
* só testes de outros critérios falharam -> ``Invalid`` (a falha não fala deste critério);
* todos os testes passaram -> ``Survived``; ``Equivalent`` só com justificativa registrada
  por uma pessoa no arquivo de equivalências. A opinião da IA fica anotada, nunca decide.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from sdqe.adapters.base import TechAdapter
from sdqe.contracts import ExecutionReport, MutationStatus, StepError, TestOutcome
from sdqe.contracts.spec import Requirement, SpecDocument
from sdqe.contracts.spec_mutation import (
    CodeEdit,
    ExperimentalTest,
    InvalidReason,
    MutantImplementation,
    OutOfCriterionFailure,
    RepresentationReview,
    SpecMutant,
    SpecMutantResult,
    SpecMutationConfig,
    SpecMutationReport,
    SpecOperator,
    SuiteApproval,
    SurvivorProposal,
    TraceabilityFile,
)
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.mutation.engine import (
    Equivalence,
    compute_score,
    load_equivalences,
    targets,
    temporary_copy,
)
from sdqe.mutation.spec_operators import candidates_for, mutant_id, spread
from sdqe.project import Project, iter_files, tree_hash
from sdqe.redaction import redact
from sdqe.spec.parser import parse_file, sha256_text

MAX_EDITS = 5
MAX_CHANGED_LINES = 40
MAX_SOURCE_CHARS = 40_000
STEP = "mutacao_spec"


class FileImplementation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mutant_id: str
    origin: str = Field(min_length=1, description="'fixture' ou nome da pessoa")
    edits: list[CodeEdit] = Field(min_length=1)
    note: str = ""


class ImplementationsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str = "1.0"
    implementations: list[FileImplementation] = []


class ProposedMutant(BaseModel):
    model_config = ConfigDict(extra="forbid")
    criterion_id: str
    mutated_text: str = Field(min_length=1)
    rationale: str = Field(min_length=1)


class ProposalList(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mutants: list[ProposedMutant] = []


# ------------------------------------------------------------------ hashes e suíte


def _files_hash(project: Project, rels: list[str]) -> str:
    return tree_hash(project.root, [r for r in rels if (project.root / r).exists()])


def suite_status(project: Project, cfg: SpecMutationConfig, tests_sha: str) -> tuple[str, str]:
    """Suíte oficial só com aprovação humana registrada para ESTE conteúdo de testes."""
    path = project.inside(cfg.suite_approval)
    if not path.is_file():
        return (
            "experimental",
            "suíte experimental congelada: nenhuma aprovação humana registrada; "
            "o resultado não é validação oficial",
        )
    try:
        appr = SuiteApproval.model_validate_json(path.read_text(encoding="utf-8"))
    except ValidationError as exc:
        return (
            "experimental",
            f"aprovação da suíte inválida ({str(exc)[:120]}); tratada como experimental",
        )
    if appr.tests_sha256 != tests_sha:
        return (
            "experimental",
            "os testes mudaram desde a aprovação de "
            f"{appr.approved_by}; suíte tratada como experimental",
        )
    return "oficial", f"suíte aprovada por {appr.approved_by} em {appr.approved_at}"


# ------------------------------------------------------------------ mutantes


def mutated_spec_text(spec_text: str, mutant: SpecMutant) -> str:
    """Troca o texto do critério só na cópia; falha se o critério não for achado uma vez."""
    lines = spec_text.splitlines(keepends=True)
    hits = [i for i, ln in enumerate(lines) if f"{mutant.criterion_id}:" in ln]
    if len(hits) != 1:
        raise ValueError(f"{mutant.criterion_id} aparece {len(hits)} vezes na spec")
    i = hits[0]
    j = i + 1
    while j < len(lines) and lines[j].startswith((" ", "\t")) and lines[j].strip():
        j += 1
    prefix = lines[i][: lines[i].index(f"{mutant.criterion_id}:") + len(mutant.criterion_id) + 1]
    return "".join([*lines[:i], f"{prefix} {mutant.mutated_text}\n", *lines[j:]])


def _ai_proposals(
    req: Requirement, llm: StructuredLLM, limit: int
) -> tuple[list[SpecMutant], list[StepError]]:
    crits = [{"id": c.id, "texto": c.text} for c in req.criteria]
    prompt = (
        "Você propõe mutantes de ESPECIFICAÇÃO para avaliar uma suíte de testes. Cada mutante "
        "muda UMA regra de um critério de aceite de forma que uma implementação que obedeça "
        "ao texto mutado tenha comportamento observável diferente. Não reescreva o critério "
        "inteiro, não proponha mudanças só de redação, não invente valores de negócio novos "
        "além da mudança mínima. Responda com no máximo "
        f"{limit} mutantes.\nREQUISITO {req.id}: {req.title}\nDESCRIÇÃO: {req.description}\n"
        f"CRITÉRIOS: {json.dumps(crits, ensure_ascii=False)}"
    )
    try:
        resp = llm.ask(redact(prompt), ProposalList, task=f"mutante_spec:propor:{req.id}")
    except LLMError as exc:
        return [], [StepError(step=STEP, code="proposta_ia_falhou", message=str(exc)[:300])]
    known = {c.id: c for c in req.criteria}
    out: list[SpecMutant] = []
    errors: list[StepError] = []
    for p in resp.mutants[:limit]:
        crit = known.get(p.criterion_id)
        try:
            if crit is None:
                raise ValueError(f"critério desconhecido {p.criterion_id}")
            out.append(
                SpecMutant(
                    id=mutant_id(crit.id, p.mutated_text),
                    requirement_id=req.id,
                    criterion_id=crit.id,
                    operator=SpecOperator.IA,
                    original_text=crit.text,
                    mutated_text=" ".join(p.mutated_text.split()),
                    rationale=p.rationale,
                )
            )
        except ValueError as exc:
            errors.append(
                StepError(step=STEP, code="proposta_ia_descartada", message=str(exc)[:300])
            )
    return out, errors


def select_mutants(
    doc: SpecDocument,
    cfg: SpecMutationConfig,
    llm: StructuredLLM | None,
    measurable: set[str] | None = None,
) -> tuple[list[SpecMutant], list[StepError]]:
    """O limite vale para critérios mensuráveis (com teste que passa na linha de base).

    Critério sem teste utilizável recebe um único mutante, que sai Invalid e deixa a
    lacuna visível sem gastar o limite nem chamadas de IA.
    """
    chosen: list[SpecMutant] = []
    errors: list[StepError] = []
    for req in doc.requirements:
        pool = candidates_for(req)

        def ok(cid: str) -> bool:
            return measurable is None or cid in measurable

        if llm is not None and cfg.ai_proposals and any(ok(c.id) for c in req.criteria):
            extra, errs = _ai_proposals(req, llm, cfg.max_per_requirement)
            errors += errs
            ids = {m.id for m in pool}
            pool += [m for m in extra if m.id not in ids]
        chosen += spread([m for m in pool if ok(m.criterion_id)], cfg.max_per_requirement)
        seen: set[str] = set()
        for m in pool:
            if not ok(m.criterion_id) and m.criterion_id not in seen:
                seen.add(m.criterion_id)
                chosen.append(m)
    return chosen, errors


def render_diff(edits: list[CodeEdit]) -> str:
    """Diff legível: cada linha removida com '-', cada linha nova com '+'."""
    parts: list[str] = []
    for e in edits:
        parts.append(f"--- {e.file}")
        parts += [f"- {ln}" for ln in e.old.splitlines()]
        parts += [f"+ {ln}" for ln in e.new.splitlines()]
    return "\n".join(parts)


# ------------------------------------------------------------------ implementação


def _source_files(project: Project, adapter: TechAdapter) -> list[Path]:
    return targets(project, adapter)


def validate_edits(project: Project, adapter: TechAdapter, edits: list[CodeEdit]) -> str | None:
    """Regras determinísticas que a implementação mutante precisa cumprir."""
    if not edits:
        return "nenhuma alteração de código"
    if len(edits) > MAX_EDITS:
        return f"{len(edits)} alterações (limite {MAX_EDITS})"
    allowed = {f.relative_to(project.root).as_posix() for f in _source_files(project, adapter)}
    changed = 0
    for e in edits:
        if e.file not in allowed:
            return f"{e.file} não é código da aplicação (fora de source_paths ou é teste)"
        text = (project.root / e.file).read_text(encoding="utf-8")
        if text.count(e.old) != 1:
            return f"trecho de {e.file} aparece {text.count(e.old)} vezes (precisa ser único)"
        if e.old == e.new:
            return f"alteração sem efeito em {e.file}"
        changed += max(e.old.count("\n"), e.new.count("\n")) + 1
    if changed > MAX_CHANGED_LINES:
        return f"{changed} linhas alteradas (limite {MAX_CHANGED_LINES})"
    return None


def _ai_implementation(
    project: Project, adapter: TechAdapter, mutant: SpecMutant, llm: StructuredLLM
) -> MutantImplementation:
    sources: list[str] = []
    budget = MAX_SOURCE_CHARS
    for f in _source_files(project, adapter):
        body = f.read_text(encoding="utf-8")
        if len(body) > budget:
            continue
        budget -= len(body)
        sources.append(f"--- {f.relative_to(project.root).as_posix()}\n{body}")
    prompt = (
        "Implementação EXPERIMENTAL de um mutante de especificação. O critério original foi "
        "trocado pelo critério mutado abaixo. Altere o MÍNIMO do código da aplicação para que "
        "ele obedeça ao critério mutado e continue obedecendo a todas as outras regras. Não "
        "altere testes. Cada alteração troca um trecho exato e único ('old') por 'new'. "
        "O código atual obedece ao critério ORIGINAL; o objetivo é um programa que obedeça ao "
        "MUTADO e se comporte de forma diferente do original. Se o critério mutado só "
        "afrouxa a regra (permite mais comportamentos), implemente um comportamento que o "
        "mutado permite e o original proíbe. Só devolva edits vazio, com a explicação em "
        "equivalent_claim, quando NENHUM comportamento observável permitido pelo mutado "
        "difere do original.\n"
        f"CRITÉRIO ORIGINAL ({mutant.criterion_id}): {mutant.original_text}\n"
        f"CRITÉRIO MUTADO: {mutant.mutated_text}\nCÓDIGO:\n" + "\n".join(sources)
    )
    return llm.ask(
        redact(prompt), MutantImplementation, task=f"mutante_spec:implementar:{mutant.id}"
    )


def _ai_review(
    mutant: SpecMutant, edits: list[CodeEdit], llm: StructuredLLM
) -> RepresentationReview:
    diff = render_diff(edits)
    prompt = (
        "Revisor independente. Responda se a alteração de código abaixo faz o programa "
        "obedecer ao CRITÉRIO MUTADO (e não ao original), sem mudar outras regras. Se não for "
        "possível afirmar, responda represents=false.\n"
        f"CRITÉRIO ORIGINAL: {mutant.original_text}\nCRITÉRIO MUTADO: {mutant.mutated_text}\n"
        f"ALTERAÇÃO:\n{diff}"
    )
    return llm.ask(redact(prompt), RepresentationReview, task=f"mutante_spec:revisar:{mutant.id}")


def _apply(copy: Path, edits: list[CodeEdit]) -> list[Path]:
    touched: list[Path] = []
    for e in edits:
        target = copy / e.file
        if target.is_symlink() or copy.resolve() not in target.resolve().parents:
            raise ValueError(f"alteração fora da cópia isolada: {e.file}")
        text = target.read_text(encoding="utf-8")
        target.write_text(text.replace(e.old, e.new, 1), encoding="utf-8")
        touched.append(target)
    return touched


# ------------------------------------------------------------------ classificação


def classify(
    mutant: SpecMutant,
    baseline: dict[str, TestOutcome],
    criterion_of: dict[str, list[str]],
    report: ExecutionReport,
    equivalence: Equivalence | None,
) -> dict[str, object]:
    """Decide o estado a partir dos resultados; puro e determinístico."""
    if any(e.code == "tempo_esgotado" for e in report.errors):
        return {"status": None, "evidence": "tempo esgotado: sem evidência para classificar"}
    relevant = sorted(t for t, cids in criterion_of.items() if mutant.criterion_id in cids)
    if not relevant:
        # Ausência de cobertura não torna o mutante inválido: ele só não foi medido.
        return {
            "status": MutationStatus.NOT_MEASURED,
            "evidence": f"nenhum teste de referência está ligado a {mutant.criterion_id}",
        }
    usable = [t for t in relevant if baseline.get(t) is TestOutcome.PASSED]
    if not usable:
        return {
            "status": MutationStatus.INVALID,
            "invalid_reason": InvalidReason.FALHA_PREEXISTENTE,
            "relevant_tests": relevant,
            "evidence": "os testes do critério já não passavam antes da mutação: "
            + ", ".join(relevant),
        }
    now = {r.test_id: r.outcome for r in report.results}
    killing = [t for t in usable if now.get(t) is TestOutcome.FAILED]
    others = sorted(
        t
        for t, o in now.items()
        if t not in relevant
        and o is not TestOutcome.PASSED
        and baseline.get(t) is TestOutcome.PASSED
    )
    diagnosis = [
        OutOfCriterionFailure(
            test=t,
            linked_criteria=sorted(criterion_of.get(t, [])),
            diagnosis="dependencia_ou_alteracao_indevida"
            if criterion_of.get(t)
            else "associacao_ausente",
        )
        for t in others
    ]
    base: dict[str, object] = {
        "relevant_tests": usable,
        "other_failures": others,
        "out_of_criterion": diagnosis,
        "needs_human_review": bool(others),
    }
    if killing:
        note = (
            f"; também falharam testes de outros critérios: {', '.join(others)}" if others else ""
        )
        contradicted = (
            "; a equivalência registrada é contradita pelos testes" if equivalence else ""
        )
        return {
            **base,
            "status": MutationStatus.KILLED,
            "killing_tests": killing,
            "evidence": f"{len(killing)} de {len(usable)} teste(s) do critério detectaram a "
            f"regra mutada{note}{contradicted}",
        }
    missing = [t for t in usable if now.get(t) is not TestOutcome.PASSED]
    if missing:
        return {
            **base,
            "status": MutationStatus.INVALID,
            "invalid_reason": InvalidReason.NAO_EXECUTOU,
            "evidence": "testes do critério não executaram com a implementação mutante: "
            + ", ".join(missing),
        }
    if others:
        # Nunca Killed e nunca Invalid automático: fica sem classificação, fora do score, com
        # a evidência guardada para revisão humana (decisão de 04/12/2026).
        return {
            **base,
            "status": None,
            "evidence": "só falharam testes fora do critério mutado ("
            + ", ".join(others)
            + "); sem classificação até revisão humana: associação ausente, dependência "
            "entre requisitos, alteração indevida do mutante ou evidência insuficiente",
        }
    if equivalence is not None:
        return {
            **base,
            "status": MutationStatus.EQUIVALENT,
            "equivalence_justification": equivalence.justification,
            "evidence": "todos os testes passaram; evidência de equivalência: "
            + equivalence.evidence,
        }
    return {
        **base,
        "status": MutationStatus.SURVIVED,
        "evidence": f"os {len(usable)} teste(s) do critério passaram com a regra mutada",
    }


# ------------------------------------------------------------------ execução


def _load_impls(path: Path) -> tuple[dict[str, FileImplementation], StepError | None]:
    if not path.is_file():
        return {}, None
    try:
        data = ImplementationsFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, ValidationError) as exc:
        return {}, StepError(step=STEP, code="implementacoes_invalidas", message=str(exc)[:500])
    return {i.mutant_id: i for i in data.implementations}, None


def _criterion_map(
    report: ExecutionReport, links: TraceabilityFile | None = None
) -> dict[str, list[str]]:
    out = {r.test_id: list(r.criterion_ids) for r in report.results}
    for link in links.links if links else []:
        verified = [c for c in link.criteria if link.coverage.get(c) != "sem_cobertura"]
        for tid, cids in out.items():
            if link.test in tid:
                cids += [c for c in verified if c not in cids]
    return out


_COVERAGE_RANK = {"completa": 3, "parcial": 2, "indeterminada": 1, "sem_cobertura": 0}


def criterion_coverage(links: TraceabilityFile | None) -> dict[str, str]:
    """Melhor cobertura declarada por critério (indeterminada quando não declarada)."""
    best: dict[str, str] = {}
    for link in links.links if links else []:
        for c in link.criteria:
            cov = link.coverage.get(c, "indeterminada")
            if c not in best or _COVERAGE_RANK[cov] > _COVERAGE_RANK[best[c]]:
                best[c] = cov
    return dict(sorted(best.items()))


def load_traceability(path: Path) -> tuple[TraceabilityFile | None, str, StepError | None]:
    base = "pelo ID do critério no nome do teste"
    if not path.is_file():
        return None, base, None
    try:
        data = TraceabilityFile.model_validate_json(path.read_text(encoding="utf-8"))
    except ValidationError as exc:
        err = StepError(step=STEP, code="rastreabilidade_invalida", message=str(exc)[:500])
        return None, base, err
    inferred = sorted({e.author for e in data.links if e.origin == "inferida"})
    note = f"{base} e por {len(data.links)} ligação(ões) do arquivo de rastreabilidade"
    if inferred:
        note += (
            f"; ligações inferidas (sem aprovação humana) por {', '.join(inferred)}: "
            "o resultado depende delas"
        )
    return data, note, None


def _evaluate(
    project: Project,
    adapter: TechAdapter,
    cfg: SpecMutationConfig,
    mutant: SpecMutant,
    spec_text: str,
    baseline: ExecutionReport,
    impls: dict[str, FileImplementation],
    eq: dict[str, Equivalence],
    llm: StructuredLLM | None,
    links: TraceabilityFile | None = None,
) -> SpecMutantResult:
    start = time.monotonic()
    mutated_spec = mutated_spec_text(spec_text, mutant)
    head: dict[str, object] = {"mutant": mutant, "mutated_spec_sha256": sha256_text(mutated_spec)}

    def done(**kw: object) -> SpecMutantResult:
        return SpecMutantResult.model_validate(
            {**head, **kw, "duration_s": time.monotonic() - start}
        )

    # Antes de gastar IA: sem teste do critério que passe na linha de base, não há o que medir.
    early = classify(mutant, _outcomes(baseline), _criterion_map(baseline, links), baseline, None)
    if (
        early.get("status") is MutationStatus.NOT_MEASURED
        or early.get("invalid_reason") is InvalidReason.FALHA_PREEXISTENTE
    ):
        return done(implementation_origin="nenhuma", **early)
    claim: str | None = None
    if mutant.id in impls:
        fi = impls[mutant.id]
        edits, origin, note, representation = fi.edits, "arquivo", fi.origin, "declarada_em_arquivo"
    elif llm is not None:
        impl = _ai_implementation(project, adapter, mutant, llm)
        edits, origin, note, representation = impl.edits, "ia", "", "nao_verificada"
        claim = impl.equivalent_claim
    else:
        edits, origin, note, representation = [], "nenhuma", "", "nao_verificada"
    head.update(
        implementation_origin=origin,
        implementation_note=note,
        edits=edits,
        ai_equivalence_claim=claim,
    )
    if not edits:
        if mutant.id in eq:
            e = eq[mutant.id]
            return done(
                status=MutationStatus.EQUIVALENT,
                equivalence_justification=e.justification,
                representation=representation,
                evidence=f"sem alteração de código; evidência de equivalência: {e.evidence}",
            )
        return done(
            status=MutationStatus.INVALID,
            invalid_reason=InvalidReason.SEM_IMPLEMENTACAO,
            representation=representation,
            evidence="nenhuma implementação experimental"
            + (f"; a IA afirma equivalência (não verificada): {claim}" if claim else ""),
        )
    problem = validate_edits(project, adapter, edits)
    if problem:
        return done(
            status=MutationStatus.INVALID,
            invalid_reason=InvalidReason.IMPLEMENTACAO,
            representation=representation,
            evidence=f"implementação recusada: {problem}",
        )
    if origin == "ia" and cfg.review and llm is not None:
        rev = _ai_review(mutant, edits, llm)
        if not rev.represents:
            return done(
                status=MutationStatus.INVALID,
                invalid_reason=InvalidReason.NAO_REPRESENTA,
                representation="rejeitada_pela_ia",
                evidence=f"a revisão não confirmou que o código segue a regra mutada: {rev.reason}",
            )
        representation = "revisada_por_ia"
    head["representation"] = representation
    runner = adapter.with_restricted_env().with_timeout(cfg.timeout_s)
    with temporary_copy(project.root, adapter.ignored_dirs()) as copy:
        spec_copy = copy / project.config.spec
        if spec_copy.is_symlink():
            spec_copy.unlink()  # nunca escrever através de um link para fora da cópia
        spec_copy.write_text(mutated_spec, encoding="utf-8")
        for target in _apply(copy, edits):
            syntax = adapter.check_syntax(target)
            if syntax is not None:
                return done(
                    status=MutationStatus.INVALID,
                    invalid_reason=InvalidReason.NAO_COMPILA,
                    evidence=f"não compila: {syntax}"[:1000],
                )
        report = runner.run(copy, project.test_paths)
    verdict = classify(
        mutant, _outcomes(baseline), _criterion_map(baseline, links), report, eq.get(mutant.id)
    )
    if verdict.get("status") is None and not verdict.get("evidence"):
        verdict["evidence"] = "sem classificação"
    return done(**verdict)


def _outcomes(report: ExecutionReport) -> dict[str, TestOutcome]:
    return {r.test_id: r.outcome for r in report.results}


def _count(results: list[SpecMutantResult], s: MutationStatus) -> int:
    return sum(1 for r in results if r.status is s)


PROPOSALS_DIR = "propostas-testes"


def _proposal_prompt(
    project: Project, adapter: TechAdapter, r: SpecMutantResult, example: str
) -> str:
    return (
        "Um mutante de especificação sobreviveu: a suíte não percebeu a regra mutada. Escreva "
        "UM arquivo de teste EXPERIMENTAL que falharia com a implementação mutante e passaria "
        "com uma implementação que obedece ao critério ORIGINAL. Os resultados esperados "
        "devem sair SÓ do texto da especificação original (critério e descrição), nunca do "
        "código. Se a spec original não determina o comportamento que distingue o mutante, "
        "devolva code vazio e explique em spec_gap qual informação falta.\n"
        f"{adapter.generation_guidance()}\n"
        f"CRITÉRIO ORIGINAL ({r.mutant.criterion_id}): {r.mutant.original_text}\n"
        f"CRITÉRIO MUTADO: {r.mutant.mutated_text}\n"
        f"ALTERAÇÃO DO MUTANTE:\n{render_diff(r.edits)}\n"
        f"TESTES EXISTENTES DO CRITÉRIO: {', '.join(r.relevant_tests)}\n"
        f"EXEMPLO DE TESTE DO PROJETO (só forma):\n{example}"
    )


def _example_test(project: Project) -> str:
    for rel in project.test_paths:
        for f in iter_files(project.inside(rel), project.root):
            if f.suffix in {".py", ".js", ".ts", ".kt", ".java", ".dart", ".cs"}:
                return f.read_text(encoding="utf-8", errors="replace")[:4000]
    return ""


def investigate_survivor(
    project: Project,
    adapter: TechAdapter,
    cfg: SpecMutationConfig,
    r: SpecMutantResult,
    llm: StructuredLLM,
) -> SurvivorProposal:
    """Propõe e confere um teste experimental; grava só em .sdqe, nunca na suíte."""
    prompt = _proposal_prompt(project, adapter, r, _example_test(project))
    task = f"mutante_spec:investigar:{r.mutant.id}"
    prop = llm.ask(redact(prompt), ExperimentalTest, task=task)
    if prop.spec_gap and not prop.code.strip():
        return SurvivorProposal(
            mutant_id=r.mutant.id,
            status="lacuna_na_spec",
            evidence=f"a spec original não decide o caso: {prop.spec_gap}",
        )
    if not prop.code.strip():
        return SurvivorProposal(mutant_id=r.mutant.id, status="nao_gerado", evidence="sem código")
    name = adapter.test_file_name(f"EXP-{r.mutant.id[-8:]}")
    out_dir = project.state_dir / PROPOSALS_DIR / r.mutant.id
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / name).write_text(prop.code, encoding="utf-8")
    (out_dir / "LEIA-ME.md").write_text(
        f"Proposta EXPERIMENTAL para o sobrevivente {r.mutant.id}. Não faz parte da suíte.\n"
        f"Critério original: {r.mutant.original_text}\nMutado: {r.mutant.mutated_text}\n"
        f"Explicação: {prop.explanation}\n",
        encoding="utf-8",
    )
    rel = f"{project.config.generated_tests_dir}/{name}"
    runner = adapter.with_restricted_env().with_timeout(cfg.timeout_s)
    outcomes: list[ExecutionReport] = []
    for edits in ([], r.edits):
        with temporary_copy(project.root, adapter.ignored_dirs()) as copy:
            dst = copy / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(prop.code, encoding="utf-8")
            _apply(copy, edits)
            outcomes.append(runner.run(copy, [rel]))
    orig, mut = outcomes
    ok_orig = bool(orig.results) and all(x.outcome is TestOutcome.PASSED for x in orig.results)
    fails_mut = any(x.outcome is TestOutcome.FAILED for x in mut.results)
    status: Literal["teste_valido", "teste_rejeitado"] = (
        "teste_valido" if ok_orig and fails_mut else "teste_rejeitado"
    )
    why = (
        "passa com a implementação original e falha com a mutante"
        if status == "teste_valido"
        else f"original passou: {ok_orig}; mutante falhou: {fails_mut}"
    )
    return SurvivorProposal(
        mutant_id=r.mutant.id,
        status=status,
        file=(out_dir / name).relative_to(project.root).as_posix(),
        evidence=f"{why}. Aguarda revisão humana; não foi promovido.",
    )


def _by_operator(results: list[SpecMutantResult]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for r in results:
        key = (
            r.invalid_reason.value
            if r.invalid_reason
            else (r.status.value if r.status else "sem_classificacao")
        )
        bucket = out.setdefault(r.mutant.operator.value, {})
        bucket[key] = bucket.get(key, 0) + 1
    return out


def run_spec_mutations(
    project: Project,
    adapter: TechAdapter,
    cfg: SpecMutationConfig,
    llm: StructuredLLM | None,
    only: set[str] | None = None,
) -> SpecMutationReport:
    errors: list[StepError] = []
    spec_path = project.spec_path
    spec_text = spec_path.read_text(encoding="utf-8")
    doc = parse_file(spec_path).document
    source_rels = list(project.config.source_paths)
    tests_rels = list(project.test_paths)
    before = (
        sha256_text(spec_text),
        _files_hash(project, tests_rels),
        _files_hash(project, source_rels),
    )
    suite, suite_note = suite_status(project, cfg, before[1])
    impls, err = _load_impls(project.inside(cfg.implementations))
    if err:
        errors.append(err)
    eq, eq_err = load_equivalences(project.inside(cfg.equivalences))
    if eq_err:
        errors.append(eq_err.model_copy(update={"step": STEP}))
    links, trace_note, trace_err = load_traceability(project.inside(cfg.traceability))
    if trace_err:
        errors.append(trace_err)
    runner = adapter.with_restricted_env().with_timeout(cfg.timeout_s)
    with temporary_copy(project.root, adapter.ignored_dirs()) as copy:
        baseline = runner.run(copy, tests_rels)
    results: list[SpecMutantResult] = []
    crit_map = _criterion_map(baseline, links)
    measurable = {
        c
        for t, cids in crit_map.items()
        if _outcomes(baseline).get(t) is TestOutcome.PASSED
        for c in cids
    }
    if only:
        doc = doc.model_copy(
            update={
                "requirements": tuple(
                    r.model_copy(update={"criteria": tuple(c for c in r.criteria if c.id in only)})
                    for r in doc.requirements
                    if any(c.id in only for c in r.criteria)
                )
            }
        )
    mutants, sel_errors = select_mutants(doc, cfg, llm, measurable)
    errors += sel_errors
    for m in mutants:
        try:
            results.append(
                _evaluate(project, adapter, cfg, m, spec_text, baseline, impls, eq, llm, links)
            )
        except (LLMError, ValueError, OSError) as exc:
            errors.append(
                StepError(
                    step=STEP,
                    code="falha_sdqe",
                    message=f"{m.id}: {type(exc).__name__}: {exc}"[:500],
                )
            )
    after = (
        sha256_text(spec_path.read_text(encoding="utf-8")),
        _files_hash(project, tests_rels),
        _files_hash(project, source_rels),
    )
    intact = before == after
    if not intact:
        errors.append(
            StepError(
                step=STEP,
                code="originais_alterados",
                message="spec, testes ou código original mudaram durante a execução",
            )
        )
    for r in results:
        if r.status is None:
            errors.append(
                StepError(
                    step=STEP,
                    code="revisao_humana_necessaria"
                    if r.needs_human_review
                    else "mutacao_nao_classificada",
                    message=f"{r.mutant.id}: {r.evidence}",
                )
            )
    proposals: list[SurvivorProposal] = []
    if llm is not None and cfg.investigate_survivors:
        for r in results:
            if r.status is MutationStatus.SURVIVED:
                try:
                    proposals.append(investigate_survivor(project, adapter, cfg, r, llm))
                except (LLMError, OSError) as exc:
                    errors.append(
                        StepError(
                            step=STEP,
                            code="investigacao_falhou",
                            message=f"{r.mutant.id}: {exc}"[:300],
                        )
                    )
    k, s = _count(results, MutationStatus.KILLED), _count(results, MutationStatus.SURVIVED)
    score, display = compute_score(k, s, True)
    passed = sorted(t for t, o in _outcomes(baseline).items() if o is TestOutcome.PASSED)
    return SpecMutationReport(
        spec_sha256=before[0],
        tests_sha256=before[1],
        source_sha256=before[2],
        suite=suite,  # type: ignore[arg-type]
        suite_note=suite_note,
        traceability_note=trace_note,
        criterion_coverage=criterion_coverage(links),  # type: ignore[arg-type]
        max_per_requirement=cfg.max_per_requirement,
        baseline_passed=passed,
        baseline_not_passed=sorted(set(_outcomes(baseline)) - set(passed)),
        mutants=results,
        killed=k,
        survived=s,
        invalid=_count(results, MutationStatus.INVALID),
        equivalent=_count(results, MutationStatus.EQUIVALENT),
        indeterminate=_count(results, MutationStatus.INDETERMINATE),
        not_measured=_count(results, MutationStatus.NOT_MEASURED),
        unclassified=sum(1 for r in results if r.status is None),
        score=score,
        score_display=display,
        originals_intact=intact,
        by_operator=_by_operator(results),
        survivor_proposals=proposals,
        errors=errors,
    )


def suite_fingerprint(project: Project) -> str:
    """Hash dos arquivos de teste, o mesmo que a aprovação da suíte oficial precisa citar."""
    return _files_hash(project, list(project.test_paths))
