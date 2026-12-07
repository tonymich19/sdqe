"""M5: ``sdqe painel`` e ``--painel`` (docs/dashboard/m5/requisitos.md, CA-001 a CA-024, CA-026).

Usa a demo Python real (ciclo sem IA) e a revisão do M1 congelada (execuções anteriores ao gate).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from sdqe import painel
from sdqe.cli import main

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "exemplos" / "demo-estoque-python"
REVISAO_M1 = ROOT / "tests" / "fixtures" / "indicadores-1.0" / "revisao-m1"
DOC = Path(".sdqe") / "indicadores" / "indicators.v1.json"
PAINEL = Path(".sdqe") / "painel"
XSS = "</script><script>alert(1)</script>"


@pytest.fixture(scope="module")
def demo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    dst = tmp_path_factory.mktemp("demo") / "demo"
    shutil.copytree(DEMO, dst)
    assert main(["--projeto", str(dst), "ciclo", "--sem-ia"]) == 1  # gate reprovado na demo
    return dst


@pytest.fixture
def copia(demo: Path, tmp_path: Path) -> Path:
    dst = tmp_path / "demo"
    shutil.copytree(demo, dst)
    return dst


def _run(root: Path, *args: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    capsys.readouterr()
    code = main(["--projeto", str(root), *args])
    return code, capsys.readouterr().out


def _dados(pasta: Path) -> Any:
    js = (pasta / "dados.js").read_text(encoding="utf-8")
    prefixo, sufixo = "window.SDQE_INDICADORES = Object.freeze(", ");\n"
    assert js.startswith(prefixo)
    assert js.endswith(sufixo)
    return json.loads(js[len(prefixo) : -len(sufixo)])


def _hashes(pasta: Path) -> dict[str, str]:
    return {
        p.relative_to(pasta).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(pasta.rglob("*"))
        if p.is_file()
    }


def _runs(root: Path) -> list[str]:
    return sorted(p.name for p in (root / ".sdqe" / "runs").iterdir())


# ------------------------------------------------------------------ RF-001


def test_ca_001_gera_na_pasta_padrao(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = _run(copia, "painel", capsys=capsys)
    assert code == 0
    assert (copia / PAINEL / "index.html").is_file()
    assert (copia / PAINEL / "dados.js").is_file()
    assert f"Abra no navegador: {(copia / PAINEL / 'index.html').resolve()}" in out.splitlines()


def test_ca_002_saida_escolhida(
    copia: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    x = tmp_path / "x"
    code, _ = _run(copia, "painel", "--saida", str(x), capsys=capsys)
    assert code == 0
    assert (x / "index.html").is_file()
    assert not (copia / PAINEL).exists()


def test_ca_003_ca_004_calcula_sem_executar_nada(
    copia: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert not (copia / DOC).exists()
    antes_runs = _runs(copia)
    antes = _hashes(copia / ".sdqe" / "runs")
    code, _ = _run(copia, "painel", capsys=capsys)
    assert code == 0
    assert (copia / DOC).is_file()
    assert _runs(copia) == antes_runs
    assert _hashes(copia / ".sdqe" / "runs") == antes


def test_ca_005_texto_com_script(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    spec = root / "spec" / "requisitos.md"
    texto = spec.read_text(encoding="utf-8")
    alvo = "a reserva deve ser recusada."
    assert alvo in texto
    spec.write_text(texto.replace(alvo, f"a reserva deve ser recusada {XSS}.", 1), "utf-8")
    assert main(["--projeto", str(root), "ciclo", "--sem-ia"]) in {0, 1}
    code, _ = _run(root, "painel", capsys=capsys)
    assert code == 0
    js = (root / PAINEL / "dados.js").read_text(encoding="utf-8")
    assert "</script>" not in js
    assert XSS in json.dumps(_dados(root / PAINEL), ensure_ascii=False)


def test_ca_006_sem_node_no_path(copia: Path) -> None:
    bindir = str(Path(sys.executable).parent)
    assert shutil.which("node", path=bindir) is None
    env = {"PATH": bindir, "HOME": str(copia), "LANG": "C.UTF-8"}
    r = subprocess.run(
        [sys.executable, "-m", "sdqe.cli", "--projeto", str(copia), "painel"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stdout + r.stderr


# ------------------------------------------------------------------ RF-002


def test_ca_007_dados_iguais_ao_documento(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--projeto", str(copia), "indicadores"]) == 0
    d = json.loads((copia / DOC).read_text(encoding="utf-8"))
    code, _ = _run(copia, "painel", "--dados", str(copia / DOC), capsys=capsys)
    assert code == 0
    assert _dados(copia / PAINEL) == d


def test_documento_anterior_a_execucao_nova_e_recalculado(
    copia: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Achado no PricePulse S7 (07/12): `sdqe painel` mostrava o documento gravado antes de um
    ciclo novo. Com execução mais nova que as do documento, ele é calculado de novo."""
    assert main(["--projeto", str(copia), "indicadores"]) == 0
    antes = json.loads((copia / DOC).read_text(encoding="utf-8"))
    assert main(["--projeto", str(copia), "analisar", "--sem-ia"]) in (0, 1)
    nova = _runs(copia)[-1]
    assert nova not in {r["run_id"] for r in antes["runs"]}
    code, out = _run(copia, "painel", capsys=capsys)
    assert code == 0
    assert "calculado de novo" in out
    depois = json.loads((copia / DOC).read_text(encoding="utf-8"))
    assert nova in {r["run_id"] for r in depois["runs"]}
    assert _dados(copia / PAINEL) == depois
    # sem execução nova, o documento gravado é usado como está
    code, out = _run(copia, "painel", capsys=capsys)
    assert code == 0
    assert "calculado de novo" not in out


def test_ca_008_gate_reprovado_nao_vira_aprovacao(
    copia: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--projeto", str(copia), "indicadores"]) == 0
    antes = (copia / DOC).read_bytes()
    code, out = _run(copia, "painel", capsys=capsys)
    linhas = out.splitlines()
    assert code == 0
    assert "Dashboard gerado" in linhas
    assert "Quality Gate: reprovado" in linhas
    assert (copia / DOC).read_bytes() == antes


def test_ca_026_documento_sem_gate(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "rm1"
    shutil.copytree(REVISAO_M1, root)
    code, out = _run(root, "painel", capsys=capsys)
    assert code == 0
    assert "Quality Gate: não disponível no documento" in out.splitlines()
    assert "aprovado" not in out
    assert "reprovado" not in out


# ------------------------------------------------------------------ RF-003


def test_ca_009_so_analise(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    main(["--projeto", str(root), "analisar", "--sem-ia"])
    code, _ = _run(root, "painel", capsys=capsys)
    assert code == 0
    doc = _dados(root / PAINEL)
    assert doc["indicators"]["requirement_coverage"]["availability"] == "ausente"


def test_ca_010_execucao_incompleta(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cfg = json.loads((copia / "sdqe.json").read_text(encoding="utf-8"))
    cfg["timeout_s"] = 0.01
    (copia / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    assert main(["--projeto", str(copia), "ciclo", "--sem-ia"]) == 2
    code, out = _run(copia, "painel", capsys=capsys)
    assert code == 0
    assert "Quality Gate: incompleto" in out.splitlines()


# ------------------------------------------------------------------ RF-004


def test_ca_011_sem_execucoes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    code, out = _run(root, "painel", capsys=capsys)
    assert code == 2
    assert "Dashboard não gerado" in out


def _doc_salvo(copia: Path) -> dict[str, Any]:
    assert main(["--projeto", str(copia), "indicadores"]) == 0
    return json.loads((copia / DOC).read_text(encoding="utf-8"))


def test_ca_012_valor_sem_evidencia(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    d = _doc_salvo(copia)
    nome = next(n for n, i in d["indicators"].items() if i["metric"]["value"] is not None)
    d["indicators"][nome]["metric"]["evidence"] = []
    arq = copia / "alterado.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    code, out = _run(copia, "painel", "--dados", str(arq), capsys=capsys)
    assert code == 2
    assert "documento_invalido" in out
    assert f"/indicators/{nome}/metric" in out
    assert not (copia / PAINEL).exists()


def test_ca_013_hash_divergente(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    d = _doc_salvo(copia)
    ev = d["evidence"][0]
    art = next(a for a in d["artifacts"] if a["id"] == ev["artifact"])
    caminho = copia / art["path"]
    caminho.write_bytes(caminho.read_bytes() + b" ")
    code, out = _run(copia, "painel", capsys=capsys)
    assert code == 2
    assert "hash_divergente" in out


def test_ca_014_dashboard_anterior_intacto(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(copia, "painel", capsys=capsys)[0] == 0
    antes = _hashes(copia / PAINEL)
    arq = copia / "invalido.json"
    arq.write_text("{}", encoding="utf-8")
    code, _ = _run(copia, "painel", "--dados", str(arq), capsys=capsys)
    assert code == 2
    assert _hashes(copia / PAINEL) == antes


# ------------------------------------------------------------------ RF-005


def test_ca_015_sem_opcao_nao_gera(tmp_path: Path) -> None:
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    main(["--projeto", str(root), "ciclo", "--sem-ia"])
    assert not (root / PAINEL).exists()


def test_ca_016_ciclo_com_painel(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    shutil.copytree(DEMO, a)
    shutil.copytree(DEMO, b)
    sem, _ = _run(a, "ciclo", "--sem-ia", capsys=capsys)
    com, out = _run(b, "ciclo", "--sem-ia", "--painel", capsys=capsys)
    assert com == sem
    assert (b / PAINEL / "index.html").is_file()
    assert str((b / PAINEL / "index.html").resolve()) in out


def test_ca_017_configuracao_gerar_ao_final(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    cfg = json.loads((root / "sdqe.json").read_text(encoding="utf-8"))
    cfg["painel"] = {"gerar_ao_final": True}
    (root / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    _, out = _run(root, "ciclo", "--sem-ia", capsys=capsys)
    assert (root / PAINEL / "index.html").is_file()
    assert "Dashboard gerado" in out


def test_ca_018_falha_do_painel_nao_muda_o_codigo(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    cfg = json.loads((root / "sdqe.json").read_text(encoding="utf-8"))
    cfg["painel"] = {"saida": "sdqe.json/painel"}  # pai é um arquivo: não pode ser gravada
    (root / "sdqe.json").write_text(json.dumps(cfg), encoding="utf-8")
    code, out = _run(root, "ciclo", "--sem-ia", "--painel", capsys=capsys)
    assert code == 1
    assert out.index("Relatórios:") < out.index("Dashboard não gerado")


def test_ca_019_mesma_funcao(
    copia: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    chamadas: list[dict[str, Any]] = []

    def falsa(root: Path, **kw: Any) -> painel.Resultado:
        chamadas.append({"root": root, **kw})
        return painel.Resultado(problems=["x"], motivo="teste")

    monkeypatch.setattr(painel, "gerar", falsa)
    _run(copia, "analisar", "--sem-ia", "--painel", capsys=capsys)
    _run(copia, "painel", capsys=capsys)
    assert len(chamadas) == 2
    assert chamadas[0]["recalcular"] is True


# ------------------------------------------------------------------ RF-006 e RF-007


def test_ca_021_sem_git_sem_ci_sem_rede(
    copia: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert not (copia / ".git").exists()
    for k in list(os.environ):
        if k in {"CI", "GITHUB_ACTIONS"} or k.startswith("GITHUB_"):
            monkeypatch.delenv(k)

    def sem_rede(*_: object, **__: object) -> None:
        raise OSError("rede bloqueada no teste")

    monkeypatch.setattr(socket.socket, "connect", sem_rede)
    monkeypatch.setattr(socket, "create_connection", sem_rede)
    code, _ = _run(copia, "painel", capsys=capsys)
    assert code == 0


def test_ca_022_json(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = _run(copia, "painel", "--json", capsys=capsys)
    assert code == 0
    r = json.loads(out)
    doc = _dados(copia / PAINEL)
    assert r["generated"] is True
    assert r["dashboard"] == str((copia / PAINEL / "index.html").resolve())
    assert r["quality_gate_status"] == doc["indicators"]["quality_gate"]["gate"]["status"]
    assert r["problems"] == []


def test_ca_023_json_sem_execucoes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    code, out = _run(root, "painel", "--json", capsys=capsys)
    assert code == 2
    r = json.loads(out)
    assert r["generated"] is False
    assert r["dashboard"] is None
    assert r["problems"]


def test_ca_024_aviso_depois_do_caminho(copia: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = _run(copia, "painel", capsys=capsys)
    linhas = out.splitlines()
    i = next(k for k, x in enumerate(linhas) if x.startswith("Abra no navegador: "))
    assert linhas[i + 1] == painel.AVISO
