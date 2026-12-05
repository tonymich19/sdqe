"""Motor determinístico: obrigações, dimensões e decisão (REQ-06..09, REQ-14, REQ-15).

A IA propõe a decomposição; o Python confere cada trecho, cada referência e cada valor do
resultado esperado, aplica os alertas conferidos às obrigações que eles atingem (HUM-010) e
decide. Na dúvida, vale a decisão mais conservadora (REQ-08.8, REQ-09.6). Sem decomposição, o
critério inteiro é uma obrigação implícita e a decisão é a mesma da 0.1.3 (REQ-06.6).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from typing import cast

from sdqe.contracts import (
    AcceptanceCriterion,
    Alert,
    CriterionDecision,
    Location,
    Obligation,
    ObligationDependency,
    ObligationEvidence,
    ObligationExample,
    Requirement,
    SemanticProblem,
    Severity,
    SpecDocument,
)
from sdqe.contracts.models import (
    BLOCKING_DEPENDENCIES,
    CriterionDecisionValue,
    DependencyKind,
    Feasibility,
    OperationalNeed,
    OperationalNeedKind,
    OperationalProfile,
    Testability,
)
from sdqe.contracts.spec import ExampleRow
from sdqe.intake.fontes import SourceRegistry
from sdqe.intake.normalizacao import lost_reference
from sdqe.semantica import texto
from sdqe.semantica.proposta import Decomposition, ObligationProposal

DECISION_RULES_VERSION = "0.2.0-m7.4"  # rodada 4: MUD-01..06 (HUM-016)

_SEVERITY_ORDER = {Severity.CRITICAL: 0, Severity.WARNING: 1, Severity.INFO: 2}
# Problemas do critério inteiro: a decomposição não pode ser usada como está.
_CRITERION_PROBLEMS = {
    "instancia_sem_distincao",
    "exemplo_sem_obrigacao",
    "trecho_nao_conferido",
    "condicao_partida",
    "obrigacao_sem_resultado",
    "parte_material_sem_obrigacao",
    "marcador_logico_perdido",
}
_BOUNDARY_CODES = {"FRONTEIRA_ABERTA"}
# RC-03: classe do termo de um Critical. Juízo de valor sem critério -> não existe resultado
# esperado definido (impossível); medida, limite ou prazo ausente -> depende de informação que
# ainda não está disponível (indeterminada). Listas genéricas, sem relação com nenhum projeto.
_VALUE_JUDGMENT = re.compile(
    r"\b(adequad\w*|adequate\w*|apropriad\w*|appropriate\w*|agrad[áa]ve\w*|pleasant\w*|"
    r"intuitiv\w*|amig[áa]ve\w*|friendly|f[áa]ci\w*|easy|easily|bonit\w*|beautiful\w*|"
    r"satisfat[óo]ri\w*|satisfactor\w*|razo[áa]ve\w*|reasonabl\w*|convenien\w*|"
    r"suave\w*|smooth\w*|leg[íi]ve\w*|readable|bo[ma]s?\s+experi[êe]ncia)\b",
    re.IGNORECASE,
)
_MISSING_MEASURE = re.compile(
    r"\b(rapid\w*|r[áa]pid\w*|quick\w*|fast\w*|lent[oa]s?|lentamente|slow\w*|"
    r"eficiente\w*|efficient\w*|tempo\s+h[áa]bil|timely|em\s+breve|prontamente|"
    r"oportunamente|imediatamente|instant[âa]ne\w*)\b",
    re.IGNORECASE,
)
_NO_RESULT_CODES = {"RESULTADO_AUSENTE"}
# RC-01: o que falta é detalhe de implementação, não informação para decidir o resultado.
_IMPLEMENTATION_DETAIL = re.compile(
    r"\b(seletor\w*|selector\w*|endpoint\w*|rota\w*|route\w*|url\w*|tabela\s+do\s+banco|"
    r"nome\s+da\s+tabela|tabela\s+de\s+banco|banco\s+de\s+dados|database|coluna\w*|"
    r"c[óo]digo\s+interno|implementa[çc]\w*|implementation|texto\s+(exato\s+)?da\s+mensagem|"
    r"mensagem\s+de\s+erro|texto\s+do\s+erro|error\s+(message|text)|id\s+do\s+elemento|"
    r"nome\s+do\s+campo\s+no\s+banco|schema\s+do\s+banco|classe\s+css|css|"
    r"sinaliz\w*|forma\s+de\s+consultar|como\s+consultar|meio\s+de\s+(consulta|observa\w*)|"
    r"corpo\s+da\s+resposta|formato\s+da\s+resposta|"
    r"c[óo]digo\s+(http|de\s+status|de\s+erro|de\s+retorno)|status\s+(http|code)|"
    r"http\s+(status|code)|logs?|evento\s+interno|eventos\s+internos)\b",
    re.IGNORECASE,
)


# MUD-03 (DV-08): categorias de detalhe técnico. Quando o trecho da obrigação (ou a condição)
# escreve a categoria com um valor literal (número, texto entre aspas, código), o detalhe é
# exigido pela spec e faz parte do resultado esperado.
_DETAIL_CATEGORIES: tuple[tuple[re.Pattern[str], re.Pattern[str]], ...] = (
    (
        re.compile(r"\b(http|status|c[óo]digo\w*|code)\b", re.IGNORECASE),
        re.compile(r"\b(http|status|c[óo]digo\w*|code|respond\w*|retorn\w*)\b", re.IGNORECASE),
    ),
    (
        re.compile(r"\b(mensage\w*|message\w*|texto|text|aviso)\b", re.IGNORECASE),
        re.compile(r"\b(mensage\w*|message\w*|texto|text|aviso\w*|alerta\w*)\b", re.IGNORECASE),
    ),
    (
        re.compile(r"\b(logs?|eventos?|events?)\b", re.IGNORECASE),
        re.compile(r"\b(logs?|evento\w*|event\w*|auditori\w*)\b", re.IGNORECASE),
    ),
    (
        re.compile(r"\b(endpoint\w*|rota\w*|route\w*|url\w*)\b", re.IGNORECASE),
        re.compile(r"\b(endpoint\w*|rota\w*|route\w*|url\w*)\b", re.IGNORECASE),
    ),
)


def _demanded_literals(item: str, ob: Obligation) -> list[str]:
    """Literais que a spec escreve para a categoria de detalhe citada em ``item`` (MUD-03)."""
    text = " ".join(t for t in (ob.condition_excerpt, ob.excerpt) if t)
    # sigla só de letras ("API", "CPF") nomeia algo; não é valor exigido
    lits = [x for x in texto.literals(text) if not (x.isalpha() and x.isupper())]
    if not lits:
        return []
    for item_rx, text_rx in _DETAIL_CATEGORIES:
        if item_rx.search(item) and text_rx.search(text):
            return lits
    return []


def critical_testability(alert: Alert, current: Testability) -> Testability:
    """Testabilidade de uma obrigação atingida por Critical, pela taxonomia (RC-03)."""
    if alert.code in _NO_RESULT_CODES:
        return "impossivel"
    term = alert.term or ""
    if _VALUE_JUDGMENT.search(term):
        return "impossivel"
    if _MISSING_MEASURE.search(term):
        return "indeterminada"
    return current if current in {"impossivel", "indeterminada"} else "indeterminada"


def _vague_qualifier(term: str) -> bool:
    return bool(_VALUE_JUDGMENT.search(term) or _MISSING_MEASURE.search(term))


# RC-06: referência a outro critério escrita no texto; remissão ("ver CA-001") é informativa.
_CRITERION_REF = re.compile(r"\bCA-\d+\b")
_REMISSION = re.compile(r"(?:\bver|\bveja|\bvide|\bcf\.|\bconsulte|\bsee)\s*$", re.IGNORECASE)
_SEMANTIC_SPEC_ID = "spec"


def obligation_id(criterion_id: str, excerpt: str, instance: str | None = None) -> str:
    """ID estável: hash do trecho normalizado; ``instance`` distingue instâncias do mesmo
    trecho (linha de Examples ou conteúdo), sem mudar o ID de quem não colide."""
    key = texto.norm(excerpt).rstrip(".;:,").casefold()
    if instance is not None:
        key += "\x1f" + instance
    return f"OB-{criterion_id}-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:8]}"


def not_applicable_marks(doc: SpecDocument) -> dict[str, str | None]:
    """Critérios que a própria spec marca como não aplicáveis (motivo ou None)."""
    out: dict[str, str | None] = {}
    for _, c in doc.all_criteria():
        marked, reason = texto.not_applicable_mark(c.text)
        if marked:
            out[c.id] = reason
    return out


def not_applicable_alerts(doc: SpecDocument) -> list[Alert]:
    """Marcação de não aplicável sem motivo: Warning, e o critério segue no denominador."""
    out: list[Alert] = []
    marks = not_applicable_marks(doc)
    for req, crit in doc.all_criteria():
        if crit.id in marks and marks[crit.id] is None:
            out.append(
                Alert(
                    id="",
                    severity=Severity.WARNING,
                    code="NAO_APLICAVEL_SEM_MOTIVO",
                    message=f"{crit.id} está marcado como não aplicável sem motivo; continua "
                    "no denominador. Escreva o motivo: [não aplicável: motivo].",
                    location=Location(line=crit.line, requirement_id=req.id, criterion_id=crit.id),
                    source="estrutural",
                )
            )
    return out


@dataclass
class Decisions:
    obligations: list[Obligation]
    criteria: list[CriterionDecision]
    problems: list[SemanticProblem]
    alerts: list[Alert] = field(default_factory=list)
    rules_version: str = DECISION_RULES_VERSION

    def criterion(self, criterion_id: str) -> CriterionDecision:
        return next(c for c in self.criteria if c.criterion_id == criterion_id)

    def obligations_of(self, criterion_id: str) -> list[Obligation]:
        return [o for o in self.obligations if o.criterion_id == criterion_id]

    def released_obligations(self, criterion_id: str) -> list[str]:
        if self.criterion(criterion_id).decision not in {"liberado", "liberado_parcialmente"}:
            return []
        return [o.id for o in self.obligations_of(criterion_id) if o.decision == "liberado"]

    def _with(self, decision: str) -> list[str]:
        return sorted(c.criterion_id for c in self.criteria if c.decision == decision)

    @property
    def blocked(self) -> list[str]:
        return self._with("bloqueado")

    @property
    def pending(self) -> list[str]:
        return self._with("pendente_revisao")

    @property
    def partially_released(self) -> list[str]:
        return self._with("liberado_parcialmente")

    @property
    def not_applicable(self) -> list[str]:
        return self._with("nao_aplicavel")


@dataclass
class _Draft:
    """Obrigação em construção (mutável até a decisão final)."""

    ob: Obligation
    proposal: ObligationProposal | None
    span: texto.Span
    qualifier: bool = False  # qualificador vago retido (RC-02): não é estado de que outro dependa


@dataclass
class _Ctx:
    doc: SpecDocument
    registry: SourceRegistry | None
    semantic_ran: bool
    corpus: str
    problems: list[SemanticProblem] = field(default_factory=list)

    def problem(self, code: str, cid: str, message: str, oid: str | None = None) -> None:
        self.problems.append(
            SemanticProblem(code=code, criterion_id=cid, obligation_id=oid, message=message)
        )


def _spec_corpus(doc: SpecDocument) -> str:
    parts: list[str] = []
    for r in doc.requirements:
        parts += [r.title, r.description, *(c.text for c in r.criteria)]
    return "\n".join(parts)


def _clarifying_corpus(ctx: _Ctx) -> str:
    """Spec + fontes com autoridade para esclarecer (HUM-012): onde um valor pode estar."""
    parts = [ctx.corpus]
    if ctx.registry is not None:
        for src in ctx.registry.sources:
            if src.id != _SEMANTIC_SPEC_ID and ctx.registry.can_clarify(src.id):
                parts.append(ctx.registry.read(src.id))
    return "\n".join(parts)


# ---------------------------------------------------------------- decomposição (REQ-06)


def _new_obligation(
    req: Requirement,
    crit: AcceptanceCriterion,
    ct: texto.CriterionText,
    excerpt: str,
    *,
    implicit: bool,
    proposal: ObligationProposal | None,
) -> Obligation:
    p = proposal
    return Obligation(
        id=obligation_id(crit.id, excerpt),
        criterion_id=crit.id,
        requirement_id=req.id,
        excerpt=excerpt,
        condition_excerpt=None if implicit else ct.condition_text,
        line=crit.line,
        implicit=implicit,
        precondition=p.precondition if p else None,
        action=p.action if p else None,
        expected_result=p.expected_result if p else None,
        observation=list(p.observation) if p else [],
        constraints=list(p.constraints) if p else [],
        missing_info=list(p.missing_info) if p else [],
        depends_on=[
            ObligationDependency(criterion_id=d.criterion_id, kind=d.kind)
            for d in (p.depends_on if p else [])
        ],
        testability=p.testability if p else "indeterminada",
        decision="liberado",
        feasibility=p.feasibility if p else "nao_determinada",
        condition_kind=texto.condition_kind(crit.text),
    )


_WORST: tuple[Testability, ...] = ("impossivel", "indeterminada", "parcial", "total")


def _atomic_merge(
    ctx: _Ctx,
    req: Requirement,
    crit: AcceptanceCriterion,
    ct: texto.CriterionText,
    drafts: list[_Draft],
    located: list[tuple[texto.Span, ObligationProposal]],
) -> _Draft | None:
    """Propriedade atômica (G2-039): os efeitos formam uma obrigação só.

    Quando o critério diz que os efeitos acontecem juntos ou nenhum acontece, a divisão
    proposta é desfeita e a obrigação vai até o fim do marcador. Testabilidade: a pior das
    partes. Sem marcador, nada muda.
    """
    text = crit.text
    marker = texto.atomic_span(text)
    if marker is None:
        return None
    # Vale todo trecho proposto e localizado, mesmo o recusado por não ter verbo próprio
    # ("debitar a conta de origem"): ele é parte da propriedade, não obrigação solta.
    start = min(sp[0] for sp, _ in located)
    end = max(*(sp[1] for sp, _ in located), marker[1])
    if len(drafts) == 1 and len(located) == 1 and drafts[0].span[1] >= marker[1]:
        _reason(drafts[0].ob, "propriedade_atomica")
        return None
    excerpt = text[start:end].rstrip(" .;,")
    props = [p for _, p in located]
    worst = min((p.testability for p in props), key=_WORST.index, default="indeterminada")
    base = props[0] if props else None
    merged = (
        base.model_copy(
            update={
                "excerpt": excerpt,
                "testability": worst,
                "missing_info": [m for p in props for m in p.missing_info],
            }
        )
        if base
        else None
    )
    ob = _new_obligation(req, crit, ct, excerpt, implicit=False, proposal=merged)
    _reason(ob, "propriedade_atomica")
    if len(located) > 1:
        ctx.problem(
            "atomicidade_partida",
            crit.id,
            f"O critério exige os efeitos juntos ({text[marker[0] : marker[1]]!r}); a divisão "
            "em obrigações independentes foi desfeita.",
            ob.id,
        )
    return _Draft(ob, merged, (start, end))


# ---------------------------------------------------------------- instâncias (DEF-GHK-001)


def _content_key(p: ObligationProposal | None) -> tuple[str, ...]:
    if p is None:
        return ("",)
    parts = [p.precondition or "", p.action or "", p.expected_result or "", *sorted(p.constraints)]
    return (*(texto.norm(x).rstrip(".;:,").casefold() for x in parts), p.testability)


def _row_of(crit: AcceptanceCriterion, p: ObligationProposal | None) -> ExampleRow | None:
    """Linha de Examples descrita pela proposta: os valores dos parâmetros do passo aparecem
    nos campos da proposta. Empate entre linhas com valores diferentes = sem linha."""
    if p is None or not crit.examples:
        return None
    used = set(re.findall(r"<([^<>\s]+)>", crit.text))
    blob = " ".join(
        [p.precondition or "", p.action or "", p.expected_result or "", *p.constraints]
    ).casefold()

    def has(v: str) -> bool:
        return bool(v) and re.search(rf"(?<!\w){re.escape(v.casefold())}(?!\w)", blob) is not None

    scored: list[tuple[int, ExampleRow]] = []
    for row in crit.examples:
        keys = [k for k in row.values if k in used]
        if keys and all(has(row.values[k]) for k in keys):
            scored.append((sum(has(v) for v in row.values.values()), row))
    if not scored:
        return None
    best = max(n for n, _ in scored)
    top = [r for n, r in scored if n == best]
    return top[0] if len({tuple(sorted(r.values.items())) for r in top}) == 1 else None


def _instances(ctx: _Ctx, crit: AcceptanceCriterion, drafts: list[_Draft]) -> list[_Draft]:
    """Obrigações com o mesmo trecho literal (DEF-GHK-001).

    Conteúdo igual: comprovadamente equivalentes, ficam uma só (registro
    ``obrigacao_duplicada``). Conteúdo diferente: cada uma é instância, com ID próprio; a linha
    de Examples entra no ID e na obrigação quando a proposta a descreve. Sem linha que as
    distinga, o critério fica pendente (``instancia_sem_distincao``). Em modo de instâncias,
    linha de Examples sem obrigação também deixa pendente.
    """
    groups: dict[str, list[_Draft]] = {}
    for d in drafts:
        groups.setdefault(d.ob.id, []).append(d)
    out: list[_Draft] = []
    for oid, group in groups.items():
        if len(group) == 1:
            out.append(group[0])
            continue
        unique: dict[tuple[str, ...], _Draft] = {}
        for d in group:
            key = _content_key(d.proposal)
            if key in unique:
                ctx.problem(
                    "obrigacao_duplicada",
                    crit.id,
                    f"Obrigação repetida com o mesmo trecho e o mesmo conteúdo: "
                    f"{d.ob.excerpt!r} (mantida uma, {oid}).",
                    oid,
                )
            else:
                unique[key] = d
        kept = list(unique.values())
        rows = {id(d): _row_of(crit, d.proposal) for d in kept}
        if len(kept) == 1 and rows[id(kept[0])] is None:
            out.append(kept[0])
            continue
        if all(rows[id(d)] is not None for d in kept) and len(
            {r.line for r in rows.values() if r}
        ) == len(kept):
            for d in kept:
                row = rows[id(d)]
                if row is None:  # pragma: no cover - garantido pelo all() acima
                    continue
                d.ob.example = ObligationExample(line=row.line, values=dict(row.values))
                d.ob.id = obligation_id(crit.id, d.ob.excerpt, f"L{row.line}")
                _reason(d.ob, "instancia_de_exemplo")
            out += kept
            seen = {tuple(sorted(r.values.items())) for r in rows.values() if r}
            for row in crit.examples:
                vals = tuple(sorted(row.values.items()))
                if vals in seen and not any(r and r.line == row.line for r in rows.values()):
                    ctx.problem(
                        "exemplo_repetido",
                        crit.id,
                        f"Linha {row.line} de Examples repete os valores de outra linha; "
                        "coberta pela mesma instância.",
                    )
                elif vals not in seen:
                    ctx.problem(
                        "exemplo_sem_obrigacao",
                        crit.id,
                        f"Linha {row.line} de Examples sem obrigação: {dict(row.values)}.",
                    )
            continue
        for d in kept:
            d.ob.id = obligation_id(crit.id, d.ob.excerpt, "|".join(_content_key(d.proposal)))
            _reason(d.ob, "instancia_sem_distincao")
        ctx.problem(
            "instancia_sem_distincao",
            crit.id,
            f"{len(kept)} obrigações com o mesmo trecho {kept[0].ob.excerpt!r} e conteúdos "
            "diferentes, sem linha de Examples que as distinga; uma pessoa confirma.",
        )
        out += kept
    return out


def _unique_ids(crit: AcceptanceCriterion, drafts: list[_Draft]) -> list[_Draft]:
    """Identidade única sempre: nunca dois registros com o mesmo ID (DEF-GHK-001)."""
    taken: set[str] = set()
    for d in drafts:
        n = 1
        base = d.ob.id
        while d.ob.id in taken:
            n += 1
            d.ob.id = obligation_id(crit.id, d.ob.excerpt, f"{base}#{n}")
        taken.add(d.ob.id)
    return drafts


def _decompose(
    ctx: _Ctx, req: Requirement, crit: AcceptanceCriterion, dec: Decomposition | None
) -> tuple[list[_Draft], list[str]]:
    text = crit.text
    ct = texto.read_criterion(text)
    whole = (0, len(text))
    if dec is None or (not dec.obligations and not dec.unresolved):
        implicit = dec is None or not dec.inseparable
        ob = _new_obligation(req, crit, ct, text, implicit=implicit, proposal=None)
        return [_Draft(ob, None, whole)], []
    drafts: list[_Draft] = []
    located: list[tuple[texto.Span, ObligationProposal]] = []
    covered: list[texto.Span] = []
    for p in dec.obligations:
        span = texto.locate(text, p.excerpt)
        if span is None:
            ctx.problem(
                "trecho_nao_conferido",
                crit.id,
                f"Obrigação descartada: o trecho {p.excerpt!r} não está no critério.",
            )
            continue
        excerpt = text[span[0] : span[1]]
        located.append((span, p))
        oid = obligation_id(crit.id, excerpt)
        if ct.condition and ct.condition[0] <= span[0] and span[1] <= ct.condition[1]:
            ctx.problem(
                "condicao_partida",
                crit.id,
                f"O trecho {excerpt!r} é parte da condição comum do critério; condições "
                "conjuntas não viram obrigações separadas.",
                oid,
            )
            continue
        if not any(span[0] <= a < span[1] for a in ct.anchors) and not texto.coordinated_verb(
            text, span[0], span[1]
        ):
            ctx.problem(
                "obrigacao_sem_resultado",
                crit.id,
                f"O trecho {excerpt!r} não tem resultado verificável próprio; exceções e "
                "alternativas ficam junto do resultado a que se referem.",
                oid,
            )
            continue
        ob = _new_obligation(req, crit, ct, excerpt, implicit=False, proposal=p)
        drafts.append(_Draft(ob, p, span))
        covered.append(span)
    if located and (atomic := _atomic_merge(ctx, req, crit, ct, drafts, located)):
        drafts = [atomic]
        covered.append(atomic.span)
    drafts = _unique_ids(crit, _instances(ctx, crit, drafts))
    unresolved: list[str] = []
    for u in dec.unresolved:
        span = texto.locate(text, u)
        if span is None:
            ctx.problem(
                "trecho_nao_conferido", crit.id, f"Parte não resolvida {u!r} não está no critério."
            )
            continue
        if any(d.span[0] <= span[0] and span[1] <= d.span[1] for d in drafts):
            continue  # repete uma obrigação já proposta: nada fica sem dono
        unresolved.append(text[span[0] : span[1]])
        covered.append(span)

    def inside(pos: int) -> bool:
        return any(a <= pos < b for a, b in covered)

    # A decomposição proposta precisa cobrir o critério, mesmo quando tudo foi descartado.
    orphan = [a for a in ct.anchors if not inside(a)]
    if orphan:
        ctx.problem(
            "parte_material_sem_obrigacao",
            crit.id,
            "Parte do critério sem obrigação: "
            + "; ".join(repr(text[a : a + 40].strip()) for a in orphan),
        )
    lost = sorted({m for pos, m in ct.markers if not inside(pos)})
    if lost:
        ctx.problem(
            "marcador_logico_perdido",
            crit.id,
            "Marcadores lógicos do critério fora das obrigações: " + ", ".join(lost),
        )
    if not drafts:
        # Nada sobrou: o critério inteiro fica como obrigação implícita. Sem decomposição
        # resolvida, a testabilidade não é presumida (OBS-G2-RF-01).
        ob = _new_obligation(req, crit, ct, text, implicit=True, proposal=None)
        if unresolved:
            _reason(ob, "sem_decomposicao_resolvida")
        drafts.append(_Draft(ob, None, whole))
    return drafts, unresolved


# ---------------------------------------------------------------- validação (REQ-08)


def _check_proposal(ctx: _Ctx, d: _Draft, clarifying: str) -> None:
    p, ob = d.proposal, d.ob
    if p is None:
        return
    evidence: list[ObligationEvidence] = []
    for e in p.evidence:
        line = _evidence_line(ctx, e.source_id, e.excerpt)
        if line is False:
            _pending(ctx, d, "referencia_fabricada", f"Evidência não conferida em {e.source_id}.")
        else:
            evidence.append(
                ObligationEvidence(
                    source_id=e.source_id,
                    excerpt=e.excerpt,
                    line=None if isinstance(line, bool) else line,
                )
            )
    ob.evidence = evidence
    known = {c.id for _, c in ctx.doc.all_criteria()}
    for dep in p.depends_on:
        if dep.criterion_id not in known:
            _pending(
                ctx,
                d,
                "referencia_fabricada",
                f"Dependência de critério inexistente: {dep.criterion_id}.",
            )
    if p.expected_result:
        missing = [
            lit
            for lit in texto.literals(p.expected_result)
            if not texto.literal_in(lit, clarifying)
        ]
        if missing:
            _pending(
                ctx,
                d,
                "resultado_inventado",
                "Resultado esperado com valores que nenhuma fonte autorizada escreve: "
                + ", ".join(missing),
            )
    detail = [m for m in ob.missing_info if _IMPLEMENTATION_DETAIL.search(m)]
    demanded = [m for m in detail if _demanded_literals(m, ob)]
    for m in demanded:
        # MUD-03 (DV-08): a spec escreve o detalhe (código, mensagem, rota, evento): ele é
        # resultado esperado, não detalhe de implementação. Só deixa de faltar se o
        # resultado esperado proposto o contiver.
        detail.remove(m)
        result = p.expected_result or ""
        if all(texto.literal_in(lit, result) for lit in _demanded_literals(m, ob)):
            ob.missing_info = [x for x in ob.missing_info if x != m]
            _reason(ob, "detalhe_exigido_no_resultado")
        else:
            _reason(ob, "detalhe_exigido_pela_spec")
    if demanded and not ob.missing_info and ob.testability == "parcial":
        ob.testability = "total"
    if detail:
        # RC-01: falta de seletor, rota, tabela, código interno ou texto de erro não reduz a
        # testabilidade semântica; vira observação para quem escreve o teste.
        ob.missing_info = [m for m in ob.missing_info if m not in detail]
        ob.observation += [f"detalhe de implementação em aberto: {m}" for m in detail]
        _reason(ob, "detalhe_de_implementacao_nao_reduz")
        if not ob.missing_info and ob.testability == "parcial":
            ob.testability = "total"
    if ob.missing_info and ob.testability == "total":
        ob.testability = "parcial"
        _reason(ob, "classificacao_incoerente")
        ctx.problem(
            "classificacao_incoerente",
            ob.criterion_id,
            "Testabilidade 'total' com informação ausente declarada: considerada 'parcial'.",
            ob.id,
        )


def _evidence_line(ctx: _Ctx, source_id: str, excerpt: str) -> int | bool:
    """Linha da evidência, True se conferida sem linha, False se não conferida."""
    if ctx.registry is not None and ctx.registry.get(source_id) is not None:
        line = ctx.registry.find_excerpt(source_id, excerpt)
        return line if line is not None else False
    if source_id == _SEMANTIC_SPEC_ID:
        return texto.locate(ctx.corpus, excerpt) is not None
    return False


def _reason(ob: Obligation, code: str) -> None:
    if code not in ob.reasons:
        ob.reasons.append(code)


def _pending(ctx: _Ctx, d: _Draft, code: str, message: str) -> None:
    if d.ob.decision != "bloqueado":
        d.ob.decision = "pendente_revisao"
    _reason(d.ob, code)
    ctx.problem(code, d.ob.criterion_id, message, d.ob.id)


# ---------------------------------------------------------------- alertas (HUM-010)


def _hits(alert: Alert, drafts: list[_Draft], ct: texto.CriterionText) -> list[_Draft]:
    """Obrigações atingidas: o termo localiza; sem termo, na condição ou fora, todas."""
    if alert.code == "CONTRADICAO" or not alert.term:
        return drafts
    term = alert.term.casefold()
    cond = ct.condition_text
    if cond is not None and term in cond.casefold():
        return drafts
    hit = [d for d in drafts if term in d.ob.excerpt.casefold()]
    return hit or drafts


def _retained_qualifier(
    alert: Alert, drafts: list[_Draft], ct: texto.CriterionText
) -> texto.Span | None:
    """RC-02: qualificador vago que a decomposição deixou fora de todos os trechos.

    Só vale para Critical com termo de juízo de valor ou de medida ausente, escrito no
    resultado (fora da condição comum), quando há obrigações propostas que não o contêm. Aí o
    qualificador vira obrigação própria, bloqueada; o resto mantém a testabilidade (MUD-04).
    Qualquer outro termo (valor, referência, regra) continua atingindo todas as obrigações.
    """
    if alert.severity is not Severity.CRITICAL or alert.code == "CONTRADICAO" or not alert.term:
        return None
    if not _vague_qualifier(alert.term) or any(d.proposal is None for d in drafts):
        return None
    if any(alert.term.casefold() in d.ob.excerpt.casefold() for d in drafts):
        return None
    span = texto.locate(ct.text, alert.term)
    if span is None or (ct.condition and span[0] < ct.condition[1]):
        return None
    return span


def _block(ob: Obligation, alert: Alert, d: _Draft) -> None:
    ob.decision = "bloqueado"
    _reason(ob, "critical_atinge_obrigacao")
    if alert.code == "CONTRADICAO":
        return  # RC-04: cada lado é claro; a contradição bloqueia, não muda a testabilidade
    if ob.testability in {"total", "parcial"} and d.proposal is not None:
        _reason(ob, "classificacao_incoerente")
    if ob.testability not in {"total", "parcial", "impossivel", "indeterminada"}:
        return
    new = critical_testability(alert, ob.testability)
    if "testabilidade_pela_taxonomia" in ob.reasons and "impossivel" in (new, ob.testability):
        new = "impossivel"  # vários Critical: o que não tem resultado definido prevalece
    ob.testability = new
    _reason(ob, "testabilidade_pela_taxonomia")


def _apply_alerts(
    drafts: list[_Draft],
    alerts: Sequence[Alert],
    ct: texto.CriterionText,
    make: Callable[[str], Obligation],
) -> None:
    for a in alerts:
        span = _retained_qualifier(a, drafts, ct)
        if span is not None:
            ob = make(ct.text[span[0] : span[1]])
            ob.testability = critical_testability(a, "indeterminada")
            _reason(ob, "qualificador_retido")
            for d in drafts:
                # MUD-04 (DV-01): o qualificador retido é obrigação própria e bloqueada; não
                # rebaixa as obrigações independentes (o critério segue parcial pela agregação).
                _reason(d.ob, "qualificador_retido")
            drafts.append(_Draft(ob, None, span, qualifier=True))
            targets = [drafts[-1]]
        else:
            targets = _hits(a, [d for d in drafts if not d.qualifier], ct)
        for d in targets:
            ob = d.ob
            if ob.severity is None or _SEVERITY_ORDER[a.severity] < _SEVERITY_ORDER[ob.severity]:
                ob.severity = a.severity
            if a.id and a.id not in ob.alert_ids:
                ob.alert_ids.append(a.id)
            if a.severity is Severity.CRITICAL:
                _block(ob, a, d)
            elif a.code in _BOUNDARY_CODES and ob.implicit and ob.testability != "indeterminada":
                ob.testability = "parcial"


def _implicit_testability(d: _Draft, semantic_ran: bool) -> None:
    if d.proposal is None:
        resolved = semantic_ran and "sem_decomposicao_resolvida" not in d.ob.reasons
        d.ob.testability = "total" if resolved else "indeterminada"


def _absorb_unresolved(drafts: list[_Draft], unresolved: list[str], text: str) -> list[str]:
    """OBS-G2-RF-01: parte não resolvida dentro de obrigação implícita bloqueada por Critical.

    A obrigação implícita segue as regras da explícita: com ausência comprovada (Critical
    conferido que a atinge), ela é bloqueada e a parte não resolvida passa a ser dela
    (registrado em ``reasons``). Sem isso, a parte continua pendente de revisão.
    """
    left: list[str] = []
    for u in unresolved:
        span = texto.locate(text, u)
        owner = next(
            (
                d
                for d in drafts
                if span is not None
                and d.ob.implicit
                and d.ob.decision == "bloqueado"
                and "critical_atinge_obrigacao" in d.ob.reasons
                and d.span[0] <= span[0]
                and span[1] <= d.span[1]
            ),
            None,
        )
        if owner is None:
            left.append(u)
        else:
            _reason(owner.ob, "parte_nao_resolvida_bloqueada")
    return left


def _proposal_without_finding(ctx: _Ctx, d: _Draft) -> None:
    ob = d.ob
    if d.proposal is None or ob.decision != "liberado":
        return
    if ob.testability in {"impossivel", "indeterminada"}:
        _pending(
            ctx,
            d,
            "classificacao_incoerente",
            f"Testabilidade '{ob.testability}' sem achado conferido que a explique.",
        )


# ---------------------------------------------------------------- assíncrono (REQ-15)


def _operational(ctx: _Ctx, d: _Draft, crit: AcceptanceCriterion, req: Requirement) -> None:
    """Necessidades operacionais da obrigação (REQ-23), separadas da testabilidade.

    Léxico fixo sobre a condição comum e o trecho; a proposta da IA só entra com trecho
    conferido no critério. Disponibilidade, execução manual e automação ficam
    ``nao_determinada``: o SDQE não inventa capacidade do ambiente.
    """
    ob = d.ob
    seen: set[tuple[str, str]] = set()
    needs: list[OperationalNeed] = []
    for part in (ob.condition_excerpt or "", ob.excerpt):
        for kind, excerpt in texto.operational_needs(part):
            if (kind, excerpt.casefold()) not in seen:
                seen.add((kind, excerpt.casefold()))
                needs.append(
                    OperationalNeed(
                        kind=cast("OperationalNeedKind", kind), excerpt=excerpt, origin="regra"
                    )
                )
    for n in d.proposal.operational_needs if d.proposal else ():
        span = texto.locate(crit.text, n.excerpt)
        if span is None and (ctx_span := texto.locate(req.description, n.excerpt)):
            # Contexto do mesmo requisito (ex.: Background do Gherkin), escrito pela pessoa.
            excerpt = req.description[ctx_span[0] : ctx_span[1]]
            if (n.kind, excerpt.casefold()) not in seen:
                seen.add((n.kind, excerpt.casefold()))
                needs.append(OperationalNeed(kind=n.kind, excerpt=excerpt, origin="ia"))
            continue
        if span is None:
            ctx.problem(
                "trecho_nao_conferido",
                crit.id,
                f"Necessidade operacional {n.kind} citada com trecho que não está no critério: "
                f"{n.excerpt!r}.",
                ob.id,
            )
            continue
        excerpt = crit.text[span[0] : span[1]]
        if not any(x.kind == n.kind for x in needs) and (n.kind, excerpt.casefold()) not in seen:
            seen.add((n.kind, excerpt.casefold()))
            needs.append(OperationalNeed(kind=n.kind, excerpt=excerpt, origin="ia"))
    if needs:
        ob.operational = OperationalProfile(needs=needs)


def _check_async(ctx: _Ctx, d: _Draft, crit: AcceptanceCriterion, req: Requirement) -> None:
    ob, p = d.ob, d.proposal
    spec_text = f"{req.description}\n{crit.text}"
    declared = p.asynchronous if p else None
    if declared is not None:
        parts = {
            "o gatilho": declared.trigger,
            "a condição de conclusão": declared.completion,
            "a janela de tempo": declared.window,
        }
        missing = [
            name
            for name, value in parts.items()
            if not value or texto.locate(spec_text, value) is None
        ]
    elif texto.is_asynchronous(ob.excerpt):
        missing = (
            [] if texto.has_window(ob.excerpt) else ["a janela de tempo", "a condição de conclusão"]
        )
    else:
        return
    if missing:
        # RC-05: a testabilidade semântica não muda e o cenário lógico pode ser gerado; o que
        # fica sem resposta é a viabilidade da execução automatizada (janela, gatilho).
        ob.feasibility = "nao_determinada"
        _reason(ob, "assincrono_incompleto")
        ctx.problem(
            "assincrono_incompleto",
            ob.criterion_id,
            "Processo assíncrono: a spec não escreve "
            + " nem ".join(missing)
            + ". O cenário lógico pode ser gerado; a execução automatizada fica condicionada ao "
            "ambiente. O SDQE não inventa prazo, tolerância, espera nem gatilho.",
            ob.id,
        )


# ---------------------------------------------------------------- fontes em conflito (REQ-05)


def _check_conflicts(ctx: _Ctx, drafts: list[_Draft], dec: Decomposition | None) -> None:
    """Conflito conferido com fonte declarada: pendente para pessoa; a spec não muda."""
    for c in dec.conflicts if dec else ():
        verified = (
            ctx.registry is not None
            and ctx.registry.get(c.source_id) is not None
            and ctx.registry.find_excerpt(c.source_id, c.excerpt) is not None
        )
        for d in drafts:
            if verified:
                _pending(
                    ctx,
                    d,
                    "conflito_entre_fontes",
                    f"A fonte {c.source_id} diz {c.excerpt!r}, em conflito com o critério: "
                    f"{c.explanation} A spec continua valendo até uma pessoa decidir.",
                )
            else:
                _pending(
                    ctx,
                    d,
                    "referencia_fabricada",
                    f"Conflito citado em {c.source_id} não conferido na fonte: {c.excerpt!r}.",
                )


# ---------------------------------------------------------------- dependências escritas (RC-06)


_EXECUTION = re.compile(
    r"\b(execu[çc][ãa]o|executad[oa]s?|executar|rodad[oa]|processamento|run|executed)\b",
    re.IGNORECASE,
)


def _textual_kind(text: str, pos: int, ct: texto.CriterionText) -> DependencyKind:
    """Tipo da referência escrita pela posição (DV-13), sem IA.

    Remissão ("ver CA-001") é documental. Na condição comum, é precondição (o estado do outro
    critério é alcançado antes) ou execução (a condição pede que ele tenha sido executado).
    No resultado, é dependência do resultado esperado.
    """
    if _REMISSION.search(text[:pos].rstrip("( ")):
        return "documental"
    if ct.condition is not None and ct.condition[0] <= pos < ct.condition[1]:
        cond = text[ct.condition[0] : ct.condition[1]]
        return "execucao" if _EXECUTION.search(cond) else "precondicao"
    return "resultado_esperado"


_PHRASE_START = re.compile(r"[,;:.]\s*")
# MUD-05: palavras que não dizem qual parte do alvo é usada.
_REFERENCE_STOPWORDS = frozenset(
    {
        *("depois", "antes", "após", "apos", "durante", "quando", "desde", "então", "entao"),
        *("disso", "disto", "isso", "isto", "desse", "deste", "dessa", "desta", "daquele"),
        *("daquela", "aquele", "aquela", "mesmo", "mesma", "conforme", "segundo", "pelo"),
        *("pela", "after", "before", "once", "upon", "when", "with", "that", "this", "then"),
        *("same", "following"),
    }
)


def _reference_phrase(text: str, pos: int) -> str | None:
    """Trecho que precede a referência ``(CA-nnn)``, desde a última pontuação (MUD-05)."""
    before = text[:pos].rstrip(" (")
    cut = 0
    for m in _PHRASE_START.finditer(before):
        cut = m.end()
    phrase = before[cut:].strip()
    return phrase or None


def _content_words(text: str) -> set[str]:
    words = re.findall(r"\w+", texto.norm(text).casefold())
    return {w[:5] for w in words if len(w) >= 4 and w not in _REFERENCE_STOPWORDS}


def _located(dep: ObligationDependency, drafts: list[_Draft]) -> list[_Draft]:
    """Obrigações do alvo que a referência descreve (MUD-05, DV-05); vazio = não localizável."""
    if not dep.reference_excerpt:
        return []
    words = _content_words(dep.reference_excerpt)
    if not words:
        return []
    return [d for d in drafts if words & _content_words(d.ob.excerpt)]


def _textual_dependencies(
    ctx: _Ctx, crit: AcceptanceCriterion, drafts: list[_Draft], ct: texto.CriterionText
) -> None:
    """Referências ``CA-nnn`` do texto viram dependências, sem IA (RC-06).

    Na condição comum, atingem todas as obrigações; dentro de um trecho, só a obrigação dele.
    O padrão é obrigatória; só a remissão explícita é informativa. A IA não rebaixa uma
    referência escrita. ID que não existe na spec deixa a obrigação pendente de revisão.
    """
    known = {c.id for _, c in ctx.doc.all_criteria()}
    text = crit.text
    for m in _CRITERION_REF.finditer(text):
        ref = m.group(0)
        if ref == crit.id:
            continue
        kind = _textual_kind(text, m.start(), ct)
        in_condition = ct.condition is not None and ct.condition[0] <= m.start() < ct.condition[1]
        hit = [d for d in drafts if d.span[0] <= m.start() < d.span[1]]
        targets = drafts if in_condition or not hit else hit
        for d in targets:
            if ref not in known:
                _pending(
                    ctx,
                    d,
                    "dependencia_inexistente",
                    f"O critério cita {ref}, que não existe na especificação.",
                )
                continue
            current = [x for x in d.ob.depends_on if x.criterion_id == ref]
            phrase = _reference_phrase(text, m.start())
            if not current:
                d.ob.depends_on.append(
                    ObligationDependency(criterion_id=ref, kind=kind, reference_excerpt=phrase)
                )
            elif kind in BLOCKING_DEPENDENCIES:
                for x in current:  # a IA não rebaixa uma referência escrita
                    x.kind = kind
                    x.reference_excerpt = x.reference_excerpt or phrase
            _reason(d.ob, "dependencia_textual")


# ---------------------------------------------------------------- integridade das fontes (RC-07)


def conversion_losses(
    doc: SpecDocument, full_text: str, alerts: Sequence[Alert]
) -> tuple[list[Alert], dict[str, str]]:
    """Critério que cita tabela ou definição interna ausente: causa potencial de perda.

    A referência perdida é causa potencial, nunca origem demonstrada (MUD-02, DV-07). Só os
    Critical de termo sem definição que podem vir dela (valor, faixa, referência) viram aviso
    ``CONVERSAO_SUSPEITA`` (pedindo a fonte original), e o critério fica pendente de revisão
    no motor. Qualificador vago (juízo de valor ou medida ausente) não depende da referência:
    continua Critical. Contradição e resultado ausente não mudam. Referência a um documento
    externo não fornecido ("tabela de campanhas") não é perda de conversão: continua
    termo/referência sem definição (Critical).
    """
    lost: dict[str, str] = {}
    for _, crit in doc.all_criteria():
        why = lost_reference(crit.text, full_text)
        if why is not None:
            lost[crit.id] = why
    out: list[Alert] = []
    for a in alerts:
        cid = a.location.criterion_id
        lost_here = cid in lost and a.severity is Severity.CRITICAL
        independent = a.term is not None and _vague_qualifier(a.term)
        if not (lost_here and a.code == "TERMO_SEM_DEFINICAO") or independent:
            out.append(a)
            continue
        out.append(
            a.model_copy(
                update={
                    "severity": Severity.WARNING,
                    "code": "CONVERSAO_SUSPEITA",
                    "message": f"Causa potencial: perda na conversão ({lost[cid or '']}); "
                    f"origem não demonstrada. {a.message} É preciso recuperar a fonte "
                    "original; o documento original não é considerado defeituoso por isso.",
                }
            )
        )
    return out, lost


# ---------------------------------------------------------------- critério e dependências


def _aggregate(
    crit: AcceptanceCriterion,
    req: Requirement,
    obs: list[Obligation],
    unresolved: list[str],
    crit_problem: bool,
) -> CriterionDecision:
    decisions = {o.decision for o in obs}
    tests = [o.testability for o in obs]
    decision: CriterionDecisionValue
    if crit_problem or unresolved:
        decision = "pendente_revisao"
    elif decisions == {"liberado"}:
        partial = any(t in {"parcial", "impossivel"} for t in tests)
        decision = "liberado_parcialmente" if partial else "liberado"
    elif "liberado" in decisions:
        decision = (
            "pendente_revisao" if "pendente_revisao" in decisions else "liberado_parcialmente"
        )
    elif "pendente_revisao" in decisions:
        decision = "pendente_revisao"
    else:
        decision = "bloqueado"
    testability: Testability
    if len(set(tests)) == 1:
        testability = tests[0]
    elif "total" in tests or "parcial" in tests:
        testability = "parcial"
    else:
        testability = "indeterminada"
    sev = [o.severity for o in obs if o.severity is not None]
    feas = {o.feasibility for o in obs}
    feasibility: Feasibility = feas.pop() if len(feas) == 1 else "nao_determinada"
    reasons = sorted({r for o in obs for r in o.reasons})
    if unresolved:
        reasons.append("parte_nao_resolvida")
    return CriterionDecision(
        criterion_id=crit.id,
        requirement_id=req.id,
        decision=decision,
        testability=testability,
        severity=min(sev, key=_SEVERITY_ORDER.__getitem__) if sev else None,
        feasibility=feasibility,
        obligations=[o.id for o in obs],
        unresolved=unresolved,
        reasons=reasons,
        override_obligations=sorted(o.id for o in obs if o.override is not None),
    )


def _cycles(edges: Mapping[str, set[str]]) -> set[str]:
    """Critérios que participam de um ciclo de dependências obrigatórias."""
    out: set[str] = set()

    def reach(start: str) -> set[str]:
        seen: set[str] = set()
        stack = list(edges.get(start, ()))
        while stack:
            n = stack.pop()
            if n not in seen:
                seen.add(n)
                stack += edges.get(n, ())
        return seen

    for node in edges:
        if node in reach(node):
            out.add(node)
    return out


_PerCrit = dict[str, tuple[Requirement, AcceptanceCriterion, list[_Draft], list[str], bool]]


def _decision_of(
    item: tuple[Requirement, AcceptanceCriterion, list[_Draft], list[str], bool],
) -> CriterionDecision:
    req, crit, drafts, unresolved, crit_problem = item
    return _aggregate(crit, req, [d.ob for d in drafts], unresolved, crit_problem)


def _dependencies(ctx: _Ctx, per_crit: _PerCrit) -> None:
    # Dependências obrigatórias: ciclo vira pendente; bloqueio propaga até estabilizar.
    edges: dict[str, set[str]] = {}
    for cid, (_, _, drafts, _, _) in per_crit.items():
        for d in drafts:
            edges.setdefault(cid, set()).update(
                dep.criterion_id
                for dep in d.ob.depends_on
                if dep.kind in BLOCKING_DEPENDENCIES and dep.criterion_id in per_crit
            )
    cyclic = _cycles(edges)
    for cid in sorted(cyclic):
        for d in per_crit[cid][2]:
            if any(dep.criterion_id in cyclic for dep in d.ob.depends_on):
                _pending(ctx, d, "ciclo_de_dependencias", f"{cid} está num ciclo de dependências.")

    def criterion_decision(cid: str) -> CriterionDecision:
        return _decision_of(per_crit[cid])

    # Alvo com todas as obrigações liberadas satisfaz a dependência (mesmo com testabilidade
    # parcial); nenhuma liberada bloqueia; mistura deixa pendente, porque não se sabe qual parte
    # do alvo o dependente usa (RC-06).
    # MUD-05 (DV-05): quando o texto diz qual parte do alvo é usada e ela é localizável
    # (subconjunto próprio das obrigações não qualificadoras), vale o estado só dessa parte.
    def state_of(obs: set[str]) -> str:
        if obs == {"liberado"}:
            return "todas"
        return "algumas" if "liberado" in obs else "nenhuma"

    def target_state(dep: ObligationDependency) -> str | None:
        cid = dep.criterion_id
        if cid not in per_crit:
            return None
        if criterion_decision(cid).decision in {"pendente_revisao", "nao_aplicavel"}:
            return "nenhuma"
        own = [d for d in per_crit[cid][2] if not d.qualifier]
        located = _located(dep, own)
        used = located if located and len(located) < len(own) else own
        return state_of({d.ob.decision for d in used})

    for _ in range(len(per_crit) + 1):
        changed = False
        state = {
            id(dep): target_state(dep)
            for _, _, drafts, _, _ in per_crit.values()
            for d in drafts
            for dep in d.ob.depends_on
        }
        for cid, (_, _, drafts, _, _) in per_crit.items():
            for d in drafts:
                for dep in d.ob.depends_on:
                    target = state.get(id(dep))
                    if (
                        dep.kind not in BLOCKING_DEPENDENCIES
                        or target in {None, "todas"}
                        or cid in cyclic
                        or d.ob.decision != "liberado"
                    ):
                        continue
                    if target == "nenhuma":
                        d.ob.decision = "bloqueado"
                        _reason(d.ob, f"bloqueado_por_dependencia:{dep.criterion_id}")
                        if dep.kind == "resultado_esperado" and d.ob.testability in {
                            "total",
                            "parcial",
                        }:
                            # MUD-01 (DV-06): só quando o resultado esperado usa o do alvo, a
                            # dependência impede determinar o resultado. Precondição, execução e
                            # obrigatória bloqueiam a decisão sem mudar a testabilidade semântica.
                            d.ob.testability = "indeterminada"
                    else:
                        _pending(
                            ctx,
                            d,
                            "dependencia_parcialmente_bloqueada",
                            f"{dep.criterion_id} está liberado só em parte; uma pessoa confirma "
                            "se a parte usada por esta obrigação foi liberada.",
                        )
                    changed = True
        if not changed:
            break


# ---------------------------------------------------------------- entrada


def decide(
    doc: SpecDocument,
    decompositions: Mapping[str, Decomposition],
    alerts: Sequence[Alert],
    *,
    registry: SourceRegistry | None = None,
    semantic_ran: bool = True,
    lost_references: Mapping[str, str] | None = None,
) -> Decisions:
    ctx = _Ctx(doc=doc, registry=registry, semantic_ran=semantic_ran, corpus=_spec_corpus(doc))
    clarifying = _clarifying_corpus(ctx)
    marks = not_applicable_marks(doc)
    per_crit: dict[str, tuple[Requirement, AcceptanceCriterion, list[_Draft], list[str], bool]] = {}
    req_alerts = [
        a
        for a in alerts
        if a.severity is Severity.CRITICAL
        and a.location.criterion_id is None
        and a.location.requirement_id
        and a.source != "semantica"
    ]
    new_alerts = not_applicable_alerts(doc)
    for req, crit in doc.all_criteria():
        before = len(ctx.problems)
        drafts, unresolved = _decompose(ctx, req, crit, decompositions.get(crit.id))
        crit_problem = any(p.code in _CRITERION_PROBLEMS for p in ctx.problems[before:])
        ct = texto.read_criterion(crit.text)
        for d in drafts:
            _implicit_testability(d, semantic_ran)
            _check_proposal(ctx, d, clarifying)
        mine = [a for a in alerts if a.location.criterion_id == crit.id]
        mine += [a for a in req_alerts if a.location.requirement_id == req.id]
        _apply_alerts(
            drafts,
            mine,
            ct,
            partial(_new_obligation, req, crit, ct, implicit=False, proposal=None),
        )
        unresolved = _absorb_unresolved(drafts, unresolved, crit.text)
        for d in drafts:
            _proposal_without_finding(ctx, d)
            _check_async(ctx, d, crit, req)
            _operational(ctx, d, crit, req)
        _check_conflicts(ctx, drafts, decompositions.get(crit.id))
        _textual_dependencies(ctx, crit, drafts, ct)
        if lost_references and crit.id in lost_references:
            for d in drafts:
                if d.ob.testability in {"total", "parcial"}:
                    d.ob.testability = "indeterminada"
                _pending(
                    ctx,
                    d,
                    "perda_de_conversao",
                    f"{lost_references[crit.id]}: recuperar a fonte original antes de liberar.",
                )
        per_crit[crit.id] = (req, crit, drafts, unresolved, crit_problem)

    _dependencies(ctx, per_crit)

    def criterion_decision(cid: str) -> CriterionDecision:
        return _decision_of(per_crit[cid])

    obligations: list[Obligation] = []
    criteria: list[CriterionDecision] = []
    for cid, (req, crit, drafts, _, _) in per_crit.items():
        if cid in marks and marks[cid] is not None:
            for d in drafts:
                d.ob.decision = "nao_aplicavel"
                d.ob.testability = "nao_aplicavel"
            criteria.append(
                CriterionDecision(
                    criterion_id=crit.id,
                    requirement_id=req.id,
                    decision="nao_aplicavel",
                    testability="nao_aplicavel",
                    obligations=[d.ob.id for d in drafts],
                    not_applicable_reason=marks[cid],
                    reasons=["marcado_na_spec"],
                )
            )
        else:
            criteria.append(criterion_decision(cid))
        obligations += [d.ob for d in drafts]
    return Decisions(
        obligations=obligations, criteria=criteria, problems=ctx.problems, alerts=new_alerts
    )


def gate_message(decisions: Decisions | Sequence[CriterionDecision]) -> str:
    """Resumo do gate com a situação real (REQ-09.3, SEM-005)."""
    criteria = decisions.criteria if isinstance(decisions, Decisions) else list(decisions)

    def ids(decision: str) -> list[str]:
        return sorted(c.criterion_id for c in criteria if c.decision == decision)

    held = {
        "bloqueados": ids("bloqueado"),
        "pendentes de revisão": ids("pendente_revisao"),
        "liberados só em parte": ids("liberado_parcialmente"),
    }
    if not any(held.values()):
        return ""
    parts = [f"{name}: {', '.join(v)}" for name, v in held.items() if v]
    if not ids("liberado") and not ids("liberado_parcialmente"):
        return "Nenhum critério liberado. Critérios " + "; ".join(parts) + "."
    tail = " (os demais seguem)" if ids("liberado") else ""
    return "Critérios " + "; ".join(parts) + tail + "."


def reaggregate(doc: SpecDocument, decisions: Decisions) -> Decisions:
    """Recalcula a decisão dos critérios depois de mudar obrigações (ex.: revisor)."""
    owner = {c.id: (r, c) for r, c in doc.all_criteria()}
    criteria: list[CriterionDecision] = []
    for current in decisions.criteria:
        if current.decision == "nao_aplicavel" or current.criterion_id not in owner:
            criteria.append(current)
            continue
        req, crit = owner[current.criterion_id]
        crit_problem = any(
            p.code in _CRITERION_PROBLEMS and p.criterion_id == crit.id for p in decisions.problems
        )
        criteria.append(
            _aggregate(
                crit, req, decisions.obligations_of(crit.id), list(current.unresolved), crit_problem
            )
        )
    return Decisions(
        obligations=decisions.obligations,
        criteria=criteria,
        problems=decisions.problems,
        alerts=decisions.alerts,
        rules_version=decisions.rules_version,
    )
