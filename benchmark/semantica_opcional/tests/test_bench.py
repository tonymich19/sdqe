"""Executor do benchmark A/B/C: estado inicial por cenário, recusa sem --executar e métricas."""

from __future__ import annotations

import json
from pathlib import Path

from benchmark.semantica_opcional import bench, metricas
from benchmark.semantica_opcional.projetos import PROJETOS, preparar


def test_s0_limpa_testes_gerados_e_c_mantem_suite_de_referencia(tmp_path: Path) -> None:
    p = PROJETOS["demo-py"]
    a = preparar(
        p, tmp_path / "a", externos=None, materiais=None, llm={"model": "opus"}, cenario="A"
    )
    c = preparar(
        p, tmp_path / "c", externos=None, materiais=None, llm={"model": "opus"}, cenario="C"
    )
    assert not (a / "tests" / "sdqe").exists()
    assert any((c / "tests" / "sdqe").glob("test_*.py"))
    assert json.loads((a / "sdqe.json").read_text("utf-8"))["llm"]["model"] == "opus"


def test_cenarios_pagos_nao_rodam_sem_executar(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    assert (
        bench.main(
            ["rodar", "--saida", str(tmp_path), "--projetos", "demo-py", "--cenarios", "A", "B"]
        )
        == 0
    )
    assert "nada roda sem --executar" in capsys.readouterr().out
    assert not list(tmp_path.glob("demo-py/*"))


def _linha(rep: int, aprovados: list[str], custo: float) -> dict[str, object]:
    return {
        "projeto": "x",
        "cenario": "B",
        "repeticao": rep,
        "custo_usd": custo,
        "gate_status": "reprovado",
        "_testes": [{"resultado": "passou", "criterios": [c]} for c in aprovados],
        "_bloqueados": [],
    }


def test_agregar_mede_estabilidade_e_dispersao() -> None:
    g = metricas.agregar([_linha(1, ["CA-1", "CA-2"], 1.0), _linha(2, ["CA-1"], 3.0)])[0]
    assert g["custo_usd"] == {"media": 2.0, "min": 1.0, "max": 3.0, "desvio": 1.0}
    assert g["estabilidade"]["jaccard_criterios_aprovados"] == 0.5
    assert g["estabilidade"]["gate_igual_em_todas"] is True


def test_folha_de_adjudicacao_vem_em_branco() -> None:
    linha = _linha(1, ["CA-1"], 0.0)
    linha["_testes"] = [
        {"test_id": "t", "criterios": ["CA-1"], "resultado": "falhou", "mensagem": "m"}
    ]
    (row,) = metricas.folha_adjudicacao([linha])
    assert row["rastreio_correto (sim/nao)"] == ""
    assert row["falha_e (defeito_real/falso_positivo/nao_se_aplica)"] == ""


def test_projeto_local_usa_config_propria_e_config_c(tmp_path: Path) -> None:
    ext = tmp_path / "ext"
    src = ext / "pricepulse-s5"
    gen = src / "src/test/kotlin/com/tonycorreia/pricepulsebackend/sdqe"
    gen.mkdir(parents=True)
    (gen / "SdqeRf001Test.kt").write_text("x", "utf-8")
    (src / "sdqe.json").write_text(json.dumps({"test_paths": ["gerados"]}), "utf-8")
    (src / "sdqe.C.json").write_text(json.dumps({"test_paths": ["existentes"]}), "utf-8")
    p = PROJETOS["pricepulse-s5"]
    a = preparar(
        p, tmp_path / "a", externos=ext, materiais=None, llm={"model": "opus"}, cenario="A"
    )
    c = preparar(
        p, tmp_path / "c", externos=ext, materiais=None, llm={"model": "opus"}, cenario="C"
    )
    assert json.loads((a / "sdqe.json").read_text("utf-8"))["test_paths"] == ["gerados"]
    assert json.loads((c / "sdqe.json").read_text("utf-8"))["test_paths"] == ["existentes"]
    assert not (a / "sdqe.C.json").exists()
    assert not (a / "src/test/kotlin/com/tonycorreia/pricepulsebackend/sdqe").exists()


def test_teto_para_antes_da_execucao_paga(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    run = tmp_path / "demo-py" / "A-r1" / "projeto" / ".sdqe" / "runs" / "x"
    run.mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"llm": {"cost_usd": 18.0}}), "utf-8")
    assert bench.custo_acumulado(tmp_path) == 18.0
    argv = ["rodar", "--saida", str(tmp_path), "--projetos", "demo-ts", "--cenarios", "B"]
    assert bench.main([*argv, "--executar", "--teto-usd", "20"]) == 3
    assert "PARADA" in capsys.readouterr().out
    assert not (tmp_path / "demo-ts").exists()
