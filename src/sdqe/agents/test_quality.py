"""Qualificação dos testes gerados (Agente 4, parte de qualidade da suíte).

Uma suíte que passa não prova que o critério foi validado. Cada teste sobe uma escada de
níveis e para no primeiro degrau que não cumpre:

``gerado`` -> ``executavel`` -> ``passou`` -> ``qualificado`` -> ``aprovado_humano`` -> ``oficial``

* ``executavel``: compila e foi executado pelo executor.
* ``passou``: passou em todas as repetições.
* ``qualificado``: passou, é estável nas repetições e não tem defeito estático
  (sem asserção, asserção tautológica, implementação usada como oráculo, mock do próprio
  comportamento testado, sem ligação com critério existente).
* ``aprovado_humano``: uma pessoa registrou a aprovação deste arquivo de teste (hash).
* ``oficial``: a suíte inteira foi aprovada (``sdqe aprovar-suite``) com o conteúdo atual.

Separado da escada: ``cobertura_parcial`` (o critério tem parte não testável ainda) e
``detecta_violacao`` (algum mutante da spec ou do código foi morto por este teste).
Nada aqui muda um teste ou um resultado esperado.

Escolha de implementação: análise estática completa para Python (``ast``); para as demais
linguagens, heurística por texto, marcada como tal no relatório.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from sdqe.adapters.base import TechAdapter, criterion_ids_in
from sdqe.contracts import ExecutionReport, MutationStatus, TestOutcome
from sdqe.contracts.spec import SpecDocument
from sdqe.contracts.spec_mutation import SpecMutationReport
from sdqe.mutation.engine import temporary_copy
from sdqe.mutation.spec_engine import suite_status
from sdqe.project import Project, iter_files, tree_hash

Level = Literal["gerado", "executavel", "passou", "qualificado", "aprovado_humano", "oficial"]
LEVELS: list[Level] = [
    "gerado",
    "executavel",
    "passou",
    "qualificado",
    "aprovado_humano",
    "oficial",
]
QUALIFIED = 3
TAUT_CONST = "assert com constante verdadeira"
DefectCode = Literal[
    "sem_assercao",
    "assercao_tautologica",
    "implementacao_como_oraculo",
    "mock_do_comportamento_testado",
    "sem_criterio",
    "criterio_inexistente",
    "instavel",
    "nao_compila",
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TestDefect(_Strict):
    code: DefectCode
    detail: str


class TestQuality(_Strict):
    test_id: str
    file: str | None
    criterion_ids: list[str]
    level: Level
    defects: list[TestDefect] = []
    runs: list[str] = Field(default=[], description="resultado de cada repetição")
    detects_violation: bool | None = Field(
        default=None, description="None = sem dados de mutação para este teste"
    )
    partial_coverage: bool = False
    static_analysis: Literal["completa", "heuristica", "nao_feita"] = "nao_feita"
    file_sha256: str | None = Field(
        default=None, description="conteúdo qualificado; outro conteúdo perde a qualificação"
    )


class CriterionQuality(_Strict):
    criterion_id: str
    tests: int
    best_level: Level | None
    qualified_tests: int
    detects_violation: bool | None
    partial_coverage: bool


class TestApproval(_Strict):
    file: str
    sha256: str = Field(min_length=64, max_length=64)
    approved_by: str = Field(min_length=1)
    approved_at: str = Field(min_length=1)


class TestApprovalsFile(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    approvals: list[TestApproval] = []


class TestQualityReport(_Strict):
    kind: Literal["test_quality"] = "test_quality"
    repetitions: int
    suite: Literal["oficial", "experimental"]
    tests: list[TestQuality]
    criteria: list[CriterionQuality]
    level_counts: dict[str, int]
    notes: list[str] = []


# ------------------------------------------------------------------ análise estática


def _app_modules(project: Project) -> set[str]:
    return {Path(p).parts[0] for p in project.config.source_paths}


def _calls(node: ast.AST) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name):
                out.add(f.id)
            elif isinstance(f, ast.Attribute):
                out.add(f.attr)
    return out


def _is_constant_true(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and bool(node.value) is True


def _python_defects(fn: ast.FunctionDef, app_names: set[str], mocked: set[str]) -> list[TestDefect]:
    defects: list[TestDefect] = []
    asserts = [n for n in ast.walk(fn) if isinstance(n, ast.Assert)]
    raises = [
        n
        for n in ast.walk(fn)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr in {"raises", "warns"}
    ]
    if not asserts and not raises:
        defects.append(TestDefect(code="sem_assercao", detail="nenhum assert nem pytest.raises"))
    for a in asserts:
        test = a.test
        if _is_constant_true(test):
            defects.append(TestDefect(code="assercao_tautologica", detail=TAUT_CONST))
            continue
        if isinstance(test, ast.Compare) and len(test.comparators) == 1:
            left, right = test.left, test.comparators[0]
            if ast.dump(left) == ast.dump(right):
                defects.append(
                    TestDefect(
                        code="assercao_tautologica",
                        detail=f"compara {ast.unparse(left)[:80]} com ele mesmo",
                    )
                )
                continue
            if isinstance(test.ops[0], ast.Eq | ast.NotEq):
                lc, rc = _calls(left) & app_names, _calls(right) & app_names
                if lc and rc:
                    defects.append(
                        TestDefect(
                            code="implementacao_como_oraculo",
                            detail="o esperado também vem da aplicação: "
                            + ast.unparse(a.test)[:160],
                        )
                    )
    used = _calls(fn)
    for name in sorted(mocked & used):
        defects.append(
            TestDefect(
                code="mock_do_comportamento_testado",
                detail=f"{name} da aplicação é substituído por mock e chamado no próprio teste",
            )
        )
    return defects


_MOCK_TARGET = re.compile(r"""(?:patch|setattr)\(\s*['"]([\w.]+)['"]""")


def python_test_defects(text: str, app_modules: set[str]) -> dict[str, list[TestDefect]]:
    """Defeitos estáticos por função de teste de um arquivo Python."""
    tree = ast.parse(text)
    app_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in app_modules:
                app_names |= {a.asname or a.name for a in node.names}
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in app_modules:
                    app_names.add(a.asname or a.name.split(".")[0])
    out: dict[str, list[TestDefect]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
            body = ast.unparse(node)
            mocked = {
                m.rsplit(".", 1)[-1]
                for m in _MOCK_TARGET.findall(body)
                if m.split(".")[0] in app_modules
            }
            for n in ast.walk(node):  # monkeypatch.setattr(modulo_da_app, "nome", ...)
                if (
                    isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute)
                    and n.func.attr == "setattr"
                    and len(n.args) >= 2
                    and isinstance(n.args[1], ast.Constant)
                    and isinstance(n.args[1].value, str)
                    and isinstance(n.args[0], ast.Name)
                    and n.args[0].id in app_names
                ):
                    mocked.add(n.args[1].value)
            out[node.name] = _python_defects(node, app_names, mocked & app_names | mocked)
    return out


_JS_TEST = re.compile(r"""\b(?:test|it)\(\s*(['"`])(?P<title>.+?)\1""")
_JS_ASSERT = re.compile(r"\b(?:expect|assert)\b")
_JS_TAUTOLOGY = re.compile(
    r"expect\(\s*(true|1|(['\"]).*?\2)\s*\)\.(?:toBe|toEqual)\(\s*\1\s*\)|assert\.(?:ok|equal)\(\s*true"
)


def text_test_defects(text: str) -> dict[str, list[TestDefect]]:
    """Heurística para linguagens sem analisador: blocos de test()/it() por título."""
    matches = list(_JS_TEST.finditer(text))
    out: dict[str, list[TestDefect]] = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[m.end() : end]
        defects: list[TestDefect] = []
        if not _JS_ASSERT.search(block):
            defects.append(TestDefect(code="sem_assercao", detail="bloco sem expect/assert"))
        if _JS_TAUTOLOGY.search(block):
            defects.append(TestDefect(code="assercao_tautologica", detail="expect de constante"))
        out[m["title"]] = defects
    return out


# ------------------------------------------------------------------ montagem


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _static_by_test(
    project: Project,
) -> tuple[dict[str, tuple[str, list[TestDefect], str]], list[str]]:
    """nome do teste -> (arquivo, defeitos, tipo de análise)."""
    table: dict[str, tuple[str, list[TestDefect], str]] = {}
    notes: list[str] = []
    mods = _app_modules(project)
    for rel in project.test_paths:
        for f in iter_files(project.inside(rel), project.root):
            text = f.read_text(encoding="utf-8", errors="replace")
            rel_f = f.relative_to(project.root).as_posix()
            if f.suffix == ".py":
                try:
                    found = python_test_defects(text, mods)
                except SyntaxError as exc:
                    notes.append(f"{rel_f} não compila: {exc.msg}")
                    table[rel_f] = (
                        rel_f,
                        [TestDefect(code="nao_compila", detail=str(exc.msg))],
                        "completa",
                    )
                    continue
                kind = "completa"
            else:
                found = text_test_defects(text)
                kind = "heuristica"
            for name, defects in found.items():
                table[name] = (rel_f, defects, kind)
    return table, notes


def _match(test_id: str, table: dict[str, tuple[str, list[TestDefect], str]]) -> str | None:
    name = test_id.rsplit("::", maxsplit=1)[-1].split("[", maxsplit=1)[0]
    if name in table:
        return name
    return next((k for k in table if k and k in test_id), None)


def _killers(spec_report: SpecMutationReport | None) -> tuple[set[str], set[str]] | None:
    """(testes que mataram mutante, critérios com mutante válido) ou None sem relatório."""
    if spec_report is None:
        return None
    valid = {MutationStatus.KILLED, MutationStatus.SURVIVED}
    measured = {m.mutant.criterion_id for m in spec_report.mutants if m.status in valid}
    return {t for m in spec_report.mutants for t in m.killing_tests}, measured


def _detects(
    test_id: str, crit: list[str], killers: tuple[set[str], set[str]] | None
) -> bool | None:
    """True se matou um mutante; False só se o critério teve mutante válido e não matou."""
    if killers is None:
        return None
    killed_by, measured = killers
    if test_id in killed_by:
        return True
    return False if set(crit) & measured else None


def latest_spec_mutation(project: Project) -> SpecMutationReport | None:
    runs = sorted((project.state_dir / "runs").glob("*/spec_mutation.json"))
    if not runs:
        return None
    return SpecMutationReport.model_validate_json(runs[-1].read_text(encoding="utf-8"))


def _approved_files(project: Project) -> dict[str, str]:
    path = project.state_dir / APPROVED_TESTS
    if not path.is_file():
        return {}
    data = TestApprovalsFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    return {a.file: a.sha256 for a in data.approvals}


APPROVED_TESTS = "testes-aprovados.json"


def _qualified_tests(project: Project) -> dict[str, str]:
    """teste -> sha256 do arquivo, para os testes ``qualificado`` (ou acima) da última
    qualificação gravada."""
    runs = project.state_dir / "runs"
    if not runs.is_dir():
        return {}
    for d in sorted(runs.iterdir(), reverse=True):
        path = d / "test_quality.json"
        if not path.is_file():
            continue
        try:
            rep = TestQualityReport.model_validate_json(path.read_text(encoding="utf-8"))
        except ValueError:
            return {}
        top = LEVELS.index("qualificado")
        return {
            t.test_id: t.file_sha256
            for t in rep.tests
            if t.file_sha256 and LEVELS.index(t.level) >= top
        }
    return {}


def approve_test_files(
    project: Project, files: list[str], by: str, when: str
) -> list[TestApproval]:
    """Ato humano: registra que ``by`` revisou estes arquivos de teste com o conteúdo atual."""
    if not by.strip():
        raise ValueError("informe quem aprova (--por)")
    path = project.state_dir / APPROVED_TESTS
    data = (
        TestApprovalsFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
        if path.is_file()
        else TestApprovalsFile()
    )
    roots = [project.inside(r).resolve() for r in project.test_paths]
    done: list[TestApproval] = []
    for raw in files:
        f = project.inside(raw).resolve()
        if not f.is_file() or not any(f.is_relative_to(r) for r in roots):
            raise ValueError(f"{raw}: não é um arquivo de teste do projeto (test_paths)")
        rel = f.relative_to(project.root.resolve()).as_posix()
        rec = TestApproval(file=rel, sha256=_file_sha(f), approved_by=by, approved_at=when)
        data.approvals = [a for a in data.approvals if a.file != rel] + [rec]
        done.append(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return done


def test_origins(
    project: Project, test_ids: list[str]
) -> tuple[dict[str, str], Literal["oficial", "experimental"]]:
    """Origem de cada teste para a cobertura (P-04), com a mesma regra da escada de níveis.

    experimental: gerado e sem aprovação; qualificada: nível ``qualificado`` na última
    ``sdqe qualificar`` com o conteúdo atual do arquivo (decisão automática, não é aprovação);
    aprovado_humano: arquivo aprovado por pessoa com o conteúdo atual; oficial: além disso, a
    suíte inteira aprovada (``aprovar-suite``). Só ``oficial`` vale para ``--exigir-oficial``.
    """
    suite_raw, _ = suite_status(
        project, project.config.spec_mutation, tree_hash(project.root, list(project.test_paths))
    )
    suite: Literal["oficial", "experimental"] = (
        "oficial" if suite_raw == "oficial" else "experimental"
    )
    approved = _approved_files(project)
    qualified = _qualified_tests(project)
    out: dict[str, str] = {}
    table: dict[str, tuple[str, list[TestDefect], str]] | None = None
    for tid in test_ids:
        file: str | None = tid.split("::", maxsplit=1)[0]
        if not file or not (project.root / file).is_file():
            if table is None:
                table = _static_by_test(project)[0]
            key = _match(tid, table)
            file = table[key][0] if key else None
        origin = "experimental"
        sha = _file_sha(project.root / file) if file and (project.root / file).is_file() else None
        if sha and approved.get(file or "") == sha:
            origin = "oficial" if suite == "oficial" else "aprovado_humano"
        elif sha and qualified.get(tid) == sha:
            origin = "qualificada"
        out[tid] = origin
    return out, suite


def qualify(
    project: Project,
    adapter: TechAdapter,
    doc: SpecDocument,
    *,
    repetitions: int = 3,
    partial: set[str] | None = None,
    spec_report: SpecMutationReport | None = None,
) -> TestQualityReport:
    runs: list[ExecutionReport] = []
    runner = adapter.with_restricted_env()
    for _ in range(repetitions):
        with temporary_copy(project.root, adapter.ignored_dirs()) as copy:
            runs.append(runner.run(copy, project.test_paths))
    table, notes = _static_by_test(project)
    known = {c.id for _, c in doc.all_criteria()}
    killers = _killers(spec_report)
    approved = _approved_files(project)
    suite, _ = suite_status(
        project, project.config.spec_mutation, tree_hash(project.root, list(project.test_paths))
    )
    ids = sorted({r.test_id for rep in runs for r in rep.results})
    tests: list[TestQuality] = []
    for tid in ids:
        outcomes = [
            next((r.outcome.value for r in rep.results if r.test_id == tid), "ausente")
            for rep in runs
        ]
        crit = criterion_ids_in(tid)
        key = _match(tid, table)
        file, defects, kind = table[key] if key else (None, [], "nao_feita")
        defects = list(defects)
        if not crit:
            defects.append(TestDefect(code="sem_criterio", detail="o nome não cita um critério"))
        elif any(c not in known for c in crit):
            defects.append(
                TestDefect(code="criterio_inexistente", detail=", ".join(sorted(set(crit) - known)))
            )
        if len(set(outcomes)) > 1:
            defects.append(TestDefect(code="instavel", detail=" / ".join(outcomes)))
        executed = any(o in (TestOutcome.PASSED.value, TestOutcome.FAILED.value) for o in outcomes)
        compiled = not any(d.code == "nao_compila" for d in defects)
        level: Level = "gerado"
        if executed and compiled:
            level = "executavel"
            if all(o == TestOutcome.PASSED.value for o in outcomes):
                level = "passou"
                if not defects:
                    level = "qualificado"
                    if file and approved.get(file) == _file_sha(project.root / file):
                        level = "aprovado_humano"
                        if suite == "oficial":
                            level = "oficial"
        path = project.root / file if file else None
        tests.append(
            TestQuality(
                test_id=tid,
                file=file,
                file_sha256=_file_sha(path) if path and path.is_file() else None,
                criterion_ids=crit,
                level=level,
                defects=defects,
                runs=outcomes,
                detects_violation=_detects(tid, crit, killers),
                partial_coverage=bool(partial and set(crit) & partial),
                static_analysis=kind,  # type: ignore[arg-type]
            )
        )
    criteria: list[CriterionQuality] = []
    for cid in sorted(known):
        mine = [t for t in tests if cid in t.criterion_ids]
        best = max((LEVELS.index(t.level) for t in mine), default=None)
        flags = [t.detects_violation for t in mine if t.detects_violation is not None]
        det = any(flags) if flags else None
        criteria.append(
            CriterionQuality(
                criterion_id=cid,
                tests=len(mine),
                best_level=LEVELS[best] if best is not None else None,
                qualified_tests=sum(
                    LEVELS.index(t.level) >= LEVELS.index("qualificado") for t in mine
                ),
                detects_violation=det,
                partial_coverage=bool(partial and cid in partial),
            )
        )
    counts: dict[str, int] = {lv: sum(t.level == lv for t in tests) for lv in LEVELS}
    if killers is None:
        notes.append("sem relatório de mutação da spec: 'detecta violação' não foi medido")
    return TestQualityReport(
        repetitions=repetitions,
        suite=suite,  # type: ignore[arg-type]
        tests=tests,
        criteria=criteria,
        level_counts=counts,
        notes=notes,
    )
