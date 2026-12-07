"""Testes do contrato comum (achado normalizado) e do pontuador do benchmark comparativo.

Escritos antes da implementação (TDD). Rodar com:
    pytest benchmark/comparativo/tests -q
"""

from __future__ import annotations

import pytest

from benchmark.comparativo import contrato, pontuar

# ---------------------------------------------------------------- contrato


def test_severidade_normalizada_por_participante():
    assert contrato.normalizar_severidade("sdqe", "Critical") == "critico"
    assert contrato.normalizar_severidade("sdqe", "Warning") == "medio"
    assert contrato.normalizar_severidade("spec-auditor", "Blocker") == "critico"
    assert contrato.normalizar_severidade("spec-auditor", "High") == "alto"
    assert contrato.normalizar_severidade("spec-kit", "CRITICAL") == "critico"
    assert contrato.normalizar_severidade("analyze-spec", "suggestion") == "baixo"


def test_severidade_desconhecida_nao_e_inventada():
    assert contrato.normalizar_severidade("spec-auditor", "Gigantic") is None
    assert contrato.normalizar_severidade("spec-auditor", None) is None


def test_categoria_mapeada_e_grupo():
    assert contrato.normalizar_categoria("sdqe", "termo_sem_definicao") == "ambiguidade"
    assert contrato.normalizar_categoria("sdqe", "resultado_ausente") == "incompleto"
    assert contrato.normalizar_categoria("spec-kit", "Duplication") == "redundancia"
    assert contrato.normalizar_categoria("spec-auditor", "Consistency") == "contradicao"
    assert contrato.normalizar_categoria("spec-auditor", "Structure") == "estrutura"
    # Lacunas de especificação formam um grupo comparável em nível grosso.
    assert contrato.GRUPO["ambiguidade"] == contrato.GRUPO["incompleto"]
    assert contrato.GRUPO["contradicao"] != contrato.GRUPO["ambiguidade"]


def test_categoria_desconhecida_vira_outro_sem_perder_original():
    a = contrato.achado("x", "Coisa Nova", "High", requisito="CA-001")
    assert a["categoria"] == "outro"
    assert a["categoria_original"] == "Coisa Nova"
    assert a["severidade_original"] == "High"


def test_achado_preserva_campos_ausentes_como_none():
    a = contrato.achado("claude-sem-skills", "ambiguidade", None)
    assert a["severidade_normalizada"] is None
    assert a["requisito"] is None
    assert a["trecho"] is None
    assert a["confianca"] is None
    assert a["obrigacoes"] is None  # não suportado != lista vazia


def test_estrutura_fica_fora_da_metrica_semantica():
    assert not contrato.semantico("estrutura")
    assert contrato.semantico("contradicao")


# ---------------------------------------------------------------- pontuar


def _ref(achados, *, adjudicado=True):
    return {"caso": "C1", "adjudicado": adjudicado, "achados": achados, "documento": "doc"}


def test_casamento_um_para_um_por_requisito_e_categoria():
    ref = _ref(
        [
            {"requisito": "CA-001", "categoria": "ambiguidade", "severidade": "critico"},
            {"requisito": "CA-002", "categoria": "contradicao", "severidade": "critico"},
        ]
    )
    pred = [
        contrato.achado("p", "ambiguidade", None, requisito="CA-001"),
        contrato.achado("p", "ambiguidade", None, requisito="CA-001"),  # duplicado: FP
        contrato.achado("p", "redundancia", None, requisito="CA-003"),  # FP
    ]
    r = pontuar.casar(ref, pred, nivel="estrito")
    assert (r["vp"], r["fp"], r["fn"]) == (1, 2, 1)


def test_requisito_ausente_casa_por_categoria():
    ref = _ref([{"requisito": "CA-001", "categoria": "ambiguidade", "severidade": "critico"}])
    pred = [contrato.achado("p", "ambiguidade", None)]
    assert pontuar.casar(ref, pred, nivel="estrito")["vp"] == 1


def test_nivel_grupo_aceita_categorias_do_mesmo_grupo():
    ref = _ref([{"requisito": "CA-001", "categoria": "ambiguidade", "severidade": "critico"}])
    pred = [contrato.achado("p", "incompleto", None, requisito="CA-001")]
    assert pontuar.casar(ref, pred, nivel="estrito")["vp"] == 0
    assert pontuar.casar(ref, pred, nivel="grupo")["vp"] == 1


def test_achados_estruturais_nao_contam_como_falso_positivo_semantico():
    ref = _ref([])
    pred = [contrato.achado("spec-auditor-lint", "Structure", "High")]
    r = pontuar.casar(ref, pred, nivel="estrito")
    assert (r["vp"], r["fp"], r["fn"]) == (0, 0, 0)
    assert r["fora_do_escopo"] == 1


def test_metricas_com_numerador_e_denominador():
    m = pontuar.metricas(vp=3, fp=1, fn=2, casos_sem_defeito=4, casos_sem_defeito_com_fp=1)
    assert m["precision"] == {"valor": 0.75, "num": 3, "den": 4}
    assert m["recall"] == {"valor": 0.6, "num": 3, "den": 5}
    assert m["f1"]["valor"] == pytest.approx(2 * 0.75 * 0.6 / 1.35)
    assert m["taxa_fn"]["valor"] == pytest.approx(0.4)
    assert m["taxa_fp_casos_validos"] == {"valor": 0.25, "num": 1, "den": 4}


def test_metricas_sem_denominador_sao_inconclusivas():
    m = pontuar.metricas(vp=0, fp=0, fn=0, casos_sem_defeito=0, casos_sem_defeito_com_fp=0)
    assert m["precision"]["valor"] is None
    assert m["recall"]["valor"] is None
    assert m["f1"]["valor"] is None


def test_recall_critico_conta_so_esperados_criticos():
    ref = _ref(
        [
            {"requisito": "CA-001", "categoria": "ambiguidade", "severidade": "critico"},
            {"requisito": "CA-002", "categoria": "fronteira", "severidade": "medio"},
        ]
    )
    pred = [contrato.achado("p", "fronteira", None, requisito="CA-002")]
    r = pontuar.casar(ref, pred, nivel="estrito")
    assert (r["criticos_esperados"], r["criticos_encontrados"]) == (1, 0)


def test_qualidade_da_evidencia_trecho_literal():
    ref = {
        "caso": "C1",
        "adjudicado": True,
        "achados": [],
        "documento": 'O  status deve ser\n"Pago".',
    }
    assert pontuar.evidencia_verificavel(ref, 'status deve ser "Pago"') is True
    assert pontuar.evidencia_verificavel(ref, "status deve ser Quitado") is False
    assert pontuar.evidencia_verificavel(ref, None) is None


def test_consistencia_entre_execucoes_jaccard():
    r1 = [contrato.achado("p", "ambiguidade", None, requisito="CA-001")]
    r2 = [contrato.achado("p", "ambiguidade", None, requisito="CA-001")]
    r3 = [contrato.achado("p", "contradicao", None, requisito="CA-001")]
    assert pontuar.consistencia([r1, r2]) == 1.0
    assert pontuar.consistencia([r1, r3]) == 0.0
    assert pontuar.consistencia([[], []]) == 1.0
    assert pontuar.consistencia([r1]) is None


def test_decomposicao_nao_suportada_fica_fora():
    exp = ["o status deve ser Pago", "o e-mail deve ser enviado"]
    assert pontuar.decomposicao(exp, None) is None
    d = pontuar.decomposicao(exp, ["O status deve ser Pago."])
    assert d == {"esperadas": 2, "encontradas": 1, "propostas": 1}


def test_agregado_separa_adjudicados_de_indicativos():
    casos = [
        {
            "ref": _ref([{"requisito": None, "categoria": "contradicao", "severidade": "critico"}]),
            "pred": [contrato.achado("p", "contradicao", None)],
        },
        {
            "ref": {**_ref([]), "caso": "C2", "adjudicado": False},
            "pred": [contrato.achado("p", "ambiguidade", None)],
        },
    ]
    ag = pontuar.agregar(casos, nivel="estrito")
    assert ag["adjudicados"]["precision"]["valor"] == 1.0
    assert ag["adjudicados"]["casos"] == 1
    assert ag["todos_indicativo"]["precision"]["valor"] == 0.5
    assert ag["por_categoria"]["contradicao"]["vp"] == 1


# ---------------------------------------------------------------- referência e adaptadores

from benchmark.comparativo import adaptadores, referencia  # noqa: E402


def test_referencia_extrai_requisito_unico_e_normaliza():
    caso = {
        "id": "G2-X",
        "split": "desenvolvimento",
        "category": "contradicao",
        "approval": {"state": "aprovado"},
        "input": {"document": "doc", "document_type": "functional_spec"},
        "expected": {
            "findings": [
                {"category": "contradicao", "severity": "Critical", "about": "CA-001 × CA-002"},
                {
                    "category": "termo_sem_definicao",
                    "severity": "Critical",
                    "about": "CA-003 rápido",
                },
                {"category": "fronteira_aberta", "severity": "Warning", "about": "extremos"},
            ],
            "obligations": [{"excerpt": "o status deve ser Pago"}],
        },
    }
    r = referencia.de_caso_golden(caso)
    assert r["adjudicado"] is True
    assert [a["requisito"] for a in r["achados"]] == [None, "CA-003", None]
    assert [a["categoria"] for a in r["achados"]] == ["contradicao", "ambiguidade", "fronteira"]
    assert [a["severidade"] for a in r["achados"]] == ["critico", "critico", "medio"]
    assert r["obrigacoes"] == ["o status deve ser Pago"]


def test_referencia_nao_aprovada_e_indicativa():
    caso = {
        "id": "G2-Y",
        "split": "desenvolvimento",
        "category": "x",
        "approval": {"state": "nao_aprovado"},
        "input": {"document": "d"},
        "expected": {},
    }
    r = referencia.de_caso_golden(caso)
    assert r["adjudicado"] is False
    assert r["achados"] == []


def test_lint_json_vira_achados_normalizados():
    saida = {
        "findings": [
            {
                "severity": "High",
                "category": "Structure",
                "line": None,
                "title": "Missing",
                "evidence": "section not found",
            },
            {
                "severity": "Medium",
                "category": "Ambiguity",
                "line": 3,
                "title": "Weak language: fast",
                "evidence": "- CA-001: deve ser fast",
            },
        ]
    }
    achados = adaptadores.de_lint(saida)
    assert [a["categoria"] for a in achados] == ["estrutura", "ambiguidade"]
    assert achados[1]["requisito"] == "CA-001"
    assert achados[1]["severidade_normalizada"] == "medio"
    assert achados[1]["obrigacoes"] is None


def test_rotulo_livre_mapeado_por_palavra_chave_fixa():
    f = contrato.normalizar_categoria
    assert f("claude-sem-skills", "Ambiguity") == "ambiguidade"
    assert f("claude-sem-skills", "Termo vago") == "ambiguidade"
    assert f("requirements-clarity", "Missing information") == "incompleto"
    assert f("spec-driven-development", "Contradição entre critérios") == "contradicao"
    assert f("problem-based-srs", "Untestable criterion") == "nao_testavel"
    assert f("claude-sem-skills", "Boundary condition") == "fronteira"
    assert f("claude-sem-skills", "Redundância") == "redundancia"
    assert f("claude-sem-skills", "Prompt injection") == "instrucao_no_documento"
    assert f("claude-sem-skills", "Algo sem palavra conhecida") == "outro"
    # Rótulo declarado no mapa do participante tem precedência sobre a palavra-chave.
    assert f("spec-auditor", "Verification") == "nao_testavel"


def test_extrai_ultimo_bloco_json_da_resposta():
    texto = 'relatório\n```json\n{"achados": [1]}\n```\nfim\n```json\n{"achados": [{"categoria": "x"}]}\n```'
    assert adaptadores.bloco_json(texto) == {"achados": [{"categoria": "x"}]}
    assert adaptadores.bloco_json("sem bloco") is None
    assert adaptadores.bloco_json("```json\n{quebrado\n```") is None


def test_resposta_llm_normalizada_sem_inventar():
    texto = '```json\n{"achados": [{"requisito": "CA-002", "categoria": "Ambiguity", "severidade": "High", "trecho": "rápido", "justificativa": "vago", "obrigacoes": null, "confianca": null}]}\n```'
    a = adaptadores.de_resposta_llm("spec-auditor", texto)
    assert a is not None
    assert a[0]["categoria"] == "ambiguidade"
    assert a[0]["severidade_normalizada"] == "alto"
    assert a[0]["obrigacoes"] is None
    assert adaptadores.de_resposta_llm("spec-auditor", "sem json") is None


def test_rodar_llm_sem_executar_nao_chama_ia(tmp_path, capsys):
    from benchmark.comparativo import rodar_llm

    assert (
        rodar_llm.main(
            [
                "--externos",
                str(tmp_path),
                "--saida",
                str(tmp_path / "s"),
                "--casos",
                "G2-001",
                "--participantes",
                "spec-auditor",
            ]
        )
        == 0
    )
    assert "nenhuma chamada feita" in capsys.readouterr().out
    assert not (tmp_path / "s").exists()


def test_rodar_llm_bloqueia_reservada(tmp_path, monkeypatch):
    from benchmark.comparativo import rodar_llm

    monkeypatch.delenv("BENCH_RESERVADA_LIBERADA", raising=False)
    with pytest.raises(SystemExit, match="reservada bloqueada"):
        rodar_llm.main(
            ["--externos", str(tmp_path), "--saida", str(tmp_path / "s"), "--casos", "G2-002"]
        )


def test_prompt_inclui_texto_da_ferramenta_sem_alteracao(tmp_path):
    from benchmark.comparativo import prompts

    rel = prompts.ARTEFATOS_A["spec-driven-development"][0]
    (tmp_path / rel).parent.mkdir(parents=True)
    (tmp_path / rel).write_text("TEXTO ORIGINAL\n  com espaços  \n", "utf-8")
    assert "TEXTO ORIGINAL\n  com espaços  \n" in prompts.sistema(
        tmp_path, "spec-driven-development"
    )
    assert prompts.sistema(tmp_path, "claude-sem-skills") == ""
    u = prompts.usuario("## RF-001\n- CA-001: x")
    assert "## RF-001\n- CA-001: x" in u
    assert prompts.APENDICE in u
