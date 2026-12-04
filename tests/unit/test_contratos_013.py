"""Contratos da 0.1.3 (M1): N-02, N-03, N-07, N-09 e compatibilidade (CA-083, CA-084)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from sdqe.cli import main
from sdqe.contracts import InputVersions, MutationReport, RunManifest, RunStatus
from sdqe.project import Project, ProjectConfig, input_versions

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "tests" / "fixtures" / "schemas-0.1.2"

HASHES = [
    "config_sha256",
    "approvals_sha256",
    "test_approvals_sha256",
    "suite_approval_sha256",
    "manual_results_sha256",
    "failure_reviews_sha256",
    "equivalences_sha256",
    "spec_equivalences_sha256",
    "traceability_sha256",
    "spec_mutants_sha256",
    "prd_decisions_sha256",
]


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_n02_inputs_tem_os_hashes_dos_registros(app_python: Path) -> None:
    inputs = input_versions(Project.load(app_python), "x")
    data = inputs.model_dump()
    for name in HASHES:
        assert name in data
    assert inputs.config_sha256 == _sha(app_python / "sdqe.json")
    assert inputs.failure_reviews_sha256 is None
    assert inputs.equivalences_sha256 is None


def test_n02_hash_muda_quando_o_registro_muda(app_python: Path) -> None:
    project = Project.load(app_python)
    state = app_python / ".sdqe"
    state.mkdir(exist_ok=True)
    (state / "revisoes-falhas.json").write_text('{"schema_version": "1.0", "reviews": []}')
    (state / "rastreabilidade.json").write_text('{"schema_version": "1.0", "links": []}')
    (state / "equivalencias.json").write_text("{}")
    first = input_versions(project, "x")
    assert first.failure_reviews_sha256 == _sha(state / "revisoes-falhas.json")
    assert first.traceability_sha256 == _sha(state / "rastreabilidade.json")
    assert first.equivalences_sha256 == _sha(state / "equivalencias.json")
    (state / "equivalencias.json").write_text('{"m1": "x"}')
    assert input_versions(project, "x").equivalences_sha256 != first.equivalences_sha256
    manual = app_python / "testes-manuais"
    manual.mkdir()
    before = input_versions(project, "x").manual_results_sha256
    (manual / "CA-005.md").write_text("roteiro")
    assert input_versions(project, "x").manual_results_sha256 != before


def test_ca_051_data_origin_padrao_nao_declarada(app_python: Path) -> None:
    project = Project.load(app_python)
    assert project.config.data_origin is None
    m = RunManifest(
        run_id="r",
        sdqe_version="0.1.3",
        command="ciclo",
        status=RunStatus.COMPLETE,
        inputs=InputVersions(spec_path="s", spec_sha256="x"),
        steps={},
        artifacts={},
    )
    assert m.data_origin == "nao_declarada"


def test_n03_data_origin_declarada_vai_para_o_manifest(app_python: Path) -> None:
    cfg = json.loads((app_python / "sdqe.json").read_text())
    cfg["data_origin"] = "simulado"
    (app_python / "sdqe.json").write_text(json.dumps(cfg))
    main(["--projeto", str(app_python), "ciclo", "--sem-ia"])
    run = json.loads((app_python / ".sdqe" / "ultima-execucao.json").read_text())
    manifest = json.loads((app_python / run["dir"] / "manifest.json").read_text())
    assert manifest["data_origin"] == "simulado"
    assert manifest["quality_gate"]["profile"] == "padrao"
    with pytest.raises(ValidationError):
        ProjectConfig.model_validate({**cfg, "data_origin": "inventado"})


def test_n03_iniciar_nao_declara_origem_real(tmp_path: Path) -> None:
    main(["--projeto", str(tmp_path), "iniciar", "--integracao", "python-pytest"])
    cfg = json.loads((tmp_path / "sdqe.json").read_text())
    assert cfg.get("data_origin") != "real"


def test_n09_envelope_aceita_1_0_e_1_1() -> None:
    base = {
        "run_id": "r",
        "sdqe_version": "0.1.2",
        "command": "ciclo",
        "status": "completa",
        "inputs": {"spec_path": "s", "spec_sha256": "x"},
        "steps": {},
        "artifacts": {},
    }
    assert RunManifest.model_validate({**base, "schema_version": "1.0"}).schema_version == "1.0"
    assert RunManifest.model_validate({**base, "schema_version": "1.1"}).schema_version == "1.1"
    with pytest.raises(ValidationError):
        RunManifest.model_validate({**base, "schema_version": "1.2"})
    assert RunManifest.model_validate(base).schema_version == "1.1"


def _mutation_report() -> MutationReport:
    return MutationReport(
        reference_passed=True,
        mutants=[],
        killed=0,
        survived=0,
        invalid=0,
        equivalent=0,
        unclassified=0,
        score=None,
        score_display="N/A",
        originals_intact=True,
    )


def test_n07_mutation_tem_suite_e_hashes() -> None:
    rep = _mutation_report()
    assert rep.schema_version == "1.1"
    data = rep.model_dump()
    for field in ("suite", "tests_sha256", "source_sha256"):
        assert field in data


def test_n07_mutar_grava_suite_e_hashes(app_python: Path) -> None:
    main(["--projeto", str(app_python), "mutar"])
    run = json.loads((app_python / ".sdqe" / "ultima-execucao.json").read_text())
    rep = json.loads((app_python / run["dir"] / "mutation.json").read_text())
    manifest = json.loads((app_python / run["dir"] / "manifest.json").read_text())
    assert rep["suite"] == "experimental"
    assert rep["tests_sha256"] == manifest["inputs"]["tests_sha256"]
    assert rep["source_sha256"] == manifest["inputs"]["app_sha256"]


def test_ca_083_le_manifest_da_0_1_2() -> None:
    old = {
        "schema_version": "1.0",
        "kind": "run",
        "generated_at": "2026-12-03T10:00:00Z",
        "run_id": "20261203T100000Z-abcdef",
        "sdqe_version": "0.1.2",
        "command": "ciclo",
        "status": "completa",
        "inputs": {"spec_path": "s", "spec_sha256": "x", "app_sha256": "a", "tests_sha256": "t"},
        "steps": {"analysis": "ok"},
        "artifacts": {},
    }
    m = RunManifest.model_validate(old)
    assert m.quality_gate is None
    assert m.data_origin == "nao_declarada"


def test_ca_084_leitor_0_1_2_rejeita_manifest_1_1() -> None:
    schema = json.loads((OLD / "run.v1.schema.json").read_text())
    new = RunManifest(
        run_id="r",
        sdqe_version="0.1.3",
        command="ciclo",
        status=RunStatus.COMPLETE,
        inputs=InputVersions(spec_path="s", spec_sha256="x"),
        steps={},
        artifacts={},
    ).model_dump(mode="json")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(new, schema)
    old_reader = json.loads((OLD / "mutation.v1.schema.json").read_text())
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(_mutation_report().model_dump(mode="json"), old_reader)
    doc = (ROOT / "docs" / "compatibilidade.md").read_text(encoding="utf-8")
    assert "## Leitores 1.0" in doc
    assert "O SDQE 0.1.2 rejeita artefatos 1.1" in doc
    assert "retrocompatível" not in doc
    assert "retrocompatíveis" not in doc
