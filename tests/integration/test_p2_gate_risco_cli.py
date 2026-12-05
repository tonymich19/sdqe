"""P2 — `sdqe ciclo --gate-risco` de ponta a ponta (RF-P2-04, CA-P2-030/031/036).

Sem IA (--sem-ia); níveis e políticas FICTÍCIOS, só para o teste.
"""

from __future__ import annotations

import json
from pathlib import Path

from sdqe.cli import main

RISK = {
    "levels": ["nivel-a"],
    "requirements": {"RF-001": "nivel-a"},
    "policy": {"nivel-a": {"testes_oficiais": True}},
}


def _set_risk(root: Path) -> None:
    cfg = json.loads((root / "sdqe.json").read_text("utf-8"))
    cfg["risk"] = RISK
    (root / "sdqe.json").write_text(json.dumps(cfg), "utf-8")


def _manifest(root: Path) -> dict[str, object]:
    run = sorted((root / ".sdqe" / "runs").iterdir())[-1]
    return json.loads((run / "manifest.json").read_text("utf-8"))


def test_ca_p2_030_sem_bloco_e_erro(app_python: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    assert main(["--projeto", str(app_python), "ciclo", "--sem-ia", "--gate-risco"]) == 2
    assert "bloco 'risk'" in capsys.readouterr().err


def test_ca_p2_031_manifest_e_motivos(app_python: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    _set_risk(app_python)
    code = main(["--projeto", str(app_python), "ciclo", "--sem-ia", "--gate-risco"])
    out = capsys.readouterr().out
    m = _manifest(app_python)
    rg = m["risk_gate"]
    assert isinstance(rg, dict)
    rows = {r["requirement_id"]: r for r in rg["requirements"]}
    assert rows["RF-001"]["missing"] == ["testes_oficiais"]  # suíte não aprovada como oficial
    assert rows["RF-002"]["level"] is None
    codes = {r["code"] for r in m["quality_gate"]["reasons"]}  # type: ignore[index]
    assert {"evidencia_risco_insuficiente", "risco_nao_classificado"} <= codes
    assert code == 1
    assert "Gate por risco" in out


def test_ca_p2_036_bloco_sem_opcao(app_python: Path) -> None:
    _set_risk(app_python)
    main(["--projeto", str(app_python), "ciclo", "--sem-ia"])
    m = _manifest(app_python)
    assert m.get("risk_gate") is None
    codes = {r["code"] for r in m["quality_gate"]["reasons"]}  # type: ignore[index]
    assert not codes & {"evidencia_risco_insuficiente", "risco_nao_classificado"}
