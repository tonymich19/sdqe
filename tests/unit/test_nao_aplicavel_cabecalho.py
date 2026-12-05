"""DEF-GOLDEN-001: marcador de não aplicabilidade entre o ID e os dois-pontos (AC-220..222).

Critério excluído não é critério inexistente: continua reconhecido, com motivo e texto de
origem, fora do denominador e sem geração. A IA nunca marca não aplicabilidade.
"""

from __future__ import annotations

from sdqe.agents.spec_analyzer import analyze
from sdqe.agents.test_generator import validated_requirement
from sdqe.spec.parser import parse_text

DOC = (
    "# Spec\n\n## RF-001 — Reservas\n\n### Descrição\nRegra fictícia.\n\n"
    "### Critérios de aceite\n"
    "- CA-001: O pedido deve gerar nota fiscal.\n"
    "- CA-002 [não aplicável: o envio da nota por e-mail saiu do escopo em 2026-11]: "
    "A nota deve ser enviada por e-mail.\n"
)


def test_marcador_antes_dos_dois_pontos_reconhece_o_criterio() -> None:
    parsed = parse_text(DOC, "spec.md")
    ids = [c.id for _, c in parsed.document.all_criteria()]
    assert ids == ["CA-001", "CA-002"]
    assert not [i for i in parsed.issues if i.code == "CA_ID_FORA_DO_PADRAO"]
    (_, ca2) = next((r, c) for r, c in parsed.document.all_criteria() if c.id == "CA-002")
    # Origem textual preservada: o marcador continua no texto do critério.
    assert "[não aplicável: o envio da nota por e-mail saiu do escopo em 2026-11]" in ca2.text
    assert ca2.text.endswith("A nota deve ser enviada por e-mail.")


def test_criterio_excluido_fica_registrado_com_motivo_e_fora_da_geracao() -> None:
    parsed = parse_text(DOC, "spec.md")
    rep = analyze(parsed, None)
    assert rep.criteria_found == ["CA-001", "CA-002"]  # total de critérios preservado
    assert rep.not_applicable_criteria == ["CA-002"]
    ca2 = next(c for c in rep.criterion_decisions if c.criterion_id == "CA-002")
    assert ca2.decision == "nao_aplicavel"
    assert ca2.not_applicable_reason == "o envio da nota por e-mail saiu do escopo em 2026-11"
    assert "CA-002" not in rep.blocked_criteria  # excluído não é bloqueado
    req = validated_requirement(parsed.document.requirements[0], rep)
    assert req is not None
    assert [c.id for c in req.criteria] == ["CA-001"]  # nenhuma geração para CA-002


def test_colchete_que_nao_e_marcador_continua_fora_do_padrao() -> None:
    doc = DOC.replace("[não aplicável: o envio", "[rascunho: o envio")
    parsed = parse_text(doc, "spec.md")
    assert [c.id for _, c in parsed.document.all_criteria()] == ["CA-001"]
    assert any(i.code == "CA_ID_FORA_DO_PADRAO" for i in parsed.issues)


def test_marcador_sem_motivo_entre_id_e_dois_pontos_gera_aviso() -> None:
    doc = DOC.replace(
        "[não aplicável: o envio da nota por e-mail saiu do escopo em 2026-11]", "[cancelado]"
    )
    rep = analyze(parse_text(doc, "spec.md"), None)
    assert rep.criteria_found == ["CA-001", "CA-002"]
    assert any(a.code == "NAO_APLICAVEL_SEM_MOTIVO" for a in rep.alerts)
    assert "CA-002" not in rep.not_applicable_criteria  # sem motivo, segue no denominador
