"""REQ-02 / AC-001, AC-003, AC-004, AC-191: verificador da matriz de rastreabilidade da 0.2.0."""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "verificar_rastreabilidade.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("verificar_rastreabilidade", SCRIPT)
    assert spec
    assert spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["verificar_rastreabilidade"] = mod
    spec.loader.exec_module(mod)
    return mod


vr = _load()

SPEC = "# Spec\n\n## REQ-01 — Um\n\n## REQ-02 — Dois\n"
AC = (
    "| AC | REQ | Critério | Tipo | Teste |\n| --- | --- | --- | --- | --- |\n"
    "| AC-001 | REQ-01 | um | U | tests/test_x.py::test_existe |\n"
    "| AC-002 | REQ-02 | dois | U | planejado:tests/test_x.py::test_futuro |\n"
)
DECISIONS = (
    "# Decisões\n\n### HUM-001 — Algo\nRegistro: mensagem do Tony em 04/12/2026.\n\n"
    "### HUM-002 — Sem registro\nTexto sem a linha.\n\n### HD-01 — Pendente\nProposta.\n"
)
GATE = "# Gate\n\n| Achado |\n| --- |\n| F-002 |\n"


def _row(**kw: str) -> dict[str, str]:
    row = dict.fromkeys(vr.COLUMNS, "")
    row.update(
        finding_id="F-001",
        disposition="preservar_regressao",
        requirement_id="REQ-01",
        acceptance_criterion_id="AC-001",
        regression_test_id="tests/test_x.py::test_existe",
        verification_evidence="evid/ok.txt",
        verification_status="verified",
        human_review_status="not_required",
        priority="P0",
    )
    row.update(kw)
    return row


def _project(
    tmp_path: Path,
    rows: list[dict[str, str]],
    spec: str = SPEC,
    ac: str = AC,
    decisions: str = DECISIONS,
    gate: str = GATE,
) -> tuple[Path, Path]:
    base = tmp_path / "docs" / "releases" / "0.2.0"
    base.mkdir(parents=True)
    (base / "SPECIFICATION.md").write_text(spec, "utf-8")
    (base / "ACCEPTANCE_CRITERIA.md").write_text(ac, "utf-8")
    (base / "DECISIONS.md").write_text(decisions, "utf-8")
    (base / "RELEASE_GATE.md").write_text(gate, "utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_existe():\n    pass\n", "utf-8")
    (tmp_path / "evid").mkdir()
    (tmp_path / "evid" / "ok.txt").write_text("ok", "utf-8")
    with (base / "TRACEABILITY.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=vr.COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return base, tmp_path


def _codes(base: Path, root: Path, strict: bool = False) -> list[tuple[str, str]]:
    return [(p.code, p.where) for p in vr.verify(base, root, strict=strict).problems]


def test_matriz_valida_nao_tem_problemas(tmp_path: Path) -> None:
    base, root = _project(tmp_path, [_row()])
    assert _codes(base, root) == []


def test_detecta_ids_duplicados(tmp_path: Path) -> None:
    base, root = _project(tmp_path, [_row(), _row()])
    assert ("id_duplicado", "F-001") in _codes(base, root)


def test_detecta_achado_sem_disposicao(tmp_path: Path) -> None:
    base, root = _project(tmp_path, [_row(disposition="")])
    assert ("sem_disposicao", "F-001") in _codes(base, root)


def test_detecta_estado_invalido(tmp_path: Path) -> None:
    base, root = _project(tmp_path, [_row(verification_status="done")])
    assert ("estado_invalido", "F-001") in _codes(base, root)


def test_detecta_requisito_sem_criterio(tmp_path: Path) -> None:
    spec = SPEC + "\n## REQ-03 — Sem critério\n"
    base, root = _project(tmp_path, [_row()], spec=spec)
    assert ("requisito_sem_criterio", "REQ-03") in _codes(base, root)


def test_detecta_criterio_sem_teste(tmp_path: Path) -> None:
    ac = AC + "| AC-003 | REQ-01 | três | U |  |\n"
    base, root = _project(tmp_path, [_row()], ac=ac)
    assert ("criterio_sem_teste", "AC-003") in _codes(base, root)


def test_detecta_verificado_sem_evidencia(tmp_path: Path) -> None:
    base, root = _project(tmp_path, [_row(verification_evidence="")])
    assert ("verificado_sem_evidencia", "F-001") in _codes(base, root)


@pytest.mark.parametrize(
    ("field", "value", "fragment"),
    [
        ("requirement_id", "REQ-99", "REQ-99"),
        ("acceptance_criterion_id", "AC-999", "AC-999"),
        ("regression_test_id", "tests/test_x.py::test_que_nao_existe", "test_que_nao_existe"),
        ("regression_test_id", "tests/nao_existe.py::test_existe", "nao_existe.py"),
        ("verification_evidence", "evid/sumiu.txt", "evid/sumiu.txt"),
        ("historical_reference", "relacionado:F-404", "F-404"),
        ("human_review_status", "pending:HD-99", "HD-99"),
    ],
)
def test_detecta_referencias_inexistentes(
    tmp_path: Path, field: str, value: str, fragment: str
) -> None:
    base, root = _project(tmp_path, [_row(**{field: value})])
    problems = vr.verify(base, root).problems
    assert any(p.code == "referencia_inexistente" and fragment in p.message for p in problems)


def test_teste_de_criterio_inexistente_e_referencia_inexistente(tmp_path: Path) -> None:
    ac = AC.replace("tests/test_x.py::test_existe", "tests/test_x.py::test_sumiu")
    base, root = _project(tmp_path, [_row(regression_test_id="")], ac=ac)
    assert ("referencia_inexistente", "AC-001") in _codes(base, root)


def test_detecta_pendencia_impeditiva_omitida(tmp_path: Path) -> None:
    rows = [
        _row(finding_id="F-002", verification_status="specified", verification_evidence=""),
        _row(finding_id="F-003", verification_status="specified", verification_evidence=""),
        _row(finding_id="F-004", verification_status="specified", priority="P1"),
    ]
    base, root = _project(tmp_path, rows)
    codes = _codes(base, root)
    assert ("pendencia_impeditiva_omitida", "F-003") in codes  # P0 aberto fora do gate
    assert ("pendencia_impeditiva_omitida", "F-002") not in codes  # listado no gate
    assert ("pendencia_impeditiva_omitida", "F-004") not in codes  # não é impeditivo


def test_p0_que_so_aparece_como_prefixo_no_gate_conta_como_omitido(tmp_path: Path) -> None:
    rows = [_row(finding_id="F-00", verification_status="specified")]
    base, root = _project(tmp_path, rows, gate="| F-002 |\n")
    assert ("pendencia_impeditiva_omitida", "F-00") in _codes(base, root)


def test_detecta_aprovacao_sem_registro(tmp_path: Path) -> None:
    rows = [
        _row(finding_id="F-010", human_review_status="approved:HUM-001"),
        _row(finding_id="F-011", human_review_status="approved:HUM-002"),
        _row(finding_id="F-012", human_review_status="approved:HUM-777"),
        _row(
            finding_id="F-013",
            verification_status="accepted_limitation",
            human_review_status="not_required",
            remaining_risk="algo",
        ),
        _row(finding_id="F-014", human_review_status="aprovado pelo time"),
    ]
    base, root = _project(tmp_path, rows)
    codes = _codes(base, root)
    assert ("aprovacao_sem_registro", "F-010") not in codes
    assert ("aprovacao_sem_registro", "F-011") in codes
    assert ("aprovacao_sem_registro", "F-012") in codes
    assert ("aprovacao_sem_registro", "F-013") in codes
    assert ("estado_invalido", "F-014") in codes


def test_limitacao_aceita_exige_risco_e_problema_externo_exige_encaminhamento(
    tmp_path: Path,
) -> None:
    rows = [
        _row(
            finding_id="F-020",
            verification_status="accepted_limitation",
            human_review_status="approved:HUM-001",
        ),
        _row(finding_id="F-021", verification_status="external_issue", disposition="aguardar"),
        _row(
            finding_id="F-022",
            verification_status="external_issue",
            disposition="encaminhado:roteiro",
        ),
    ]
    base, root = _project(tmp_path, rows)
    codes = _codes(base, root)
    assert ("sem_disposicao", "F-020") in codes
    assert ("sem_disposicao", "F-021") in codes
    assert ("sem_disposicao", "F-022") not in codes


def test_modo_estrito_reprova_planejados(tmp_path: Path) -> None:
    rows = [
        _row(),
        _row(
            finding_id="F-002",
            verification_status="specified",
            regression_test_id="planejado:tests/test_x.py::test_futuro",
            human_review_status="pending:HD-01",
        ),
    ]
    base, root = _project(tmp_path, rows)
    assert _codes(base, root) == []  # modo padrão aceita planejado e pendência listada
    strict = vr.verify(base, root, strict=True)
    msgs = [str(p) for p in strict.problems]
    assert any("AC-002" in m and "planejado" in m for m in msgs)
    assert any("F-002" in m and "planejado" in m for m in msgs)
    assert any("F-002" in m and "HD-01" in m for m in msgs)
    assert any("F-002" in m and "não final" in m for m in msgs)


def test_colunas_obrigatorias(tmp_path: Path) -> None:
    base, root = _project(tmp_path, [_row()])
    (base / "TRACEABILITY.csv").write_text("finding_id,disposition\nF-1,x\n", "utf-8")
    assert _codes(base, root)[0][0] == "referencia_inexistente"


def test_arquivo_obrigatorio_ausente(tmp_path: Path) -> None:
    base, root = _project(tmp_path, [_row()])
    (base / "RELEASE_GATE.md").unlink()
    assert _codes(base, root) == [("referencia_inexistente", "RELEASE_GATE.md")]


def test_main_codigos_de_saida(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    base, root = _project(tmp_path, [_row()])
    rel = str(base.relative_to(root))
    assert vr.main(["--raiz", str(root), "--base", rel]) == 0
    assert vr.main(["--raiz", str(root), "--base", rel, "--estrito"]) == 1
    assert vr.main(["--raiz", str(root), "--base", "nao/existe"]) == 2
    assert "Rastreabilidade" in capsys.readouterr().out


def test_matriz_atual_e_integra() -> None:
    """A matriz real da 0.2.0 passa no modo padrão (AC-001: testes citados existem)."""
    res = vr.verify(ROOT / "docs" / "releases" / "0.2.0", ROOT)
    assert [str(p) for p in res.problems] == []


def test_matriz_atual_tem_todo_o_inventario_historico() -> None:
    with (ROOT / "docs" / "releases" / "0.2.0" / "TRACEABILITY.csv").open(encoding="utf-8") as fh:
        ids = {r["finding_id"] for r in csv.DictReader(fh)}
    esperado = (
        {f"HIST-{i:03d}" for i in range(1, 31)}
        | {f"D-{i:02d}" for i in range(1, 23)}
        | {f"SEM-{i:03d}" for i in range(1, 19)}
    )
    assert esperado <= ids


def test_verificar_sh_roda_o_verificador() -> None:
    script = (ROOT / "scripts" / "verificar.sh").read_text("utf-8")
    assert "verificar_rastreabilidade.py" in script
