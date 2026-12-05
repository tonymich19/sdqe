"""P2 — reclassificação humana de severidade (docs/p2/requisitos.md, RF-P2-01).

IA SIMULADA (FakeLLM) e terminal simulado (monkeypatch): os testes provam o comportamento do
SDQE, não que uma pessoa agiu. Pessoas e textos são fictícios.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import test_human_override as ho
from test_human_override import Terminal, _analyze, _ob

from sdqe.calibracao import reclassificacao as rc
from sdqe.contracts import AnalysisReport


@pytest.fixture
def proj(app_python: Path) -> Path:
    (app_python / "spec" / "requisitos.md").write_text(ho.SPEC, "utf-8")
    return app_python


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> Terminal:
    return ho.run.__wrapped__(monkeypatch)  # type: ignore[attr-defined]


def _log(root: Path) -> Path:
    return root / ".sdqe" / rc.LOG_NAME


def _lines(root: Path) -> list[dict[str, object]]:
    p = _log(root)
    return [json.loads(x) for x in p.read_text("utf-8").splitlines()] if p.is_file() else []


def _reclass(root: Path, target: str, run: Terminal, *extra: str, **kw: object) -> int:
    return run(root, "reclassificar", target, *extra, **kw)  # type: ignore[arg-type]


J = ("--por", "Pessoa Fictícia", "--justificativa", "Termo combinado com o produto")


def _obl(a: AnalysisReport, ob: str):  # type: ignore[no-untyped-def]
    return next(o for o in a.obligations if o.id == ob)


def test_ca_p2_001_registro_em_terminal(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _obl(a, ob).severity == "Critical"
    assert _reclass(proj, ob, run, "--para", "Warning", *J, tty=True, typed=ob) == 0
    (line,) = _lines(proj)
    assert line["id"].startswith("RS-")
    assert (line["target_id"], line["original"], line["to"]) == (ob, "Critical", "Warning")
    assert (line["origin"], line["status"]) == ("terminal_interativo", "confirmada")
    assert line["justification"] == "Termo combinado com o produto"
    assert line["by"] == "Pessoa Fictícia"
    assert line["criterion_id"] == "CA-001"
    assert "criterion_sha256" in line["key"]


def test_ca_p2_002_justificativa_obrigatoria(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _reclass(proj, ob, run, "--para", "Warning", "--por", "P", tty=True, typed=ob) == 2
    assert "--justificativa" in capsys.readouterr().err
    args = ("--para", "Warning", "--por", "P", "--justificativa", "  ")
    assert _reclass(proj, ob, run, *args, tty=True, typed=ob) == 2
    assert _lines(proj) == []


def test_ca_p2_003_fora_de_terminal_e_confirmacao(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _reclass(proj, ob, run, "--para", "Warning", *J, tty=False) == 0
    assert "não confirmada" in capsys.readouterr().out
    rid = _lines(proj)[0]["id"]
    b, _ = _analyze(proj, fake_llm)
    assert _obl(b, ob).severity_reclassification is None
    assert b.unconfirmed_reclassifications == [rid]
    # --confirmar fora de terminal não grava nada
    assert run(proj, "reclassificar", "--confirmar", rid, tty=False) == 2
    assert len(_lines(proj)) == 1
    # digitar outro ID não confirma
    assert run(proj, "reclassificar", "--confirmar", rid, tty=True, typed="errado") == 2
    assert run(proj, "reclassificar", "--confirmar", rid, tty=True, typed=ob) == 0
    c, _ = _analyze(proj, fake_llm)
    r = _obl(c, ob).severity_reclassification
    assert r is not None
    assert r.decision_id == rid
    assert r.confirmed_by is not None
    assert c.unconfirmed_reclassifications == []


def test_ca_p2_004_nao_muda_bloqueio_nem_gate(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    before_gate = _gate(proj)
    assert _reclass(proj, ob, run, "--para", "Info", *J, tty=True, typed=ob) == 0
    b, _ = _analyze(proj, fake_llm)
    o = _obl(b, ob)
    assert o.severity == "Critical"
    assert o.decision == _obl(a, ob).decision == "bloqueado"
    assert o.severity_reclassification is not None
    assert (o.severity_reclassification.original, o.severity_reclassification.to) == (
        "Critical",
        "Info",
    )
    assert b.blocked_criteria == a.blocked_criteria
    assert [c.model_dump() for c in b.criterion_decisions] == [
        c.model_dump() for c in a.criterion_decisions
    ]
    assert _gate(proj) == before_gate


def _gate(root: Path) -> dict[str, object]:
    run_dir = sorted((root / ".sdqe" / "runs").iterdir())[-1]
    return json.loads((run_dir / "manifest.json").read_text("utf-8"))["quality_gate"]


def test_ca_p2_004_alerta_tambem(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    al = next(x for x in a.alerts if x.severity == "Critical" and x.location.criterion_id)
    assert _reclass(proj, al.id, run, "--para", "Warning", *J, tty=True, typed=al.id) == 0
    b, _ = _analyze(proj, fake_llm)
    got = next(x for x in b.alerts if x.id == al.id)
    assert got.severity == "Critical"
    assert got.severity_reclassification is not None
    assert got.severity_reclassification.to == "Warning"


def test_ca_p2_005_expira_quando_o_criterio_muda(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _reclass(proj, ob, run, "--para", "Warning", *J, tty=True, typed=ob) == 0
    rid = _lines(proj)[0]["id"]
    spec = proj / "spec" / "requisitos.md"
    spec.write_text(
        spec.read_text("utf-8").replace("a reserva deve ser recusada", "a reserva é recusada"),
        "utf-8",
    )
    b, _ = _analyze(proj, fake_llm)
    assert all(o.severity_reclassification is None for o in b.obligations)
    assert b.expired_reclassifications == [rid]


def test_ca_p2_006_revogar_volta_ao_original(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _reclass(proj, ob, run, "--para", "Warning", *J, tty=True, typed=ob) == 0
    _analyze(proj, fake_llm)
    before = _log(proj).read_bytes()
    assert _reclass(proj, ob, run, "--para", "Critical", *J, tty=True, typed=ob) == 0
    assert _log(proj).read_bytes().startswith(before)
    assert len(_lines(proj)) == 2
    c, _ = _analyze(proj, fake_llm)
    assert _obl(c, ob).severity_reclassification is None


def test_ca_p2_007_recusas(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    sem_sev = next(o.id for o in a.obligations if o.severity is None)
    assert _reclass(proj, "OB-inexistente", run, "--para", "Info", *J, tty=True, typed="x") == 2
    assert _reclass(proj, sem_sev, run, "--para", "Info", *J, tty=True, typed=sem_sev) == 2
    assert _reclass(proj, ob, run, "--para", "Critical", *J, tty=True, typed=ob) == 2
    assert _lines(proj) == []


def test_ca_p2_008_resumo(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _reclass(proj, ob, run, "--para", "Warning", *J, tty=True, typed=ob) == 0
    _, resumo = _analyze(proj, fake_llm)
    assert "Critical → Warning" in resumo
    assert "Pessoa Fictícia" in resumo
    assert "Termo combinado com o produto" in resumo
    assert "não libera" in resumo
    assert "não autentica" in resumo
