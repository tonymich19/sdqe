"""Qualificação dos testes na aplicação Python de exemplo (cenários escritos para o teste)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from sdqe.agents.test_quality import qualify
from sdqe.cli import main
from sdqe.contracts.spec_mutation import SpecMutationConfig
from sdqe.mutation.spec_engine import run_spec_mutations
from sdqe.pipeline import build_context
from sdqe.project import Project
from sdqe.spec.parser import parse_file


def _flaky(root: Path, marker: Path) -> None:
    (root / "tests/sdqe/test_sdqe_extra.py").write_text(
        "from pathlib import Path\n\n\n"
        "def test_ca_003_instavel():\n"
        f"    m = Path({str(marker)!r})\n"
        "    first = not m.exists()\n"
        "    m.write_text('x')\n"
        "    assert first\n\n\n"
        "def test_ca_004_tautologia():\n"
        "    assert True\n\n\n"
        "def test_sem_criterio():\n"
        "    assert 1 + 1 == 2\n",
        encoding="utf-8",
    )


def test_escada_de_niveis_separa_passou_de_qualificado(app_python: Path, tmp_path: Path) -> None:
    project = Project.load(app_python)
    ctx = build_context(app_python, "qualificar", use_llm=False)
    doc = parse_file(project.spec_path).document
    rf001 = app_python / "tests/sdqe/test_sdqe_rf_001.py"
    (app_python / ".sdqe").mkdir(exist_ok=True)
    (app_python / ".sdqe/testes-aprovados.json").write_text(
        json.dumps(
            {
                "approvals": [
                    {
                        "file": "tests/sdqe/test_sdqe_rf_001.py",
                        "sha256": hashlib.sha256(rf001.read_bytes()).hexdigest(),
                        "approved_by": "Pessoa Fixture",
                        "approved_at": "2026-12-04",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    impl = [
        ("SM-CA-002-0a3e7deb", "quantidade <= estoque", "quantidade < estoque"),
        (
            "SM-CA-004-24da4f49",
            "return cadastrado and valor >= 100",
            "return cadastrado and valor >= 100 and valor != 150",
        ),
    ]
    (app_python / ".sdqe/mutantes-spec.json").write_text(
        json.dumps(
            {
                "implementations": [
                    {
                        "mutant_id": m,
                        "origin": "fixture",
                        "edits": [{"file": "app/estoque.py", "old": o, "new": n}],
                    }
                    for m, o, n in impl
                ]
            }
        ),
        encoding="utf-8",
    )
    spec_report = run_spec_mutations(project, ctx.adapter, SpecMutationConfig(), None)
    _flaky(app_python, tmp_path / "marcador")
    q = qualify(
        project, ctx.adapter, doc, repetitions=2, partial={"CA-004"}, spec_report=spec_report
    )
    by = {t.test_id.split("::")[-1]: t for t in q.tests}

    assert by["test_ca_001_recusa_acima_do_estoque"].level == "aprovado_humano"
    assert by["test_ca_003_cadastrado_com_100_tem_frete_gratis"].level == "qualificado"
    assert by["test_ca_003_instavel"].level == "executavel"
    assert [d.code for d in by["test_ca_003_instavel"].defects] == ["instavel"]
    assert by["test_ca_004_tautologia"].level == "passou"
    assert by["test_sem_criterio"].level == "passou"
    assert by["test_ca_004_nao_cadastrado_paga_frete"].partial_coverage
    assert q.suite == "experimental"
    # Sem mutante válido de CA-001, "detecta violação" não foi medido (nunca "não").
    assert by["test_ca_001_recusa_acima_do_estoque"].detects_violation is None
    assert by["test_ca_002_aceita_igual_ao_estoque"].detects_violation is True
    assert by["test_ca_004_nao_cadastrado_paga_frete"].detects_violation is False
    crit = {c.criterion_id: c for c in q.criteria}
    assert crit["CA-002"].detects_violation is True
    assert crit["CA-004"].detects_violation is False
    assert crit["CA-001"].detects_violation is None
    assert crit["CA-004"].partial_coverage
    assert crit["CA-003"].qualified_tests == 1


def test_cli_qualificar(app_python: Path, capsys) -> None:
    assert main(["--projeto", str(app_python), "qualificar", "--repeticoes", "1"]) == 0
    out = capsys.readouterr().out
    assert "Qualificação dos testes (experimental, 1 repetições)" in out
    assert "detecta violação: não medido" in out
