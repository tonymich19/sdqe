"""Human Override (docs/human-override/requisitos.md, RF-001..RF-006; D-HO-01..09, HO-001).

IA SIMULADA (FakeLLM) e terminal simulado (monkeypatch): os testes provam o comportamento do
SDQE, não que uma pessoa agiu. Pessoas e textos são fictícios.
"""

from __future__ import annotations

import builtins
import json
from collections.abc import Callable
from pathlib import Path

import pytest

from sdqe import cli
from sdqe.cli import main
from sdqe.contracts import AnalysisReport
from sdqe.pipeline import build_context, run_cycle, summarize
from sdqe.semantica import reuso

SPEC = """# Spec do Human Override (fictícia)

## RF-001 — Reserva

### Descrição
Uma reserva só pode ser feita se houver estoque suficiente.

### Critérios de aceite
- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada e o aviso deve ser adequado.
- CA-002: Ao reservar 5 unidades de um item com 5 em estoque, a reserva deve ser aceita.

## RF-002 — Frete

### Descrição
Pedidos de clientes cadastrados com valor de pelo menos 100 têm frete grátis.

### Critérios de aceite
- CA-003: Dado um cliente cadastrado, quando o pedido vale 100, então a mensagem deve ser amigável e o selo deve ser bonito.
- CA-004: Dado um cliente não cadastrado, quando o pedido vale 150, então o frete é cobrado.
"""

TERMS = {
    "CA-001": [
        ("a reserva deve ser recusada", "total", None),
        ("o aviso deve ser adequado", "indeterminada", "adequado"),
    ],
    "CA-003": [
        ("a mensagem deve ser amigável", "indeterminada", "amigável"),
        ("o selo deve ser bonito", "indeterminada", "bonito"),
    ],
}


def _review(prompt: str) -> dict[str, object]:
    spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
    out = []
    for r in spec:
        for c in r["criterios"]:
            chk: dict[str, object] = {
                "criterion_id": c["id"],
                "result_excerpt": c["texto"],
                "undefined_terms": [],
                "contradicts": [],
            }
            if c["id"] in TERMS:
                obs = TERMS[c["id"]]
                chk["result_excerpt"] = obs[0][0]
                chk["undefined_terms"] = [
                    {"term": t, "why": "não definido"} for _, _, t in obs if t
                ]
                chk["obligations"] = [{"excerpt": e, "testability": k} for e, k, _ in obs]
            out.append(chk)
    return {"criteria": out, "findings": []}


def _is_one(root: Path) -> bool:
    """Projeto com a spec original da fixture (só o CA-001 alterado, ou nenhum)."""
    return "Frete grátis" in (root / "spec" / "requisitos.md").read_text("utf-8")


def _one_review(prompt: str) -> dict[str, object]:
    from test_ciclo_obrigacoes import _review as review

    return review(prompt)


@pytest.fixture
def proj(app_python: Path) -> Path:
    (app_python / "spec" / "requisitos.md").write_text(SPEC, "utf-8")
    return app_python


def _analyze(root: Path, fake_llm, review=None) -> tuple[AnalysisReport, str]:  # type: ignore[no-untyped-def]
    review = review or (_one_review if _is_one(root) else _review)
    ctx = build_context(root, "analisar", llm=fake_llm({"analise_semantica": review}))
    manifest = run_cycle(ctx, generate=False, execute=False)
    a = ctx.reports["analysis"]
    assert isinstance(a, AnalysisReport)
    return a, summarize(ctx, manifest)


def _ob(a: AnalysisReport, text: str) -> str:
    return next(o.id for o in a.obligations if text in o.excerpt)


def _q(a: AnalysisReport, ob: str) -> tuple[str, str]:
    q = next(q for q in a.questions if ob in q.obligations)
    return q.id, q.version


Terminal = Callable[..., int]


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> Terminal:
    """Roda o CLI. ``tty=True`` simula terminal; ``typed`` é o que a pessoa digita."""

    def _run(root: Path, *args: str, tty: bool = False, typed: str | None = None) -> int:
        monkeypatch.setattr(cli, "_terminal_interativo", lambda: tty)
        if typed is not None:
            monkeypatch.setattr(builtins, "input", lambda _prompt="": typed)
        return main(["--projeto", str(root), *args])

    return _run


def _log(root: Path) -> Path:
    return root / ".sdqe" / reuso.LOG_NAME


def _lines(root: Path) -> list[str]:
    p = _log(root)
    return p.read_text("utf-8").splitlines() if p.is_file() else []


def _release(root: Path, a: AnalysisReport, ob: str, run: Terminal, **kw: object) -> int:
    qid, ver = _q(a, ob)
    extra = list(kw.pop("extra", []))  # type: ignore[arg-type]
    return run(
        root,
        "decidir",
        qid,
        "--versao",
        ver,
        "--obrigacao",
        f"{ob}=liberado",
        "--por",
        "Pessoa Fictícia",
        *extra,
        **kw,  # type: ignore[arg-type]
    )


# RF-001 ------------------------------------------------------------------------------------


def test_ca001_ca002_liberar_exige_justificativa(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert next(o for o in a.obligations if o.id == ob).severity == "Critical"
    assert _release(proj, a, ob, run, tty=True, typed=_q(a, ob)[0]) == 2
    assert "--justificativa" in capsys.readouterr().err
    assert _lines(proj) == []
    extra = ["--justificativa", "   "]
    assert _release(proj, a, ob, run, tty=True, typed=_q(a, ob)[0], extra=extra) == 2
    assert _lines(proj) == []


def test_ca003_registro_da_contestacao(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    extra = ["--justificativa", "Risco aceito pelo produto"]
    assert _release(proj, a, ob, run, tty=True, typed=_q(a, ob)[0], extra=extra) == 0
    line = json.loads(_lines(proj)[-1])
    assert line["justification"] == "Risco aceito pelo produto"
    assert line["origin"] == "terminal_interativo"
    assert line["status"] == "confirmada"
    orig = line["originals"][ob]
    assert orig["decision"] == "bloqueado"
    assert orig["severity"] == "Critical"
    assert orig["alert_ids"] == next(o for o in a.obligations if o.id == ob).alert_ids


def test_ca004_manter_bloqueado_sem_justificativa(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "amigável")
    qid, ver = _q(a, ob)
    args = ["decidir", qid, "--versao", ver, "--obrigacao", f"{ob}=bloqueado", "--por", "P"]
    assert run(proj, *args, tty=True, typed=qid) == 0
    line = json.loads(_lines(proj)[-1])
    assert line["obligations"] == {ob: "bloqueado"}
    assert (line["origin"], line["status"]) == ("terminal_interativo", "confirmada")


def test_ca005_arquivo_so_recebe_linhas_no_fim(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    for text in ("amigável", "bonito"):
        ob = _ob(a, text)
        qid, ver = _q(a, ob)
        args = ["decidir", qid, "--versao", ver, "--obrigacao", f"{ob}=bloqueado", "--por", "P"]
        assert run(proj, *args, tty=True, typed=qid) == 0
    before = _log(proj).read_bytes()
    ob = _ob(a, "aviso")
    extra = ["--justificativa", "j"]
    assert _release(proj, a, ob, run, tty=True, typed=_q(a, ob)[0], extra=extra) == 0
    after = _log(proj).read_bytes()
    assert after.startswith(before)
    assert len(after.splitlines()) == 3


def test_ca006_ca029_ca030_recusas(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    qid, _ = _q(a, ob)
    base = ["--obrigacao", f"{ob}=liberado", "--por", "P", "--justificativa", "j"]
    assert run(proj, "decidir", qid, "--versao", "v-antiga", *base) == 2
    assert run(proj, "decidir", "QS-inexistente", "--versao", "x", *base) == 2
    spec = proj / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8") + "\n", "utf-8")
    ver = _q(a, ob)[1]
    assert run(proj, "decidir", qid, "--versao", ver, *base) == 2
    assert "sdqe analisar" in capsys.readouterr().err
    assert _lines(proj) == []


def test_ca028_pendente_revisao_tambem_exige_justificativa(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    pending = a.model_copy(
        update={
            "obligations": [
                o.model_copy(update={"decision": "pendente_revisao"}) if o.id == ob else o
                for o in a.obligations
            ]
        }
    )
    run_dir = sorted((proj / ".sdqe" / "runs").iterdir())[-1]
    (run_dir / "analysis.json").write_text(pending.model_dump_json(), "utf-8")
    assert _release(proj, a, ob, run, tty=True, typed=_q(a, ob)[0]) == 2
    assert _lines(proj) == []
    extra = ["--justificativa", "Revisado com o produto"]
    assert _release(proj, a, ob, run, tty=True, typed=_q(a, ob)[0], extra=extra) == 0
    assert json.loads(_lines(proj)[-1])["originals"][ob]["decision"] == "pendente_revisao"


# RF-002 ------------------------------------------------------------------------------------


def test_ca007_ca008_fora_de_terminal_fica_nao_confirmada(
    proj: Path, fake_llm, run, capsys
) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _release(proj, a, ob, run, tty=False, extra=["--justificativa", "j"]) == 0
    assert "não confirmada" in capsys.readouterr().out
    line = json.loads(_lines(proj)[-1])
    assert (line["origin"], line["status"]) == ("nao_interativo", "nao_confirmada")
    b, resumo = _analyze(proj, fake_llm)
    assert next(o for o in b.obligations if o.id == ob).decision == "bloqueado"
    assert next(o for o in b.obligations if o.id == ob).override is None
    assert f"aguardando confirmação humana: {line['id']}" in resumo
    assert b.unconfirmed_decisions == [line["id"]]


def test_ca008_pendente_revisao_nao_confirmada_continua_pendente(proj: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    qid, ver = _q(a, ob)
    doc_a = a
    rc = doc_a.reuse_context
    assert rc is not None
    from sdqe.intake.aplicacao import read_spec
    from sdqe.project import Project

    doc = read_spec(Project.load(proj)).document
    ctx = reuso.KeyContext(rc.config_sha256, rc.prompt_version, rc.model, rc.sources_sha256)
    pending = a.model_copy(
        update={
            "obligations": [
                o.model_copy(update={"decision": "pendente_revisao"}) if o.id == ob else o
                for o in a.obligations
            ]
        }
    )
    reuso.record_answer(
        _log(proj),
        doc,
        pending,
        ctx,
        question_id=qid,
        question_version=ver,
        obligations={ob: "liberado"},
        by="P",
        on=__import__("datetime").date(2026, 12, 5),
        justification="j",
    )
    out = reuso.apply_reuse(doc, pending, reuso.load_entries(_log(proj)), ctx)
    assert next(o for o in out.obligations if o.id == ob).decision == "pendente_revisao"


def test_ca009_confirmacao_errada_nao_grava(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    extra = ["--justificativa", "j"]
    assert _release(proj, a, ob, run, tty=True, typed="QS-outra", extra=extra) == 2
    assert _lines(proj) == []


def test_ca010_confirmar_em_terminal(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    assert _release(proj, a, ob, run, tty=False, extra=["--justificativa", "j"]) == 0
    first = _lines(proj)[0]
    dh = json.loads(first)["id"]
    qid = _q(a, ob)[0]
    assert run(proj, "decidir", "--confirmar", dh, tty=True, typed=qid) == 0
    lines = _lines(proj)
    assert lines[0] == first
    conf = json.loads(lines[1])
    assert (conf["confirms"], conf["origin"]) == (dh, "terminal_interativo")
    b, _ = _analyze(proj, fake_llm)
    o = next(o for o in b.obligations if o.id == ob)
    assert o.decision == "liberado"
    assert o.override is not None
    assert o.override.confirmed_by == conf["id"]


def test_ca011_variavel_de_ambiente_nao_muda_a_origem(  # type: ignore[no-untyped-def]
    proj: Path, fake_llm, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    qid, ver = _q(a, ob)
    monkeypatch.setenv("SDQE_ORIGEM", "terminal_interativo")
    # Sem simular terminal: a entrada padrão do pytest não é um terminal.
    args = ["decidir", qid, "--versao", ver, "--obrigacao", f"{ob}=liberado", "--por", "P"]
    assert main(["--projeto", str(proj), *args, "--justificativa", "j"]) == 0
    assert json.loads(_lines(proj)[-1])["origin"] == "nao_interativo"


def test_ca012_linha_antiga_sem_origem_nao_vale(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    extra = ["--justificativa", "j"]
    assert _release(proj, a, ob, run, tty=True, typed=_q(a, ob)[0], extra=extra) == 0
    line = json.loads(_lines(proj)[-1])
    for k in ("justification", "origin", "status", "originals"):
        line.pop(k)
    line["key"] = {
        k: v
        for k, v in line["key"].items()
        if k not in {"requirement_sha256", "dependencies_sha256"}
    }
    _log(proj).write_text(json.dumps(line) + "\n", "utf-8")
    b, _ = _analyze(proj, fake_llm)
    assert next(o for o in b.obligations if o.id == ob).decision == "bloqueado"
    assert b.unconfirmed_decisions == [line["id"]]


def test_ca031_ca046_confirmar_recusado(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    qid = _q(a, ob)[0]
    assert _release(proj, a, ob, run, tty=False, extra=["--justificativa", "j"]) == 0
    dh = json.loads(_lines(proj)[0])["id"]
    n = len(_lines(proj))
    assert run(proj, "decidir", "--confirmar", dh, tty=False) == 2
    assert run(proj, "decidir", "--confirmar", dh, tty=True, typed="QS-errada") == 2
    assert run(proj, "decidir", "--confirmar", "DH-inexistente", tty=True, typed=qid) == 2
    assert len(_lines(proj)) == n
    assert run(proj, "decidir", "--confirmar", dh, tty=True, typed=qid) == 0
    n = len(_lines(proj))
    assert run(proj, "decidir", "--confirmar", dh, tty=True, typed=qid) == 2  # já confirmada
    # Expirada: a chave muda (texto do critério) e a análise é refeita.
    other = _ob(a, "amigável")
    assert _release(proj, a, other, run, tty=False, extra=["--justificativa", "j"]) == 0
    dh2 = json.loads(_lines(proj)[-1])["id"]
    spec = proj / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8").replace("amigável", "amigável e curta"), "utf-8")
    _analyze(proj, fake_llm)
    n = len(_lines(proj))
    assert run(proj, "decidir", "--confirmar", dh2, tty=True, typed=_q(a, other)[0]) == 2
    assert len(_lines(proj)) == n


def test_ca032_ajuda_declara_que_nao_autentica(capsys) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(SystemExit):
        main(["decidir", "--help"])
    out = capsys.readouterr().out
    assert "não autentica" in out
    assert "pseudoterminal" in out


# RF-003 ------------------------------------------------------------------------------------


def _confirmed(
    root: Path, a: AnalysisReport, ob: str, run: Terminal, value: str = "liberado"
) -> str:
    qid, ver = _q(a, ob)
    args = ["decidir", qid, "--versao", ver, "--obrigacao", f"{ob}={value}", "--por", "P"]
    if value == "liberado":
        args += ["--justificativa", "Risco aceito pelo produto"]
    assert run(root, *args, tty=True, typed=qid) == 0
    return str(json.loads(_lines(root)[-1])["id"])


def test_ca013_override_preserva_severidade_e_alerta(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    alert = next(o for o in a.obligations if o.id == ob).alert_ids[0]
    dh = _confirmed(proj, a, ob, run)
    b, _ = _analyze(proj, fake_llm)
    o = next(o for o in b.obligations if o.id == ob)
    assert (o.decision, o.severity) == ("liberado", "Critical")
    assert o.override is not None
    assert o.override.decision_id == dh
    assert o.override.original_decision == "bloqueado"
    assert o.override.original_severity == "Critical"
    assert o.override.justification == "Risco aceito pelo produto"
    assert next(al for al in b.alerts if al.id == alert).severity == "Critical"
    assert "CA-001" not in b.blocked_criteria
    assert b.schema_version == "1.3"


def test_ca014_ca015_liberacao_parcial_e_criterios_independentes(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    from sdqe.pipeline import evaluate_gate

    a, _ = _analyze(proj, fake_llm)
    assert "CA-003" in a.blocked_criteria
    y1, y2 = _ob(a, "amigável"), _ob(a, "bonito")
    _confirmed(proj, a, y1, run)
    ctx = build_context(proj, "analisar", llm=fake_llm({"analise_semantica": _review}))
    manifest = run_cycle(ctx, generate=False, execute=False)
    b = ctx.reports["analysis"]
    assert isinstance(b, AnalysisReport)
    assert next(o for o in b.obligations if o.id == y2).decision == "bloqueado"
    crit = next(c for c in b.criterion_decisions if c.criterion_id == "CA-003")
    assert crit.decision == "liberado_parcialmente"
    assert crit.override_obligations == [y1]
    assert "CA-003" not in b.blocked_criteria
    gate = evaluate_gate(ctx, manifest.status, manifest.steps, require_official=False)
    retained = next(r for r in gate.reasons if r.code == "obrigacao_retida")
    assert any(y2 in i or "bonito" in i or "CA-003" in i for i in retained.items)
    # CA-015: o CA-001, não citado, continua como a análise deixou.
    ca1 = next(o for o in b.obligations if o.id == _ob(a, "aviso"))
    assert (ca1.decision, ca1.override) == ("bloqueado", None)


def _expires(proj: Path, fake_llm, run, change: Callable[[], None]) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    dh = _confirmed(proj, a, ob, run)
    change()
    b, resumo = _analyze(proj, fake_llm)
    o = next((o for o in b.obligations if o.id == ob), None)
    assert o is None or o.override is None
    assert f"exceção expirada: {dh}" in resumo


def _edit_spec(proj: Path, old: str, new: str) -> Callable[[], None]:
    def _do() -> None:
        spec = proj / "spec" / "requisitos.md"
        text = spec.read_text("utf-8")
        assert old in text
        spec.write_text(text.replace(old, new), "utf-8")

    return _do


def test_ca016_ca040_texto_do_criterio_muda_com_o_mesmo_id(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _expires(
        proj,
        fake_llm,
        run,
        _edit_spec(proj, "item com 5 em estoque, a reserva", "item com 5 no estoque, a reserva"),
    )


def test_ca041_descricao_do_requisito_muda(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _expires(
        proj,
        fake_llm,
        run,
        _edit_spec(proj, "se houver estoque suficiente.", "se houver estoque livre."),
    )


def test_ca033_configuracao_muda(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    def _cfg() -> None:
        p = proj / "sdqe.json"
        cfg = json.loads(p.read_text("utf-8"))
        cfg["llm"] = {"model": "opus"}
        p.write_text(json.dumps(cfg), "utf-8")

    _expires(proj, fake_llm, run, _cfg)


def test_ca042_dependencia_obrigatoria_muda(app_python: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    spec = (
        SPEC.replace(
            "- CA-002: Ao reservar 5 unidades de um item com 5 em estoque, a reserva deve ser aceita.",
            "- CA-002: Depois da recusa (CA-001), o pedido deve continuar aberto.",
        )
        .replace(
            "- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada e o aviso deve ser adequado.",
            "- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.",
        )
        .replace(
            "- CA-003: Dado um cliente cadastrado, quando o pedido vale 100, então a mensagem deve ser amigável e o selo deve ser bonito.",
            "- CA-003: Depois da recusa (CA-001), a mensagem deve ser amigável e o selo deve ser bonito.",
        )
    )
    (app_python / "spec" / "requisitos.md").write_text(spec, "utf-8")
    a, _ = _analyze(app_python, fake_llm)
    ob = _ob(a, "amigável")
    deps = [d for o in a.obligations if o.id == ob for d in o.depends_on]
    assert [(d.criterion_id, d.kind) for d in deps] == [("CA-001", "precondicao")]
    dh = _confirmed(app_python, a, ob, run)
    b, _ = _analyze(app_python, fake_llm)
    assert next(o for o in b.obligations if o.id == ob).override is not None
    _edit_spec(app_python, "a reserva deve ser recusada.", "a reserva deve ser negada.")()
    c, resumo = _analyze(app_python, fake_llm)
    assert next(o for o in c.obligations if o.id == ob).override is None
    assert f"exceção expirada: {dh}" in resumo


def test_ca043_so_espacos_nao_invalida(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    _confirmed(proj, a, ob, run)
    _edit_spec(proj, "item com 5 em estoque, a reserva", "item  com 5   em estoque, a reserva")()
    b, resumo = _analyze(proj, fake_llm)
    assert next(o for o in b.obligations if o.id == ob).override is not None
    assert "exceção expirada" not in resumo


def test_ca044_versao_da_pergunta_muda(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    dh = _confirmed(proj, a, ob, run)
    # Simula a decisão tomada sobre uma versão anterior da pergunta (a causa mudou depois).
    line = json.loads(_lines(proj)[0])
    line["question_version"] = "versao-anterior"
    _log(proj).write_text(json.dumps(line) + "\n", "utf-8")
    b, resumo = _analyze(proj, fake_llm)
    assert next(o for o in b.obligations if o.id == ob).override is None
    assert f"exceção expirada: {dh}" in resumo


def test_ca017_revogacao_vale_a_mais_recente(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    _confirmed(proj, a, ob, run)
    b, _ = _analyze(proj, fake_llm)
    _confirmed(proj, b, ob, run, value="bloqueado")
    c, _ = _analyze(proj, fake_llm)
    assert next(o for o in c.obligations if o.id == ob).decision == "bloqueado"
    assert len(_lines(proj)) == 2


# RF-004 ------------------------------------------------------------------------------------


def test_ca018_ca034_geracao_so_das_liberadas(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    from sdqe.agents.test_generator import generation_restrictions

    a, _ = _analyze(proj, fake_llm)
    _confirmed(proj, a, _ob(a, "amigável"), run)
    b, _ = _analyze(proj, fake_llm)
    r = generation_restrictions(b)["CA-003"]
    assert r == {
        "testar_somente": ["a mensagem deve ser amigável"],
        "nao_testar": ["o selo deve ser bonito"],
    }
    # CA-034: pendente de revisão também fica fora.
    pend = b.model_copy(
        update={
            "obligations": [
                o.model_copy(update={"decision": "pendente_revisao"})
                if "bonito" in o.excerpt
                else o
                for o in b.obligations
            ]
        }
    )
    assert generation_restrictions(pend)["CA-003"]["nao_testar"] == ["o selo deve ser bonito"]


# RF-005 (gate e cobertura no ciclo) ---------------------------------------------------------

CA001_OLD = (
    "- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada."
)
CA001_NEW = CA001_OLD[:-1] + " e o aviso deve ser adequado."


@pytest.fixture
def one(app_python: Path) -> Path:
    """Fixture original com só o CA-001 ganhando a obrigação Critical (os testes existem)."""
    spec = app_python / "spec" / "requisitos.md"
    spec.write_text(spec.read_text("utf-8").replace(CA001_OLD, CA001_NEW), "utf-8")
    return app_python


def _clean_review(prompt: str) -> dict[str, object]:
    spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
    return {
        "criteria": [
            {
                "criterion_id": c["id"],
                "result_excerpt": c["texto"],
                "undefined_terms": [],
                "contradicts": [],
            }
            for r in spec
            for c in r["criterios"]
        ],
        "findings": [],
    }


def _cycle(root: Path, fake_llm, *, official: bool = False, review=None):  # type: ignore[no-untyped-def]
    from sdqe.pipeline import exit_code

    review = review or (_one_review if _is_one(root) else _review)
    ctx = build_context(
        root, "ciclo", llm=fake_llm({"analise_semantica": review}), require_official=official
    )
    manifest = run_cycle(ctx, generate=False, execute=True)
    return (
        ctx,
        manifest,
        summarize(ctx, manifest),
        exit_code(ctx, manifest, require_official=official),
    )


def _override_one(root: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(root, fake_llm)
    _confirmed(root, a, _ob(a, "aviso"), run)


def test_ca036_aprovacao_integral_sem_excecao(app_python: Path, fake_llm) -> None:  # type: ignore[no-untyped-def]
    _, manifest, resumo, code = _cycle(app_python, fake_llm, review=_clean_review)
    assert manifest.quality_gate is not None
    assert (manifest.quality_gate.status, code) == ("aprovado", 0)
    assert "Quality Gate:" not in resumo


def test_ca023_aprovado_com_excecoes_no_perfil_padrao(one: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _override_one(one, fake_llm, run)
    ctx, manifest, resumo, code = _cycle(one, fake_llm)
    gate = manifest.quality_gate
    assert gate is not None
    assert code == 0
    assert gate.status == "aprovado_com_excecoes"
    assert [(r.code, r.items) for r in gate.reasons] == [("excecao_humana", ["CA-001"])]
    assert "Quality Gate: aprovado com exceções" in resumo
    assert "CA-001" in resumo.split("Quality Gate:", 1)[1]
    # D-HO-06: coberto, mas não conta.
    cov = ctx.reports["coverage"]
    cc = next(c for r in cov.requirements for c in r.criteria if c.criterion_id == "CA-001")
    assert (cc.status, cc.exception) == ("coberto", True)
    assert cov.exception_criteria == ["CA-001"]
    assert cov.automatable_with_test == cov.automatable_total - 1
    ob = next(o for o in cov.obligations if o.criterion_id == "CA-001" and o.exception)
    assert ob.status == "verificada"
    assert cov.obligation_totals["excecao_humana"] == 1


def test_ca024_perfil_oficial_reprova(one: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _override_one(one, fake_llm, run)
    _, manifest, resumo, code = _cycle(one, fake_llm, official=True)
    gate = manifest.quality_gate
    assert gate is not None
    assert (code, gate.status) == (1, "reprovado")
    assert "excecao_humana" in [r.code for r in gate.reasons]
    assert "Quality Gate: reprovado" in resumo


def test_ca039_excecao_nao_esconde_outro_motivo(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    _confirmed(proj, a, _ob(a, "aviso"), run)  # CA-001 por exceção; CA-003 continua bloqueado
    _, manifest, _, code = _cycle(proj, fake_llm)
    gate = manifest.quality_gate
    assert gate is not None
    assert (code, gate.status) == (1, "reprovado")
    codes = {r.code for r in gate.reasons}
    assert {"critical_bloqueio", "excecao_humana"} <= codes


def test_ca019_falha_de_teste_com_excecao_e_falha(one: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _override_one(one, fake_llm, run)
    app = one / "app" / "estoque.py"
    app.write_text(app.read_text("utf-8").replace("quantidade <= estoque", "True"), "utf-8")
    ctx, manifest, _, code = _cycle(one, fake_llm)
    ex = ctx.reports["execution"]
    failed = [
        r.test_id for r in ex.results if r.outcome.value == "falhou" and "CA-001" in r.criterion_ids
    ]
    assert failed
    gate = manifest.quality_gate
    assert gate is not None
    assert code == 1
    reason = next(r for r in gate.reasons if r.code == "testes_falharam")
    assert set(failed) <= set(reason.items)


def test_ca020_ca022_ca037_indicadores(one: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _override_one(one, fake_llm, run)
    _cycle(one, fake_llm)
    out = one / "ind.json"
    assert main(["--projeto", str(one), "indicadores", "--saida", str(out)]) == 0
    doc = json.loads(out.read_text("utf-8"))
    rc = doc["indicators"]["requirement_coverage"]
    assert rc["counts"]["exception"] == 1
    assert rc["metric"]["numerator"] == rc["counts"]["covered"]
    assert rc["metric"]["denominator"] == rc["counts"]["eligible"]
    assert rc["metric"]["numerator"] < rc["metric"]["denominator"]
    exc = next(r for r in rc["reasons"] if r["code"] == "excecao_humana")
    assert exc["items"] == ["CA-001"]
    assert rc["classification"] != "adequado"
    sq = doc["indicators"]["specification_quality"]
    assert sq["classification"] == "critico"
    assert any(r["code"] == "critical" for r in sq["reasons"])
    qg = doc["indicators"]["quality_gate"]
    assert qg["gate"]["status"] == "aprovado_com_excecoes"
    assert qg["classification"] == "atencao"
    assert qg["metric"]["display"] == "aprovado_com_excecoes"
    # CA-045 (parte do núcleo): o documento passa na verificação do contrato.
    assert main(["--projeto", str(one), "indicadores", "--verificar", str(out)]) == 0


def test_ca020_contagem_exata_com_quatro_criterios() -> None:
    """CA-020: 4 critérios coberto, 1 com exceção -> 75.0 e motivo excecao_humana."""
    from sdqe.contracts import CoverageReport, CriterionCoverage, RequirementCoverage
    from sdqe.indicadores.calculos import requirement_coverage

    crits = [
        CriterionCoverage(criterion_id=f"CA-00{i}", text="t", status="coberto", exception=i == 4)
        for i in range(1, 5)
    ]
    cov = CoverageReport(
        schema_version="1.3",
        spec_sha256="x",
        requirements=[RequirementCoverage(requirement_id="RF-001", title="t", criteria=crits)],
        automatable_total=4,
        automatable_with_test=3,
        human_review=0,
        blocked=0,
        summary="s",
        uncovered_criteria=[],
        exception_criteria=["CA-004"],
    )

    class _Loaded:
        model = cov

    class _Run:
        def load(self, kind: str) -> _Loaded:
            return _Loaded()

    class _Reg:
        def artifact(self, run: object, kind: str) -> str:
            return "a"

        def evidence(self, aid: str, ptr: str) -> str:
            return "e"

        def pointed(self, aid: str, ptr: str) -> object:  # M4.0: origem do detalhe 1.1
            return {}

    import sdqe.indicadores.calculos as calc

    orig = calc._measured
    calc._measured = lambda run, m: (True, False)  # type: ignore[assignment]
    try:
        m = requirement_coverage(_Run(), _Reg())  # type: ignore[arg-type]
    finally:
        calc._measured = orig  # type: ignore[assignment]
    assert m.metric.value == 75.0
    assert m.counts["exception"] == 1
    assert [r.code for r in m.reasons if r.code == "excecao_humana"] == ["excecao_humana"]
    assert m.classification != "adequado"


# RF-006 ------------------------------------------------------------------------------------


def test_ca026_ca035_resumo_de_analisar_e_ciclo(one: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    _override_one(one, fake_llm, run)
    _, resumo = _analyze(one, fake_llm)
    assert "exceções humanas ativas: 1" in resumo
    assert "CA-001" in resumo.split("exceções humanas ativas: 1", 1)[1].splitlines()[0]
    _, _, resumo_ciclo, _ = _cycle(one, fake_llm)
    assert "exceções humanas ativas: 1" in resumo_ciclo


def test_ca025_historico_com_os_quatro_estados(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    aviso, amig, bonito = _ob(a, "aviso"), _ob(a, "amigável"), _ob(a, "bonito")
    ativa = _confirmed(proj, a, aviso, run)
    revogada = _confirmed(proj, a, bonito, run)
    _confirmed(proj, a, bonito, run, value="bloqueado")
    assert _release(proj, a, amig, run, tty=False, extra=["--justificativa", "j"]) == 0
    nao_conf = json.loads(_lines(proj)[-1])["id"]
    # Expirada: decisão confirmada sobre uma versão anterior da pergunta.
    a2, _ = _analyze(proj, fake_llm)
    qid, ver = _q(a2, amig)
    args = ["decidir", qid, "--versao", ver, "--obrigacao", f"{amig}=liberado", "--por", "P"]
    assert run(proj, *args, "--justificativa", "j", tty=True, typed=qid) == 0
    lines = _lines(proj)
    exp = json.loads(lines[-1])
    exp["question_version"] = "anterior"
    _log(proj).write_text("\n".join([*lines[:-1], json.dumps(exp)]) + "\n", "utf-8")
    _analyze(proj, fake_llm)
    capsys.readouterr()
    assert run(proj, "excecoes") == 0
    out = capsys.readouterr().out
    states = {ln.split()[0]: ln.split()[1] for ln in out.splitlines() if ln.startswith("DH-")}
    assert states == {
        ativa: "ativa",
        revogada: "revogada",
        nao_conf: "nao_confirmada",
        exp["id"]: "expirada",
    }
    first = next(ln for ln in out.splitlines() if ln.startswith(ativa))
    assert "severidade original Critical" in first
    assert "Risco aceito pelo produto" in first
    assert "não autentica" in out


def test_ca027_severidade_nunca_muda(proj: Path, fake_llm, run) -> None:  # type: ignore[no-untyped-def]
    base, _ = _analyze(proj, fake_llm)

    def sev(a: AnalysisReport) -> tuple[object, ...]:
        return (
            sorted((x.id, x.severity) for x in a.alerts),
            sorted((x.id, x.severity) for x in a.obligations),
            sorted((x.criterion_id, x.severity) for x in a.criterion_decisions),
        )

    expected = sev(base)
    ob = _ob(base, "aviso")
    _confirmed(proj, base, ob, run)  # CA-003
    assert sev(_analyze(proj, fake_llm)[0]) == expected
    _confirmed(proj, base, _ob(base, "amigável"), run, value="bloqueado")  # CA-004
    assert sev(_analyze(proj, fake_llm)[0]) == expected
    assert (
        _release(proj, base, _ob(base, "bonito"), run, extra=["--justificativa", "j"]) == 0
    )  # CA-007
    assert sev(_analyze(proj, fake_llm)[0]) == expected
    dh = json.loads(_lines(proj)[-1])["id"]
    assert (
        run(proj, "decidir", "--confirmar", dh, tty=True, typed=_q(base, _ob(base, "bonito"))[0])
        == 0
    )  # CA-010
    assert sev(_analyze(proj, fake_llm)[0]) == expected
    b, _ = _analyze(proj, fake_llm)
    _confirmed(proj, b, ob, run, value="bloqueado")  # CA-017
    assert sev(_analyze(proj, fake_llm)[0]) == expected


def test_ca038_saidas_nunca_dizem_autenticada(proj: Path, fake_llm, run, capsys) -> None:  # type: ignore[no-untyped-def]
    a, _ = _analyze(proj, fake_llm)
    ob = _ob(a, "aviso")
    capsys.readouterr()
    assert _release(proj, a, ob, run, tty=False, extra=["--justificativa", "j"]) == 0
    dh = json.loads(_lines(proj)[-1])["id"]
    assert run(proj, "decidir", "--confirmar", dh, tty=True, typed=_q(a, ob)[0]) == 0
    _, resumo = _analyze(proj, fake_llm)
    assert run(proj, "excecoes") == 0
    out = capsys.readouterr().out
    exception_summary = "\n".join(
        ln for ln in resumo.splitlines() if "exce" in ln or "confirma" in ln or "Quality Gate" in ln
    )
    for text in (out, exception_summary):
        low = text.lower()
        for word in ("autenticada", "autenticado", "verificada", "verificado"):
            assert word not in low.replace("não autentica", ""), (word, text)
