"""Agente 5 — Analisador de Mutações (RF06, RNF03).

Regras aprovadas (decisões redefinidas em 03/12/2026): cópia temporária; uma mutação por
vez; cópia descartada antes da próxima; somente código da aplicação; testes de referência
antes; ``Equivalent`` só com justificativa verificável; código que não inicia ou não
compila é ``Invalid``; falha do próprio SDQE torna a execução incompleta;
score = Killed / (Killed + Survived) × 100, ``N/A`` sem mutações válidas ou com
referência falha; score informativo, sem mínimo.

Escolhas de implementação:

* Cópia nova da aplicação (sem ``.git``, ``.sdqe`` e caches) para a referência e para cada
  mutação; ``node_modules`` e ``.venv`` entram como links somente para leitura de uso.
* Alvos: arquivos em ``source_paths`` com extensão da integração, excluindo arquivos de
  teste. Ordem determinística; ``max_mutants`` reparte a amostra entre os arquivos
  (rodízio: 1ª mutação de cada arquivo, depois a 2ª...), para não gastar o limite todo
  nos primeiros arquivos em ordem alfabética.
* Classificação: erro de sintaxe, ou testes que não conseguiram rodar sem nenhuma
  asserção falhando -> ``Invalid`` (o código mutado não iniciou); algum teste falhou por
  asserção ou exceção durante o teste -> ``Killed``; todos passaram -> ``Survived``
  (ou ``Equivalent`` se houver justificativa registrada). Tempo esgotado não se encaixa
  nos quatro estados aprovados:
  a mutação fica sem classificação, fora do score, e a execução é marcada incompleta.
* Integridade: hash dos arquivos originais antes e depois; divergência é erro.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from sdqe.adapters.base import TechAdapter
from sdqe.contracts import (
    MutantResult,
    MutationReport,
    MutationStatus,
    StepError,
    TestOutcome,
)
from sdqe.mutation.operators import Mutation, mutations_for
from sdqe.project import IGNORED_DIRS, Project, iter_files, tree_hash

LINKED_DIRS = {"node_modules", ".venv", "venv"}


class Equivalence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mutation_id: str
    justification: str = Field(min_length=20)
    evidence: str = Field(min_length=1, description="Onde verificar: trecho, teste ou prova")


class EquivalenceFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str = "1.0"
    equivalences: list[Equivalence] = []


def spread_sample(muts: list[Mutation], limit: int) -> list[Mutation]:
    """Escolhe até ``limit`` mutações em rodízio entre arquivos, mantendo a ordem de cada um."""
    by_file: dict[str, list[Mutation]] = {}
    for m in muts:
        by_file.setdefault(m.file, []).append(m)
    out: list[Mutation] = []
    queues = list(by_file.values())
    i = 0
    while len(out) < limit and any(i < len(q) for q in queues):
        out += [q[i] for q in queues if i < len(q)][: limit - len(out)]
        i += 1
    return out


def load_equivalences(path: Path) -> tuple[dict[str, Equivalence], StepError | None]:
    if not path.is_file():
        return {}, None
    try:
        data = EquivalenceFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, ValidationError) as exc:
        return {}, StepError(step="mutacao", code="equivalencias_invalidas", message=str(exc)[:500])
    return {e.mutation_id: e for e in data.equivalences}, None


def compute_score(killed: int, survived: int, reference_ok: bool) -> tuple[float | None, str]:
    if not reference_ok:
        return None, "N/A (testes de referência falharam)"
    if killed + survived == 0:
        return None, "N/A (sem mutações válidas)"
    score = killed / (killed + survived) * 100
    return score, f"{score:.1f}%"


def _ignore(directory: str, names: list[str], extra: frozenset[str] = frozenset()) -> set[str]:
    return {n for n in names if n in IGNORED_DIRS or n in extra}


@contextmanager
def temporary_copy(root: Path, extra_ignored: set[str] | None = None) -> Iterator[Path]:
    tmp = Path(tempfile.mkdtemp(prefix="sdqe-mut-"))
    extra = frozenset(extra_ignored or ())
    try:
        dst = tmp / root.name
        shutil.copytree(root, dst, ignore=lambda d, names: _ignore(d, names, extra), symlinks=True)
        for name in LINKED_DIRS:
            if (root / name).is_dir():
                (dst / name).symlink_to(root / name, target_is_directory=True)
        yield dst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def targets(project: Project, adapter: TechAdapter) -> list[Path]:
    out: list[Path] = []
    test_bases = [
        project.inside(p) for p in {project.config.generated_tests_dir, *project.test_paths}
    ]
    for rel in project.config.source_paths:
        for f in iter_files(project.inside(rel), project.root):
            r = f.relative_to(project.root)
            if f.suffix not in adapter.source_suffixes or adapter.is_test_file(r):
                continue
            if any(b == f or b in f.parents for b in test_bases):
                continue
            out.append(f)
    return sorted(set(out))


def enumerate_mutations(project: Project, adapter: TechAdapter) -> list[Mutation]:
    muts: list[Mutation] = []
    for f in targets(project, adapter):
        rel = f.relative_to(project.root).as_posix()
        muts += mutations_for(adapter.language, f.read_text(encoding="utf-8"), rel)
    return muts


def _whole_tree_hash(root: Path, extra_ignored: set[str] | None = None) -> str:
    skip = IGNORED_DIRS | (extra_ignored or set())
    return tree_hash(root, [p.name for p in sorted(root.iterdir()) if p.name not in skip])


def _evaluate(
    m: Mutation, project: Project, adapter: TechAdapter, eq: dict[str, Equivalence]
) -> MutantResult:
    base = MutantResult(
        id=m.id,
        family=m.family,
        file=m.file,
        line=m.line,
        column=m.column,
        original=m.original,
        replacement=m.replacement,
        status=None,
        evidence="",
    )
    start = time.monotonic()
    with temporary_copy(project.root, adapter.ignored_dirs()) as copy:
        target = copy / m.file
        target.write_text(m.apply(target.read_text(encoding="utf-8")), encoding="utf-8")
        syntax = adapter.check_syntax(target)
        if syntax is not None:
            return base.model_copy(
                update={
                    "status": MutationStatus.INVALID,
                    "evidence": f"não compila: {syntax}"[:1000],
                    "duration_s": time.monotonic() - start,
                }
            )
        report = adapter.run(copy, project.test_paths)
    elapsed = time.monotonic() - start
    if any(e.code == "tempo_esgotado" for e in report.errors):
        return base.model_copy(
            update={
                "evidence": "tempo esgotado: sem evidência para classificar",
                "duration_s": elapsed,
            }
        )
    results = report.results
    failed = [r.test_id for r in results if r.outcome is TestOutcome.FAILED]
    not_run = [r for r in results if r.outcome is TestOutcome.ERROR]
    if not results or (not_run and not failed):
        # Nenhuma asserção detectou a mutação e há testes que não conseguiram rodar:
        # o código mutado não iniciou (ex.: falha ao importar o módulo).
        msg = (
            not_run[0].message
            if not_run
            else (report.errors[0].message if report.errors else "sem resultados")
        )
        return base.model_copy(
            update={
                "status": MutationStatus.INVALID,
                "evidence": f"a aplicação mutada não iniciou: {msg}"[:1000],
                "duration_s": elapsed,
            }
        )
    failing = failed
    if failing:
        return base.model_copy(
            update={
                "status": MutationStatus.KILLED,
                "killing_tests": failing,
                "evidence": f"{len(failing)} de {len(results)} teste(s) detectaram a mutação",
                "duration_s": elapsed,
            }
        )
    if m.id in eq:
        e = eq[m.id]
        return base.model_copy(
            update={
                "status": MutationStatus.EQUIVALENT,
                "equivalence_justification": e.justification,
                "evidence": f"{len(results)} teste(s) passaram; evidência de equivalência: "
                f"{e.evidence}",
                "duration_s": elapsed,
            }
        )
    return base.model_copy(
        update={
            "status": MutationStatus.SURVIVED,
            "evidence": f"todos os {len(results)} teste(s) passaram com a mutação",
            "duration_s": elapsed,
        }
    )


def run_mutations(project: Project, adapter: TechAdapter) -> MutationReport:
    adapter = adapter.with_timeout(project.config.mutation.timeout_s)
    errors: list[StepError] = []
    eq, eq_err = load_equivalences(project.inside(project.config.mutation.equivalences))
    if eq_err:
        errors.append(eq_err)
    if adapter.language == "nenhuma":
        errors.append(
            StepError(
                step="mutacao",
                code="mutacao_nao_suportada",
                message="a integração declara 'mutation': 'nenhuma'; nada foi mutado",
            )
        )
        return MutationReport(
            reference_passed=False,
            reference_message="mutação não suportada para esta integração",
            mutants=[],
            killed=0,
            survived=0,
            invalid=0,
            equivalent=0,
            unclassified=0,
            score=None,
            score_display="não suportada",
            originals_intact=True,
            errors=errors,
        )
    before = _whole_tree_hash(project.root, adapter.ignored_dirs())
    mutants: list[MutantResult] = []
    reference_ok = False
    reference_msg: str | None = None
    try:
        with temporary_copy(project.root, adapter.ignored_dirs()) as copy:
            ref = adapter.run(copy, project.test_paths)
        reference_ok = ref.global_success
        if not reference_ok:
            bad = [r for r in ref.results if r.outcome is not TestOutcome.PASSED]
            reference_msg = (
                "; ".join(f"{r.test_id}: {(r.message or '')[:200]}" for r in bad[:5])
                or "; ".join(e.message for e in ref.errors)
                or "testes de referência falharam"
            )
        if reference_ok:
            muts = enumerate_mutations(project, adapter)
            if project.config.mutation.max_mutants:
                muts = spread_sample(muts, project.config.mutation.max_mutants)
            for m in muts:
                try:
                    mutants.append(_evaluate(m, project, adapter, eq))
                except Exception as exc:
                    errors.append(
                        StepError(
                            step="mutacao",
                            code="falha_sdqe",
                            message=f"{m.id}: {type(exc).__name__}: {exc}",
                        )
                    )
    finally:
        after = _whole_tree_hash(project.root, adapter.ignored_dirs())
    intact = before == after
    if not intact:
        errors.append(
            StepError(
                step="mutacao",
                code="originais_alterados",
                message="os arquivos originais mudaram durante a execução",
            )
        )
    unclassified = [mr for mr in mutants if mr.status is None]
    for mr in unclassified:
        errors.append(
            StepError(
                step="mutacao", code="mutacao_nao_classificada", message=f"{mr.id}: {mr.evidence}"
            )
        )
    count = {s: sum(1 for m in mutants if m.status is s) for s in MutationStatus}
    score, display = compute_score(
        count[MutationStatus.KILLED], count[MutationStatus.SURVIVED], reference_ok
    )
    return MutationReport(
        reference_passed=reference_ok,
        reference_message=reference_msg,
        mutants=mutants,
        killed=count[MutationStatus.KILLED],
        survived=count[MutationStatus.SURVIVED],
        invalid=count[MutationStatus.INVALID],
        equivalent=count[MutationStatus.EQUIVALENT],
        unclassified=len(unclassified),
        score=score,
        score_display=display,
        originals_intact=intact,
        errors=errors,
    )
