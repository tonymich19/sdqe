"""M5: unidade da geração do dashboard (CA-025, CA-027, CA-028 e o escape de dados.js)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from sdqe import painel

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "indicadores-1.0" / "demo-python"


def test_json_seguro_igual_ao_build_do_frontend() -> None:
    texto = "</script><b>&  "
    js = painel.json_seguro({"t": texto})
    for proibido in ("<", ">", "&", " ", " "):
        assert proibido not in js
    assert json.loads(js) == {"t": texto}
    assert painel.conteudo_dados({"a": 1}) == 'window.SDQE_INDICADORES = Object.freeze({"a":1});\n'


def test_ca_027_estaticos_empacotados() -> None:
    nomes = {p.relative_to(painel.ESTATICO).as_posix() for p in painel.ESTATICO.rglob("*")}
    for f in ("index.html", "js/painel.js", "css/painel.min.css", "MANIFESTO.json"):
        assert f in nomes
    assert "dados.js" not in nomes
    assert painel.conferir_estatico(painel.ESTATICO) == []
    html = (painel.ESTATICO / "index.html").read_text(encoding="utf-8")
    assert 'src="./dados.js"' in html


def test_ca_028_estatico_alterado(tmp_path: Path) -> None:
    est = tmp_path / "estatico"
    shutil.copytree(painel.ESTATICO, est)
    alvo = est / "js" / "painel.js"
    alvo.write_bytes(alvo.read_bytes() + b"//x")
    root = tmp_path / "demo"
    shutil.copytree(FIXTURE, root)
    saida = tmp_path / "saida"
    r = painel.gerar(root, saida=saida, estatico=est)
    assert not r.generated
    assert any(p.startswith("estatico_divergente js/painel.js") for p in r.problems)
    assert not saida.exists()


def test_manifesto_ausente(tmp_path: Path) -> None:
    assert painel.conferir_estatico(tmp_path)[0].startswith("estatico_divergente MANIFESTO.json")


def test_arquivo_do_manifesto_ausente(tmp_path: Path) -> None:
    est = tmp_path / "estatico"
    shutil.copytree(painel.ESTATICO, est)
    (est / "index.html").unlink()
    assert painel.conferir_estatico(est) == ["estatico_divergente index.html: arquivo ausente"]


def test_documento_fora_do_schema(tmp_path: Path) -> None:
    root = tmp_path / "demo"
    shutil.copytree(FIXTURE, root)
    arq = tmp_path / "x.json"
    arq.write_text(json.dumps({"kind": "outro"}), encoding="utf-8")
    r = painel.gerar(root, dados=arq, saida=tmp_path / "s")
    assert not r.generated
    assert r.problems[0].startswith("documento_invalido /")
    assert r.motivo is not None
    assert r.linhas()[-1] == f"Dashboard não gerado: {r.motivo}"


def test_falha_na_troca_restaura_o_anterior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "demo"
    shutil.copytree(FIXTURE, root)
    saida = tmp_path / "s"
    assert painel.gerar(root, saida=saida).generated
    antes = (saida / "dados.js").read_bytes()
    real = Path.rename

    def rename(self: Path, alvo: Path) -> Path:
        if self.name == "painel" and Path(alvo) == saida:
            raise OSError("falha simulada")
        return real(self, alvo)

    monkeypatch.setattr(Path, "rename", rename)
    r = painel.gerar(root, saida=saida)
    assert not r.generated
    assert r.problems[0].startswith("saida_nao_gravavel")
    assert (saida / "dados.js").read_bytes() == antes
    assert sorted(p.name for p in tmp_path.iterdir()) == ["demo", "s"]


def test_ca_025_guia_descreve_o_dashboard() -> None:
    guia = (ROOT / "docs" / "guia.md").read_text(encoding="utf-8")
    i = guia.index("## Dashboard local (`sdqe painel`)")
    secao = guia[i : guia.find("\n## ", i + 1)]
    for termo in ("especificação", "mensagens de erro", "trechos de código", "registros humanos"):
        assert termo in secao
    assert "não publica" in secao


def test_gitattributes_impede_conversao_de_fim_de_linha_nos_estaticos() -> None:
    # Clone no Windows com core.autocrlf=true trocava LF por CRLF e o painel recusava os estáticos.
    raiz = Path(__file__).resolve().parents[2]
    linhas = (raiz / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert "src/sdqe/painel/estatico/** -text" in linhas
