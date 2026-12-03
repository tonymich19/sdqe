"""RF03, RF06 e RNF03 com as integrações reais (pytest e node:test) sobre apps de exemplo.

As apps de exemplo são fixtures simuladas; não são as aplicações de cadastro e descontos.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from sdqe.adapters import NodeTestAdapter, PythonPytestAdapter, get_adapter
from sdqe.contracts import MutationStatus, TestOutcome
from sdqe.mutation.engine import enumerate_mutations, run_mutations
from sdqe.project import Project, tree_hash

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")


def test_python_executa_e_padroniza_resultados(app_python: Path) -> None:
    (app_python / "app" / "estoque.py").write_text(
        "def reservar(q, e):\n    return q < e\n\n\ndef frete_gratis(v, c):\n"
        "    return c and v >= 100\n",
        encoding="utf-8",
    )
    (app_python / "tests" / "sdqe" / "test_quebrado.py").write_text(
        "import modulo_que_nao_existe\n", encoding="utf-8"
    )
    rep = PythonPytestAdapter().run(app_python, ["tests/sdqe"])
    by = {r.name: r for r in rep.results}
    assert by["test_ca_001_recusa_acima_do_estoque"].outcome is TestOutcome.PASSED
    assert by["test_ca_002_aceita_igual_ao_estoque"].outcome is TestOutcome.FAILED
    assert by["test_ca_002_aceita_igual_ao_estoque"].criterion_ids == ["CA-002"]
    broken = [r for r in rep.results if r.outcome is TestOutcome.ERROR]
    assert broken
    assert "modulo_que_nao_existe" in (broken[0].message or "")
    assert rep.global_success is False


def test_python_collect_e_sintaxe(app_python: Path) -> None:
    ad = PythonPytestAdapter()
    f = app_python / "tests" / "sdqe" / "test_sdqe_rf_001.py"
    ids, err = ad.collect(app_python, f)
    assert err is None
    assert len(ids) == 2
    bad = app_python / "tests" / "sdqe" / "test_ruim.py"
    bad.write_text("def test_x(:\n", encoding="utf-8")
    assert ad.check_syntax(bad) is not None


@needs_node
def test_node_executa_e_padroniza_resultados(app_ts: Path) -> None:
    (app_ts / "test" / "sdqe" / "quebrado.test.ts").write_text(
        'import { x } from "./nao-existe.ts";\n', encoding="utf-8"
    )
    rep = NodeTestAdapter().run(app_ts, ["test/sdqe"])
    by = {r.name: r for r in rep.results}
    assert by["CA-001 recusa acima do estoque"].outcome is TestOutcome.PASSED
    assert by["CA-001 recusa acima do estoque"].criterion_ids == ["CA-001"]
    errs = [r for r in rep.results if r.outcome is TestOutcome.ERROR]
    assert errs
    assert "não carregou" in (errs[0].message or "")
    assert rep.global_success is False


@needs_node
def test_node_collect_e_sintaxe(app_ts: Path) -> None:
    ad = NodeTestAdapter()
    ids, err = ad.collect(app_ts, app_ts / "test" / "sdqe" / "sdqe-rf-001.test.ts")
    assert err is None
    assert len(ids) == 3
    bad = app_ts / "test" / "ruim.ts"
    bad.write_text("const x: = 1\n", encoding="utf-8")
    assert ad.check_syntax(bad) is not None
    assert ad.check_syntax(app_ts / "src" / "estoque.ts") is None


def _mutation_case(root: Path) -> None:
    project = Project.load(root)
    adapter = get_adapter(project.config.adapter)
    before = tree_hash(root, ["."])
    muts = enumerate_mutations(project, adapter)
    # Testes e configurações nunca são alvos.
    assert muts
    assert all(not m.file.startswith(("tests", "test/")) for m in muts)
    assert {m.family for m in muts} == {"comparador", "logico", "booleano", "limite_numerico"} - (
        {"booleano"}
    )
    rep = run_mutations(project, adapter)
    assert rep.reference_passed is True
    assert rep.originals_intact is True
    assert tree_hash(root, ["."]) == before
    assert len(rep.mutants) == len(muts)
    assert rep.killed + rep.survived + rep.invalid + rep.equivalent + rep.unclassified == len(muts)
    assert rep.killed > 0
    assert rep.survived > 0  # a suíte de exemplo é propositalmente incompleta
    valid = rep.killed + rep.survived
    assert rep.score == pytest.approx(rep.killed / valid * 100)
    for m in rep.mutants:
        if m.status is MutationStatus.KILLED:
            assert m.killing_tests
        assert m.evidence


def test_mutacoes_python(app_python: Path) -> None:
    _mutation_case(app_python)


@needs_node
def test_mutacoes_typescript(app_ts: Path) -> None:
    _mutation_case(app_ts)


def test_referencia_falha_da_score_na(app_python: Path) -> None:
    (app_python / "app" / "estoque.py").write_text(
        "def reservar(q, e):\n    return False\n\n\ndef frete_gratis(v, c):\n    return False\n",
        encoding="utf-8",
    )
    project = Project.load(app_python)
    rep = run_mutations(project, get_adapter("python-pytest"))
    assert rep.reference_passed is False
    assert rep.score is None
    assert rep.score_display.startswith("N/A")
    assert rep.mutants == []
    assert "test_ca_002" in (rep.reference_message or "")


def test_equivalent_exige_justificativa_registrada(app_python: Path) -> None:
    project = Project.load(app_python)
    ad = get_adapter("python-pytest")
    muts = enumerate_mutations(project, ad)
    survivor = next(m for m in muts if m.original == ">" and m.replacement == ">=")
    other = next(m for m in muts if m.original == "<=" and m.replacement == "<")
    eq_path = app_python / ".sdqe" / "equivalencias.json"
    eq_path.parent.mkdir(parents=True)
    eq_path.write_text(
        json.dumps(
            {
                "equivalences": [
                    {
                        "mutation_id": survivor.id,
                        "justification": "Justificativa fictícia, usada apenas para testar o registro.",
                        "evidence": "teste automatizado do SDQE",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    rep = run_mutations(project, ad)
    by = {m.id: m for m in rep.mutants}
    assert by[survivor.id].status is MutationStatus.EQUIVALENT
    assert by[survivor.id].equivalence_justification
    # Justificativa só vale para a mutação citada; outra sobrevivente continua Survived.
    survived = [m for m in rep.mutants if m.status is MutationStatus.SURVIVED]
    assert survived
    assert by[other.id].status is MutationStatus.KILLED
    assert rep.equivalent == 1
    valid = rep.killed + rep.survived
    assert rep.score == pytest.approx(rep.killed / valid * 100)


def test_justificativa_curta_e_recusada(app_python: Path) -> None:
    eq_path = app_python / ".sdqe" / "equivalencias.json"
    eq_path.parent.mkdir(parents=True)
    eq_path.write_text(
        json.dumps(
            {"equivalences": [{"mutation_id": "x", "justification": "curta", "evidence": "e"}]}
        ),
        encoding="utf-8",
    )
    project = Project.load(app_python)
    project.config.mutation.max_mutants = 1
    rep = run_mutations(project, get_adapter("python-pytest"))
    assert any(e.code == "equivalencias_invalidas" for e in rep.errors)
    assert rep.equivalent == 0


def test_mutacao_que_impede_importacao_e_invalid(app_python: Path) -> None:
    # Um número usado como argumento posicional de um built-in: 0 -> 1 quebra o import.
    (app_python / "app" / "carga.py").write_text("import sys\nVALOR = [10][0]\n", encoding="utf-8")
    (app_python / "tests" / "sdqe" / "test_carga.py").write_text(
        "from app.carga import VALOR\n\n\ndef test_ca_009_valor():\n    assert VALOR == 10\n",
        encoding="utf-8",
    )
    project = Project.load(app_python)
    rep = run_mutations(project, get_adapter("python-pytest"))
    idx = [m for m in rep.mutants if m.file == "app/carga.py" and m.original == "0"]
    assert idx
    assert idx[0].replacement == "1"
    assert idx[0].status is MutationStatus.INVALID
    assert "não iniciou" in idx[0].evidence


def test_tempo_esgotado_fica_sem_status_e_execucao_incompleta(app_python: Path) -> None:
    # Decisão do Tony (03/12/2026): sem status, fora do score, execução incompleta.
    (app_python / "app" / "laco.py").write_text(
        "def contar():\n    i = 0\n    while i < 3:\n        i += 1\n    return i\n",
        encoding="utf-8",
    )
    (app_python / "tests" / "sdqe" / "test_laco.py").write_text(
        "from app.laco import contar\n\n\ndef test_ca_010_laco():\n    assert contar() == 3\n",
        encoding="utf-8",
    )
    project = Project.load(app_python)
    project.config.mutation.timeout_s = 3
    rep = run_mutations(project, get_adapter("python-pytest"))
    by = {m.id: m for m in rep.mutants}
    hang = by["app/laco.py:4:14:limite_numerico:1->0"]  # i += 0 nunca termina
    assert hang.status is None
    assert "tempo esgotado" in hang.evidence
    assert rep.unclassified >= 1
    assert any(e.code == "mutacao_nao_classificada" for e in rep.errors)
    valid = rep.killed + rep.survived
    assert rep.score == pytest.approx(rep.killed / valid * 100)
