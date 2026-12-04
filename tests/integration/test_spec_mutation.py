"""Mutação da especificação de ponta a ponta na aplicação Python de exemplo.

As implementações mutantes vêm de um arquivo marcado como ``fixture``: são exemplos
escritos para o teste, não resultado de IA nem de uma aplicação real.
"""

from __future__ import annotations

import json
from pathlib import Path

from sdqe.contracts import MutationStatus
from sdqe.contracts.spec_mutation import InvalidReason, SpecMutantResult
from sdqe.mutation.spec_engine import SpecMutationConfig, run_spec_mutations, suite_fingerprint
from sdqe.pipeline import build_context
from sdqe.project import Project, tree_hash

ESTOQUE = "app/estoque.py"


def _adapter(root: Path):  # type: ignore[no-untyped-def]
    return build_context(root, "mutar-spec", use_llm=False).adapter


def _write(root: Path, rel: str, data: object) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _impl(mid: str, old: str, new: str, file: str = ESTOQUE) -> dict[str, object]:
    return {
        "mutant_id": mid,
        "origin": "fixture",
        "edits": [{"file": file, "old": old, "new": new}],
    }


def _by_id(results: list[SpecMutantResult]) -> dict[str, SpecMutantResult]:
    return {r.mutant.id: r for r in results}


def _setup(root: Path) -> None:
    _write(
        root,
        ".sdqe/mutantes-spec.json",
        {
            "implementations": [
                # CA-002 "aceita" -> "recusada": 5 de 5 passa a ser recusada.
                _impl("SM-CA-002-0a3e7deb", "quantidade <= estoque", "quantidade < estoque"),
                # CA-004 sem "não cadastrado": todo pedido de 150 paga frete.
                _impl(
                    "SM-CA-004-24da4f49",
                    "return cadastrado and valor >= 100",
                    "return cadastrado and valor >= 100 and valor != 150",
                ),
                # CA-003 "grátis" -> "cobrado": implementação que não compila.
                _impl(
                    "SM-CA-003-fac7f62a",
                    "return cadastrado and valor >= 100",
                    "return cadastrado and valor >= 100 and",
                ),
                # CA-001 invertido: tenta mexer no teste em vez da aplicação.
                _impl(
                    "SM-CA-001-fd49c73e",
                    "is False",
                    "is True",
                    file="tests/sdqe/test_sdqe_rf_001.py",
                ),
            ]
        },
    )
    _write(
        root,
        ".sdqe/equivalencias-spec.json",
        {
            "equivalences": [
                {
                    "mutation_id": "SM-CA-002-e6582ec1",
                    "justification": "dizer 'exatamente 5 em estoque' repete o que 'com 5 em estoque' já diz",
                    "evidence": "fixture de teste: equivalência escrita para o exemplo",
                }
            ]
        },
    )


REWORDED = (
    "Ao reservar 5 unidades de um item com exatamente 5 em estoque, a reserva deve ser aceita."
)


def _llm(fake_llm):  # type: ignore[no-untyped-def]
    """IA simulada: propõe uma reescrita equivalente e não implementa nada além disso."""
    return fake_llm(
        {
            "mutante_spec:propor": lambda p: {
                "mutants": [
                    {
                        "criterion_id": "CA-002",
                        "mutated_text": REWORDED,
                        "rationale": "reescrita (fixture)",
                    }
                ]
                if "RF-001" in p
                else []
            },
            "mutante_spec:implementar": {"edits": [], "equivalent_claim": "nada muda (fixture)"},
            "mutante_spec:revisar": {"represents": True, "reason": "fixture"},
        }
    )


def test_mutacao_da_spec_classifica_os_quatro_estados_sem_tocar_os_originais(
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    project = Project.load(app_python)
    originals = tree_hash(app_python, ["spec", "app", "tests"])
    report = run_spec_mutations(project, _adapter(app_python), SpecMutationConfig(), _llm(fake_llm))
    r = _by_id(report.mutants)

    assert r["SM-CA-002-0a3e7deb"].status is MutationStatus.KILLED
    assert r["SM-CA-002-0a3e7deb"].killing_tests == [
        "tests.sdqe.test_sdqe_rf_001::test_ca_002_aceita_igual_ao_estoque"
    ] or r["SM-CA-002-0a3e7deb"].killing_tests[0].endswith("test_ca_002_aceita_igual_ao_estoque")
    assert r["SM-CA-004-24da4f49"].status is MutationStatus.SURVIVED
    assert r["SM-CA-003-fac7f62a"].invalid_reason is InvalidReason.NAO_COMPILA
    assert r["SM-CA-002-e6582ec1"].status is MutationStatus.EQUIVALENT
    assert r["SM-CA-001-fd49c73e"].invalid_reason is InvalidReason.IMPLEMENTACAO
    no_impl = [m for m in report.mutants if not m.edits and m.status is MutationStatus.INVALID]
    assert no_impl
    assert all(m.invalid_reason is InvalidReason.SEM_IMPLEMENTACAO for m in no_impl)

    assert report.score_display == "50.0%"  # 1 Killed / (1 Killed + 1 Survived)
    assert report.originals_intact
    assert tree_hash(app_python, ["spec", "app", "tests"]) == originals
    assert report.suite == "experimental"
    assert "não é validação oficial" in report.suite_note
    assert all(
        len([m for m in report.mutants if m.mutant.requirement_id == q]) <= 5
        for q in ("RF-001", "RF-002")
    )


def test_falha_preexistente_bloqueia_o_mutante_do_criterio(app_python: Path) -> None:
    _setup(app_python)
    test_file = app_python / "tests/sdqe/test_sdqe_rf_001.py"
    test_file.write_text(
        test_file.read_text(encoding="utf-8").replace(
            "reservar(5, 5) is True", "reservar(5, 5) is False"
        ),
        encoding="utf-8",
    )
    project = Project.load(app_python)
    report = run_spec_mutations(project, _adapter(app_python), SpecMutationConfig(), None)
    m = _by_id(report.mutants)["SM-CA-002-0a3e7deb"]
    assert m.status is MutationStatus.INVALID
    assert m.invalid_reason is InvalidReason.FALHA_PREEXISTENTE
    assert any("test_ca_002" in t for t in report.baseline_not_passed)


def test_suite_oficial_so_com_aprovacao_humana_do_mesmo_conteudo(app_python: Path) -> None:
    project = Project.load(app_python)
    cfg = SpecMutationConfig(max_per_requirement=1)
    _write(
        app_python,
        ".sdqe/suite-oficial.json",
        {
            "approved_by": "Pessoa Fixture",
            "approved_at": "2026-12-04",
            "tests_sha256": suite_fingerprint(project),
        },
    )
    assert run_spec_mutations(project, _adapter(app_python), cfg, None).suite == "oficial"
    extra = app_python / "tests/sdqe/test_sdqe_rf_003.py"
    extra.write_text("def test_ca_009_x():\n    assert True\n", encoding="utf-8")
    report = run_spec_mutations(project, _adapter(app_python), cfg, None)
    assert report.suite == "experimental"
    assert "mudaram desde a aprovação" in report.suite_note


def test_ia_implementa_mas_revisao_e_alegacao_de_equivalencia_nao_decidem(
    app_python: Path, fake_llm
) -> None:
    calls: list[str] = []

    def implement(prompt: str) -> dict[str, object]:
        calls.append(prompt)
        if "CA-002" in prompt:
            return {
                "edits": [
                    {"file": ESTOQUE, "old": "quantidade <= estoque", "new": "quantidade < estoque"}
                ],
                "explanation": "5 de 5 passa a ser recusado",
            }
        return {"edits": [], "equivalent_claim": "a regra mutada não muda o comportamento"}

    llm = fake_llm(
        {
            "mutante_spec:propor": {"mutants": []},
            "mutante_spec:implementar": implement,
            "mutante_spec:revisar": {"represents": False, "reason": "não dá para afirmar"},
        }
    )
    project = Project.load(app_python)
    report = run_spec_mutations(project, _adapter(app_python), SpecMutationConfig(), llm)
    r = _by_id(report.mutants)
    assert r["SM-CA-002-0a3e7deb"].invalid_reason is InvalidReason.NAO_REPRESENTA
    assert r["SM-CA-002-0a3e7deb"].representation == "rejeitada_pela_ia"
    claimed = [m for m in report.mutants if m.ai_equivalence_claim]
    assert claimed
    assert all(m.status is MutationStatus.INVALID for m in claimed)
    assert report.equivalent == 0
    assert report.score is None  # sem mutantes válidos -> N/A


def test_cli_mutar_spec_sem_ia_e_aprovar_suite(app_python: Path, capsys) -> None:
    from sdqe.cli import main

    _setup(app_python)
    assert main(["--projeto", str(app_python), "mutar-spec", "--sem-ia"]) == 0
    out = capsys.readouterr().out
    assert "Mutação da spec (experimental): score 50.0%" in out
    assert "SM-CA-002-0a3e7deb [inversao_booleana] Killed" in out
    assert main(["--projeto", str(app_python), "aprovar-suite", "--por", "Pessoa Fixture"]) == 0
    assert main(["--projeto", str(app_python), "mutar-spec", "--sem-ia"]) == 0
    assert "Mutação da spec (oficial)" in capsys.readouterr().out


def test_rastreabilidade_liga_testes_sem_id_no_nome_e_avisa_quando_inferida(
    app_python: Path,
) -> None:
    _setup(app_python)
    (app_python / "tests/sdqe/test_projeto.py").write_text(
        "from app.estoque import reservar\n\n\ndef test_reserva_do_estoque_inteiro():\n"
        "    assert reservar(5, 5) is True\n",
        encoding="utf-8",
    )
    _write(
        app_python,
        ".sdqe/rastreabilidade.json",
        {
            "links": [
                {
                    "test": "test_reserva_do_estoque_inteiro",
                    "criteria": ["CA-002"],
                    "origin": "inferida",
                    "author": "fixture",
                }
            ]
        },
    )
    project = Project.load(app_python)
    report = run_spec_mutations(project, _adapter(app_python), SpecMutationConfig(), None)
    killed = _by_id(report.mutants)["SM-CA-002-0a3e7deb"]
    assert any("test_reserva_do_estoque_inteiro" in t for t in killed.killing_tests)
    assert "sem aprovação humana" in report.traceability_note


def test_cli_limita_a_mutacao_aos_criterios_pedidos(app_python: Path, capsys) -> None:
    from sdqe.cli import main

    _setup(app_python)
    args = ["--projeto", str(app_python), "mutar-spec", "--sem-ia", "--criterios", "CA-002"]
    assert main(args) == 0
    out = capsys.readouterr().out
    assert "SM-CA-002-0a3e7deb" in out
    assert "SM-CA-001" not in out
    assert "SM-CA-004" not in out


def test_sobrevivente_recebe_teste_experimental_conferido_e_nao_promovido(
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    good = "from app.estoque import frete_gratis\n\n\ndef test_ca_004_cadastrado_150():\n    assert frete_gratis(150, True) is True\n"
    llm = fake_llm(
        {
            "mutante_spec:propor": {"mutants": []},
            "mutante_spec:implementar": {"edits": []},
            "mutante_spec:revisar": {"represents": True, "reason": "fixture"},
            "mutante_spec:investigar": {
                "code": good,
                "explanation": "RF-002: cadastrado >= 100 é grátis",
            },
        }
    )
    project = Project.load(app_python)
    tests_before = tree_hash(app_python, ["tests"])
    report = run_spec_mutations(project, _adapter(app_python), SpecMutationConfig(), llm)
    [prop] = report.survivor_proposals
    assert prop.mutant_id == "SM-CA-004-24da4f49"
    assert prop.status == "teste_valido"
    assert prop.file is not None
    assert prop.file.startswith(".sdqe/propostas-testes/")
    assert not prop.promoted
    assert tree_hash(app_python, ["tests"]) == tests_before  # nada entrou na suíte


def test_sobrevivente_sem_resposta_na_spec_vira_lacuna_e_teste_ruim_e_rejeitado(
    app_python: Path, fake_llm
) -> None:
    _setup(app_python)
    bad = "from app.estoque import frete_gratis\n\n\ndef test_ca_004_x():\n    assert frete_gratis(150, False) is False\n"
    answers = iter(
        [{"code": "", "spec_gap": "a spec não diz o frete de cadastrado com 150"}, {"code": bad}]
    )
    llm = fake_llm(
        {
            "mutante_spec:propor": {"mutants": []},
            "mutante_spec:implementar": {"edits": []},
            "mutante_spec:investigar": lambda p: next(answers),
        }
    )
    project = Project.load(app_python)
    first = run_spec_mutations(project, _adapter(app_python), SpecMutationConfig(), llm)
    assert first.survivor_proposals[0].status == "lacuna_na_spec"
    second = run_spec_mutations(project, _adapter(app_python), SpecMutationConfig(), llm)
    assert second.survivor_proposals[0].status == "teste_rejeitado"
