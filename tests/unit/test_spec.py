"""RF01: leitura do formato aprovado e alertas estruturais e semânticos."""

from __future__ import annotations

from sdqe.agents.spec_analyzer import analyze
from sdqe.contracts import Severity
from sdqe.llm.claude_cli import LLMError
from sdqe.spec.parser import parse_text

MODELO = """# Exemplo

## RF-001 — Regra A

### Descrição
Descrição da regra A.

### Critérios de aceite
- CA-001: Ao fazer X, o resultado deve ser Y.
- CA-002: Ao fazer Z, o resultado deve ser W,
  continuando na linha seguinte.

## RNF-001 — Proteção de dados

### Descrição
Dados sensíveis protegidos.

### Critérios de aceite
- CA-003: Ao produzir um relatório de erro com credencial, o valor não aparece.
"""


def test_reconhece_requisitos_funcionais_nao_funcionais_e_criterios() -> None:
    res = parse_text(MODELO)
    doc = res.document
    assert [r.id for r in doc.requirements] == ["RF-001", "RNF-001"]
    assert doc.requirements[0].kind == "funcional"
    assert doc.requirements[1].kind == "nao_funcional"
    assert [c.id for _, c in doc.all_criteria()] == ["CA-001", "CA-002", "CA-003"]
    assert doc.requirements[0].criteria[1].text.endswith("continuando na linha seguinte.")
    assert doc.requirements[0].criteria[0].line == 9
    assert res.issues == ()


def test_documento_valido_sem_alertas_estruturais() -> None:
    rep = analyze(parse_text(MODELO), llm=None)
    assert rep.alerts == []
    assert rep.semantic_review == "nao_executada"
    assert rep.blocked_requirements == []


def test_ignora_blocos_de_codigo() -> None:
    text = "```md\n## RF-009 — dentro de bloco\n```\n" + MODELO
    assert "RF-009" not in [r.id for r in parse_text(text).document.requirements]


DEFEITOS = """## RF-001 — Sem critérios

### Descrição
Algo.

## RF-002

### Critérios de aceite
- CA-001: Ao fazer A, resultado B.
- Critério sem identificador

## RF-003 — Duplicado

### Descrição
x

### Critérios de aceite
- CA-001: Repetido.
- CA-002:

### Observações
nota

## RF-003 — Duplicado de novo

### Descrição
y

### Critérios de aceite
- CA-010: ok

## RF 4 — fora do padrão
"""


def _codes(rep, req=None):  # type: ignore[no-untyped-def]
    return {
        (a.code, a.severity.value)
        for a in rep.alerts
        if req is None or a.location.requirement_id == req
    }


def test_alertas_estruturais_com_localizacao_e_classificacao() -> None:
    rep = analyze(parse_text(DEFEITOS, "spec.md"), llm=None)
    assert ("REQ_SEM_CRITERIOS", "Critical") in _codes(rep, "RF-001")
    assert ("REQ_SEM_TITULO", "Warning") in _codes(rep, "RF-002")
    assert ("REQ_SEM_DESCRICAO", "Warning") in _codes(rep, "RF-002")
    assert ("CA_SEM_IDENTIFICADOR", "Warning") in _codes(rep, "RF-002")
    assert ("CA_ID_DUPLICADO", "Critical") in _codes(rep, "RF-003")
    assert ("CA_ID_DUPLICADO", "Critical") in _codes(rep, "RF-002")
    assert ("CA_VAZIO", "Critical") in _codes(rep, "RF-003")
    assert ("REQ_ID_DUPLICADO", "Critical") in _codes(rep, "RF-003")
    assert ("SECAO_DESCONHECIDA", "Info") in _codes(rep, "RF-003")
    assert ("REQ_ID_FORA_DO_PADRAO", "Warning") in _codes(rep)
    # RF01.3: toda alerta tem localização e classificação.
    for a in rep.alerts:
        assert a.location.line is not None
        assert a.severity in set(Severity)
    # Ordenação: Critical primeiro; IDs sequenciais.
    assert rep.alerts[0].severity is Severity.CRITICAL
    assert [a.id for a in rep.alerts] == [f"AL-{i:03d}" for i in range(1, len(rep.alerts) + 1)]
    assert set(rep.blocked_requirements) == {"RF-001", "RF-002", "RF-003"}


def test_documento_sem_requisitos_e_critical() -> None:
    rep = analyze(parse_text("# Nada aqui\n"), llm=None)
    assert [a.code for a in rep.alerts] == ["SEM_REQUISITOS"]


def test_revisao_semantica_deriva_severidade_e_descarta_ids_inexistentes(fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm(
        {
            "analise_semantica": {
                "criteria": [
                    {
                        "criterion_id": "CA-001",
                        "result_excerpt": "o resultado deve ser Y",
                        "undefined_terms": [{"term": "Y", "why": "Valor de Y não definido."}],
                        "contradicts": [],
                    },
                    {
                        "criterion_id": "CA-002",
                        "result_excerpt": "o resultado deve ser W",
                        "undefined_terms": [],
                        "contradicts": [],
                    },
                    {
                        "criterion_id": "CA-003",
                        "result_excerpt": "o valor não aparece",
                        "undefined_terms": [],
                        "contradicts": [],
                    },
                ],
                "findings": [
                    {
                        "category": "detalhe_em_aberto",
                        "requirement_id": "RNF-001",
                        "criterion_id": None,
                        "message": "'sensíveis' é vago.",
                    },
                    {
                        "category": "redacao",
                        "requirement_id": "RF-001",
                        "criterion_id": "CA-002",
                        "message": "Use Dado/Quando/Então.",
                    },
                    {
                        "category": "detalhe_em_aberto",
                        "requirement_id": "RF-999",
                        "criterion_id": None,
                        "message": "inventado",
                    },
                ],
            }
        }
    )
    rep = analyze(parse_text(MODELO), llm)
    sev = {(a.code, a.severity.value, a.location.criterion_id) for a in rep.alerts}
    assert ("TERMO_SEM_DEFINICAO", "Critical", "CA-001") in sev
    assert ("DETALHE_EM_ABERTO", "Warning", None) in sev
    assert ("REDACAO", "Info", "CA-002") in sev
    assert len(rep.alerts) == 3
    assert rep.errors[0].code == "alerta_semantico_descartado"
    # D08 redefinida em 04/12/2026: o Critical bloqueia só o critério afetado (CA-001);
    # Warning e Info não bloqueiam, e o CA-002 do mesmo requisito segue.
    assert rep.blocked_requirements == []
    assert rep.blocked_criteria == ["CA-001"]
    loc = next(a for a in rep.alerts if a.location.criterion_id == "CA-001").location
    assert loc.line == 9  # linha calculada pelo SDQE, não pelo modelo
    assert rep.semantic_review == "executada"


def test_falha_da_ia_preserva_alertas_estruturais(fake_llm) -> None:  # type: ignore[no-untyped-def]
    llm = fake_llm({"analise_semantica": LLMError("cli_tempo_esgotado", "sem resposta")})
    rep = analyze(parse_text(DEFEITOS), llm)
    assert rep.semantic_review == "falhou"
    assert rep.errors[0].code == "cli_tempo_esgotado"
    assert any(a.code == "REQ_SEM_CRITERIOS" for a in rep.alerts)


def test_bloco_de_codigo_na_descricao_segue_para_a_analise() -> None:
    text = (
        "## RF-001 — Algoritmo\n\n### Descrição\nPrimeira falha vence:\n\n"
        "```text\nif titulo vazio -> Rejeitado(TituloVazio)\n## RF-999 — não é requisito\n```\n\n"
        "### Critérios de aceite\n- CA-001: Título vazio é rejeitado.\n"
        "```\n- CA-002: dentro de bloco nos critérios, ignorado\n```\n"
    )
    res = parse_text(text)
    (req,) = res.document.requirements
    assert "if titulo vazio -> Rejeitado(TituloVazio)" in req.description
    assert "RF-999" in req.description
    assert [c.id for c in req.criteria] == ["CA-001"]
    assert not res.issues


def test_lacuna_semantica_sem_criterio_nao_bloqueia_os_criterios() -> None:
    from sdqe.agents.spec_analyzer import blocked_sets
    from sdqe.contracts import Alert, Location, Severity
    from sdqe.spec.parser import parse_text

    doc = parse_text(
        "## RF-001 — X\n\n### Descrição\nx\n\n### Critérios de aceite\n- CA-001: a\n- CA-002: b\n"
    ).document

    def alert(source: str, ca: str | None) -> Alert:
        return Alert(
            id="AL-1",
            severity=Severity.CRITICAL,
            code="C",
            message="m",
            location=Location(requirement_id="RF-001", criterion_id=ca),
            source=source,  # type: ignore[arg-type]
        )

    assert blocked_sets(doc, [alert("semantica", None)]) == ([], [])
    assert blocked_sets(doc, [alert("semantica", "CA-002")]) == ([], ["CA-002"])
    assert blocked_sets(doc, [alert("comparacao_prd", None)]) == (["RF-001"], ["CA-001", "CA-002"])


def test_prd_ignora_marcador_de_citacao() -> None:
    from sdqe.prd.parser import parse_prd

    prd = parse_prd("## RN-001 — X\n> **Nota.** O preço\n> não muda.\n", "p.md")
    assert prd.rules[0].text == "**Nota.** O preço\nnão muda."
    assert prd.rules[0].locate("O preço não muda.") == 2


def test_critical_semantico_so_vale_com_evidencia_conferida_no_texto(fake_llm) -> None:  # type: ignore[no-untyped-def]
    """[04/12, pedido do Tony] Regras verificáveis de gravidade. Cada critério recebe as
    mesmas três perguntas; o Critical sai das respostas por regra fixa e só vale com
    evidência conferida no texto. Sem evidência, aviso visível; nunca votação."""

    def chk(ca: str, result: str | None, terms: tuple[str, ...] = (), contra: tuple[str, ...] = ()):  # type: ignore[no-untyped-def]
        return {
            "criterion_id": ca,
            "result_excerpt": result,
            "undefined_terms": [{"term": t, "why": "w"} for t in terms],
            "contradicts": list(contra),
        }

    review = {
        "criteria": [
            chk("CA-001", "o resultado deve ser Y", terms=("Y", "legível")),  # "legível" não está
            chk("CA-002", None, contra=("CA-003", "CA-002")),  # sem resultado; conflito consigo
            # CA-003 não avaliado: aviso visível
        ],
        "findings": [
            {
                "category": "detalhe_em_aberto",
                "requirement_id": "RF-001",
                "criterion_id": "CA-001",
                "message": "código de erro não fixado",
            },
        ],
    }
    rep = analyze(parse_text(MODELO), fake_llm({"analise_semantica": review}))
    got = sorted((a.code, a.severity.value, a.location.criterion_id) for a in rep.alerts)
    assert got == [
        ("CONTRADICAO", "Critical", "CA-002"),
        ("DETALHE_EM_ABERTO", "Warning", "CA-001"),
        ("RESULTADO_AUSENTE", "Critical", "CA-002"),
        ("TERMO_SEM_DEFINICAO", "Critical", "CA-001"),
    ]
    codes = sorted(e.code for e in rep.errors)
    assert codes == [
        "alerta_semantico_descartado",
        "alerta_semantico_descartado",
        "criterio_sem_avaliacao",
    ]
    assert "CA-003" in next(e.message for e in rep.errors if e.code == "criterio_sem_avaliacao")
    assert rep.blocked_criteria == ["CA-001", "CA-002"]

    # Mesmas entradas, mesma avaliação: mesmos bloqueios (a regra é determinística).
    again = analyze(parse_text(MODELO), fake_llm({"analise_semantica": review}))
    assert again.blocked_criteria == rep.blocked_criteria
