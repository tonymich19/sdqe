"""P-07: os testes distribuídos nas demos têm de estar no formato atual do gerador.

Falha se a spec da demo mudou sem regerar os testes (fingerprint), ou se o cabeçalho
SDQE-GERADO está num formato antigo (sem motivo ou dependências por critério).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from sdqe.agents.test_generator import fingerprint, read_header
from sdqe.contracts import CriterionPlan
from sdqe.project import Project
from sdqe.spec.parser import parse_file

ROOT = Path(__file__).resolve().parents[2] / "exemplos"
DEMOS = sorted(p.parent for p in ROOT.glob("*/sdqe.json"))


@pytest.mark.parametrize("demo", DEMOS, ids=lambda p: p.name)
def test_cabecalhos_das_demos_atualizados(demo: Path) -> None:
    project = Project.load(demo)
    doc = parse_file(project.spec_path).document
    gen_dir = project.inside(project.config.generated_tests_dir)
    files = sorted(f for f in gen_dir.iterdir() if f.is_file())
    assert files, "a demo deve trazer testes gerados para o Quickstart sem IA"
    seen: set[str] = set()
    for f in files:
        header = read_header(f)
        assert header is not None, f"{f.name}: sem cabeçalho SDQE-GERADO"
        req = doc.requirement(str(header["requirement"]))
        assert req is not None
        assert header["fingerprint"] == fingerprint(req), (
            f"{f.name}: spec mudou; regere com `rm -rf {gen_dir.name}` e `sdqe ciclo`"
        )
        plans = header["plan"]
        assert isinstance(plans, list)
        for raw in plans:
            plan = CriterionPlan.model_validate(raw)
            assert plan.reason, f"{f.name}/{plan.criterion_id}: cabeçalho sem motivo"
            assert plan.dependencies, f"{f.name}/{plan.criterion_id}: sem dependências"
            assert set(raw) == set(CriterionPlan.model_fields), "formato antigo do cabeçalho"
            seen.add(plan.criterion_id)
    assert seen == {"CA-001", "CA-002", "CA-003", "CA-004", "CA-006"}
