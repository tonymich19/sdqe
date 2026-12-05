"""P2 — `sdqe calibrar` (docs/p2/requisitos.md, RF-P2-02).

IA SIMULADA (FakeLLM) e terminal simulado; pessoas e textos fictícios.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
import test_human_override as ho
from test_human_override import Terminal, _analyze, _ob


@pytest.fixture
def proj(app_python: Path) -> Path:
    (app_python / "spec" / "requisitos.md").write_text(ho.SPEC, "utf-8")
    return app_python


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> Terminal:
    return ho.run.__wrapped__(monkeypatch)  # type: ignore[attr-defined]


REPO = Path(__file__).resolve().parents[2]
GOLDEN = REPO / "golden" / "semantica-v2.json"


def _report(root: Path) -> dict[str, object]:
    files = sorted(
        (root / ".sdqe" / "calibracao").glob("calibration-*.json"),
        key=lambda p: p.stat().st_mtime_ns,
    )
    assert files
    return json.loads(files[-1].read_text("utf-8"))


def _snapshot(root: Path) -> dict[str, str]:
    out = {}
    for p in sorted((root / ".sdqe").rglob("*")):
        if p.is_file() and "calibracao" not in p.parts:
            out[p.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def test_ca_p2_010_015_so_leitura_sem_metas(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    _analyze(proj, fake_llm)
    before = _snapshot(proj)
    golden_before = hashlib.sha256(GOLDEN.read_bytes()).hexdigest()
    assert run(proj, "calibrar", "--golden", str(GOLDEN)) == 0
    out = capsys.readouterr().out
    assert _snapshot(proj) == before
    assert hashlib.sha256(GOLDEN.read_bytes()).hexdigest() == golden_before
    rep = _report(proj)
    assert rep["kind"] == "calibration"
    text = json.dumps(rep, ensure_ascii=False) + out
    for word in ("meta", "threshold", "limite mínimo"):
        assert word not in text.lower()


def test_ca_p2_010_sem_analise(app_python: Path, run, capsys) -> None:  # type: ignore[no-untyped-def]
    assert run(app_python, "calibrar") == 2


def test_ca_p2_011_dimensoes(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    assert run(proj, "calibrar") == 0
    dims = _report(proj)["dimensions"]
    assert isinstance(dims, dict)
    total = sum(r["count"] for r in dims["rows"])
    assert total == len(a.obligations)
    exp_crit_free = sorted(
        o.id for o in a.obligations if o.severity == "Critical" and o.decision != "bloqueado"
    )
    exp_block_no_crit = sorted(
        o.id for o in a.obligations if o.decision == "bloqueado" and o.severity != "Critical"
    )
    assert dims["critical_sem_bloqueio"] == exp_crit_free
    assert dims["bloqueio_sem_critical"] == exp_block_no_crit
    row = dims["rows"][0]
    assert set(row) == {"severity", "testability", "decision", "count"}


def test_ca_p2_012_consistencia(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    _analyze(proj, fake_llm)
    assert run(proj, "calibrar") == 0
    cons = _report(proj)["consistency"]
    assert isinstance(cons, dict)
    (g,) = cons["groups"]
    assert g["runs"] == 2
    assert g["criteria_compared"] == len(a.criterion_decisions)
    assert g["agreed"] == g["criteria_compared"]
    assert g["divergent"] == []


def test_ca_p2_012_divergencia_listada(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _analyze(proj, fake_llm)
    from test_human_override import _review

    def other(prompt: str) -> dict[str, object]:
        out = _review(prompt)
        for c in out["criteria"]:  # type: ignore[union-attr]
            if c["criterion_id"] == "CA-003":
                c["undefined_terms"] = []
                c.pop("obligations", None)
                c["result_excerpt"] = "a mensagem deve ser amigável e o selo deve ser bonito"
        return out

    _analyze(proj, fake_llm, review=other)
    assert run(proj, "calibrar") == 0
    (g,) = _report(proj)["consistency"]["groups"]  # type: ignore[index]
    assert "CA-003" in g["divergent"]


def test_ca_p2_013_falsos_positivos_so_por_pessoa(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    assert run(proj, "calibrar") == 0
    out = capsys.readouterr().out
    fp = _report(proj)["human_confirmed"]
    assert isinstance(fp, dict)
    assert fp["critical_total"] == sum(o.severity == "Critical" for o in a.obligations)
    assert fp["critical_rebaixado"] == []
    assert fp["critical_liberado_por_excecao"] == []
    assert "nenhum confirmado por pessoa" in out
    assert "nenhum falso positivo" not in out
    ob = _ob(a, "aviso")
    j = ("--por", "P", "--justificativa", "j")
    assert run(proj, "reclassificar", ob, "--para", "Warning", *j, tty=True, typed=ob) == 0
    _analyze(proj, fake_llm)
    assert run(proj, "calibrar") == 0
    assert _report(proj)["human_confirmed"]["critical_rebaixado"] == [ob]  # type: ignore[index]


def test_ca_p2_014_golden(proj: Path, fake_llm, run, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    _analyze(proj, fake_llm)
    assert run(proj, "calibrar") == 0
    assert _report(proj)["golden"] == {"informado": False}
    assert "não informado" in capsys.readouterr().out
    data = json.loads(GOLDEN.read_text("utf-8"))
    rel = tmp_path / "golden-rel.json"
    rel.write_text(
        json.dumps({"kind": "golden_v2", "scored_passed": 6, "scored_total": 13}), "utf-8"
    )
    assert run(proj, "calibrar", "--golden", str(GOLDEN), "--golden-relatorio", str(rel)) == 0
    g = _report(proj)["golden"]
    assert isinstance(g, dict)
    assert g["informado"] is True
    assert g["casos"] == len(data["cases"])
    assert g["aprovados_por_pessoa"] + g["pendentes_revisao_humana"] == len(data["cases"])
    assert set(g["por_divisao"]) == {c["split"] for c in data["cases"]}
    assert g["placar_oficial"] == "6/13"
