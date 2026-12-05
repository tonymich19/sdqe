"""Golden Dataset v2 da 0.2.0 (REQ-18, REQ-25, AC-161): execução e comparação objetiva.

* Cada caso roda pelo ciclo real (``run_cycle`` só com a análise), num projeto temporário com
  o tipo de documento e as fontes do caso. Não há reaproveitamento de decisões (HUM-011).
* Quem decide se o caso passou é o Python, campo a campo, pelo contrato de comparação de
  ``docs/releases/0.2.0/RUNNER_AUDIT.md`` (DEC-13). A saída do SDQE nunca vira expectativa.
* Estados: passou, falhou, nao_avaliado (campo obrigatório sem comparador), nao_executado
  (sem IA) e fixture_invalida (defeito da própria expectativa). Sem IA nada passa.
* A divisão ``avaliacao`` só roda com ``include_held_out`` e o relatório registra o uso.
* Só caso aprovado por pessoa, com registro e preso à versão, entra no placar. Expectativa
  proposta fica ``pendente_revisao_humana`` e não conta.
* ``simulated_ai_answer`` no contrato da análise roda com resposta fixa; fora do contrato é
  ``fixture_invalida``.
"""

from __future__ import annotations

import json
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from sdqe.contracts import AnalysisReport, Obligation
from sdqe.contracts.models import Availability, DependencyKind, OperationalNeedKind
from sdqe.intake.classificacao import profile
from sdqe.llm.claude_cli import LLMError, StructuredLLM
from sdqe.semantica import texto

Decision = Literal[
    "liberado", "liberado_parcialmente", "bloqueado", "pendente_revisao", "nao_aplicavel"
]
T = TypeVar("T", bound=BaseModel)
Outcome = Literal["passou", "falhou", "nao_avaliado", "nao_executado", "fixture_invalida"]
Review = Literal["aprovado", "pendente_revisao_humana"]
CheckStatus = Literal["ok", "divergente", "nao_avaliado"]
# Vocabulário do Golden -> código do SDQE, quando os nomes diferem (DEC-11).
FINDING_CODES = {"aplicabilidade_sem_motivo": "NAO_APLICAVEL_SEM_MOTIVO"}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExpectedDependency(_Strict):
    id: str = Field(description="Critério de que a obrigação depende")
    kind: DependencyKind


class ExpectedObligation(_Strict):
    excerpt: str
    decision: Literal["liberado", "bloqueado", "pendente_revisao"]
    testability: str
    missing_info: list[str] = []  # informativo: texto livre, fora do placar (matriz)
    # None = a expectativa não fala de dependências (não avaliado); [] = nenhuma dependência.
    depends_on: list[ExpectedDependency] | None = None
    evidence_sources: list[str] | None = None


class ExpectedFinding(_Strict):
    category: str
    severity: Literal["Critical", "Warning", "Info"]
    about: str = ""  # informativo


class ExpectedExclusion(_Strict):
    criterion: str
    reason: str


class ExpectedCoverage(_Strict):
    extent: Literal[
        "integral_possivel", "parcial_no_maximo", "sem_cobertura_possivel", "nao_aplicavel"
    ]
    note: str = ""  # informativo
    # Formato antigo de viabilidade (um valor só). Sem ``operational`` o caso fica
    # ``nao_avaliado``: a dimensão foi declarada e não há comparador para ela.
    feasibility: str | None = None
    # None = a expectativa não fala de exclusões; então nenhuma exclusão pode aparecer.
    excluded: list[ExpectedExclusion] | None = None


class ExpectedOperational(_Strict):
    """Viabilidade operacional (REQ-23): necessidades e disponibilidade, sem inventar."""

    needs: list[OperationalNeedKind]
    availability: Availability = "nao_determinada"


class Expected(_Strict):
    obligations: list[ExpectedObligation]
    findings: list[ExpectedFinding]
    testability: str
    decision: Decision
    coverage: ExpectedCoverage
    criteria: list[str] | None = None  # None: derivado das linhas "- CA-000" da entrada
    operational: ExpectedOperational | None = None


class Approval(_Strict):
    state: Literal["aprovado", "nao_aprovado"]
    by: str | None = None
    on: str | None = None
    approved_version: int | None = None
    source: str = ""
    record: str | None = None


class CaseRevision(_Strict):
    """Versão anterior de um caso, guardada inteira: nada é substituído em silêncio."""

    version: int = Field(ge=1)
    input: dict[str, Any]
    expected: Expected
    justification: str
    origin: str
    replaced_on: str
    reason: str


class Case(_Strict):
    id: str = Field(pattern=r"^G2-\d{3}$")
    version: int = Field(ge=1)
    category: str
    input: dict[str, Any]
    expected: Expected
    justification: str
    origin: str
    approval: Approval
    depends_on_decision: list[str] = []
    split: Literal["desenvolvimento", "avaliacao"]
    history: list[CaseRevision] = []

    def effective_approval(self) -> Review:
        a = self.approval
        ok = a.state == "aprovado" and a.by and a.on and a.record
        return (
            "aprovado" if ok and a.approved_version == self.version else "pendente_revisao_humana"
        )


class GoldenV2File(_Strict):
    schema_version: Literal["2.0"]
    dataset_version: str
    status: str
    note: str = ""
    categories: list[str]
    cases: list[Case]


class FieldCheck(_Strict):
    field: str
    expected: str
    actual: str
    status: CheckStatus
    required: bool = True

    @property
    def ok(self) -> bool:
        return self.status == "ok"


class CaseResult(_Strict):
    id: str
    category: str
    split: str
    approval: Review
    outcome: Outcome
    detail: str = ""
    checks: list[FieldCheck] = []


class GoldenV2Report(_Strict):
    kind: Literal["golden_v2"] = "golden_v2"
    dataset_version: str
    held_out_used: bool
    ai: bool
    cases: list[CaseResult]
    scored_total: int
    scored_passed: int
    pending_total: int
    field_agreement: dict[str, list[int]] = Field(
        description="campo -> [concordâncias, comparações] nos casos executados"
    )


def is_v2(path: Path) -> bool:
    try:
        data = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("schema_version") == "2.0"


def load(path: Path) -> GoldenV2File:
    return GoldenV2File.model_validate_json(path.read_text("utf-8"))


# ------------------------------------------------------------------ execução


def _project(root: Path, case: Case) -> None:
    (root / "app").mkdir()
    (root / "spec.md").write_text(case.input["document"], "utf-8")
    sources = []
    for s in case.input.get("sources", []):
        rel = f"fontes/{s['id']}.md"
        (root / "fontes").mkdir(exist_ok=True)
        (root / rel).write_text(s["text"], "utf-8")
        sources.append(
            {
                "id": s["id"],
                "path": rel,
                "type": s["type"],
                "purpose": s.get("purpose", "fonte do caso do Golden"),
                "authority": s.get("authority", "contexto"),
            }
        )
    cfg: dict[str, Any] = {
        "schema_version": "1.0",
        "spec": "spec.md",
        "adapter": "python-pytest",
        "source_paths": ["app"],
        "generated_tests_dir": "tests/sdqe",
        "document_type": case.input.get("document_type"),
        "sources": sources,
    }
    (root / "sdqe.json").write_text(json.dumps(cfg, ensure_ascii=False), "utf-8")


class SimulatedAnswerLLM:
    """Resposta fixa do caso, no contrato da análise (G2 com ``simulated_ai_answer``).

    Serve para casos que provam o descarte determinístico do que a IA fabrica (critério ou
    trecho inexistente): o resultado não depende de modelo. Outras tarefas (revisor) não têm
    resposta simulada e falham como a IA indisponível.
    """

    def __init__(self, answer: dict[str, Any]) -> None:
        self.answer = answer

    def ask(self, prompt: str, response_model: type[T], *, task: str) -> T:
        if task != "analise_semantica":
            raise LLMError("sem_resposta_simulada", f"caso sem resposta simulada para {task}")
        return response_model.model_validate(self.answer)


def simulated_answer_problem(answer: object) -> str | None:
    """Motivo, se a resposta simulada não segue o contrato da análise semântica."""
    from sdqe.agents.spec_analyzer import SemanticReview  # noqa: PLC0415 - evita ciclo

    try:
        SemanticReview.model_validate(answer)
    except ValidationError as exc:
        return f"resposta simulada fora do contrato da análise: {exc.error_count()} erro(s)"
    return None


def _analyze(case: Case, llm: StructuredLLM | None) -> AnalysisReport | None:
    from sdqe.pipeline import build_context, run_cycle  # noqa: PLC0415 - evita ciclo

    with tempfile.TemporaryDirectory(prefix="sdqe-golden-") as tmp:
        root = Path(tmp)
        _project(root, case)
        ctx = build_context(root, "golden", use_llm=llm is not None, llm=llm)
        run_cycle(ctx, generate=False, execute=False)
        report = ctx.reports.get("analysis")
        return report if isinstance(report, AnalysisReport) else None


# ------------------------------------------------------------------ comparação (DEC-11)


def _norm(text: str) -> str:
    text = re.sub(r"[\"'“”‘’«»]", "", text)
    return re.sub(r"\s+", " ", text).strip().rstrip(".;:,").casefold()


def _out_of_scope(report: AnalysisReport) -> bool:
    """Tipo de documento sem verificações funcionais e sem critério: nada a decidir (DEC-12)."""
    return (
        report.intake is not None
        and not report.intake.functional_checks
        and not report.criterion_decisions
    )


def case_decision(report: AnalysisReport) -> str:
    if _out_of_scope(report):
        return "nao_aplicavel"
    values = [c.decision for c in report.criterion_decisions]
    if not values:
        return "bloqueado"
    if set(values) == {"nao_aplicavel"}:
        return "nao_aplicavel"
    rest = {v for v in values if v != "nao_aplicavel"}
    if len(rest) == 1:
        return rest.pop()
    if "pendente_revisao" in rest:
        return "pendente_revisao"
    return "liberado_parcialmente"


def case_testability(report: AnalysisReport) -> str:
    if _out_of_scope(report):
        return "nao_aplicavel"
    values = {c.testability for c in report.criterion_decisions}
    if not values:
        return "indeterminada"
    if values == {"nao_aplicavel"}:
        return "nao_aplicavel"
    values.discard("nao_aplicavel")
    if len(values) == 1:
        return values.pop()
    return "parcial" if values & {"total", "parcial"} else "indeterminada"


def coverage_extent(report: AnalysisReport) -> str:
    if _out_of_scope(report):
        return "nao_aplicavel"
    crits = [c for c in report.criterion_decisions if c.decision != "nao_aplicavel"]
    if report.criterion_decisions and not crits:
        return "nao_aplicavel"
    na = {c.criterion_id for c in report.criterion_decisions if c.decision == "nao_aplicavel"}
    obs = [o for o in report.obligations if o.criterion_id not in na]
    released = [o for o in obs if o.decision == "liberado"]
    if not released:
        return "sem_cobertura_possivel"
    if len(released) == len(obs) and all(c.testability == "total" for c in crits):
        return "integral_possivel"
    return "parcial_no_maximo"


def _check(
    field: str, expected: object, actual: object, ok: bool | None, *, required: bool = True
) -> FieldCheck:
    """``ok`` None = o comparador não pôde avaliar (nunca vira concordância)."""
    status: CheckStatus = "nao_avaliado" if ok is None else "ok" if ok else "divergente"
    return FieldCheck(
        field=field, expected=str(expected), actual=str(actual), status=status, required=required
    )


_CRITERION_LINE = re.compile(r"^\s*[-*]\s*(CA-\d+)\b", re.MULTILINE)


def _functional(case: Case) -> bool:
    return str(case.input.get("document_type") or "functional_spec") == "functional_spec"


def declared_criteria(case: Case) -> list[str] | None:
    """Critérios que a entrada declara (linhas "- CA-000"), ou os da expectativa.

    None quando nenhum dos dois existe (tipo sem critérios escritos): o campo não se aplica.
    """
    if case.expected.criteria is not None:
        return sorted(case.expected.criteria)
    if not _functional(case):
        return None
    return sorted(set(_CRITERION_LINE.findall(str(case.input.get("document", "")))))


def _sources(case: Case) -> dict[str, str]:
    out = {"spec": str(case.input.get("document", ""))}
    out.update({str(x["id"]): str(x["text"]) for x in case.input.get("sources", [])})
    return out


def fixture_problems(case: Case) -> list[str]:
    """Defeitos da própria expectativa: o caso vira ``fixture_invalida`` e não é avaliado."""
    doc = _norm(str(case.input.get("document", "")))
    probs: list[str] = []
    if "simulated_ai_answer" in case.input and (
        why := simulated_answer_problem(case.input["simulated_ai_answer"])
    ):
        probs.append(why)
    probs += [
        f"trecho esperado fora do documento: {ob.excerpt!r}"
        for ob in case.expected.obligations
        if _norm(ob.excerpt) not in doc
    ]
    ids = set(_CRITERION_LINE.findall(str(case.input.get("document", ""))))
    refs = [e.criterion for e in case.expected.coverage.excluded or []]
    refs += [d.id for ob in case.expected.obligations for d in ob.depends_on or []]
    refs += case.expected.criteria or []
    if _functional(case):
        probs += [
            f"critério citado na expectativa e ausente da entrada: {r}"
            for r in refs
            if r not in ids
        ]
    known = set(_sources(case))
    probs += [
        f"fonte de evidência esperada e não declarada no caso: {src}"
        for ob in case.expected.obligations
        for src in ob.evidence_sources or []
        if src not in known
    ]
    return probs


def _finding_present(f: ExpectedFinding, report: AnalysisReport) -> tuple[bool, str]:
    """Achado esperado na lista canônica (alerta ou problema), com a severidade esperada."""
    code = FINDING_CODES.get(f.category, f.category.upper()).casefold()
    hits = [x for x in report.findings if x.code == code]
    if hits:
        sevs = sorted({x.severity for x in hits})
        origins = sorted({x.origin for x in hits})
        return f.severity in sevs, f"{code} ({', '.join(sevs)}; {', '.join(origins)})"
    if f.category == "conversao_suspeita" and report.intake and report.intake.suspected_losses:
        return f.severity == "Warning", "intake.suspected_losses (Warning)"
    return False, "ausente"


# ------------------------------------------------- decomposição equivalente (D-19, rodada 3)

_CONNECTORS = {"e", "ou", "and", "or", "mas", "but", "também", "tambem", "então", "entao"}
_LEAD_MODAL = re.compile(
    r"\b(n[ãa]o\s+)?(deve|devem|deverá|deverão|precisa|precisam|must|should|shall)"
    r"(\s+(ser|estar|be))?\s*$",
    re.IGNORECASE,
)
_ANY_MODAL = re.compile(
    r"\b(deve|devem|deverá|deverão|precisa|precisam|must|should|shall)\b", re.IGNORECASE
)
_LEAD_PASSIVE = re.compile(r"\b(é|são|será|serão|is|are)\s+\w+(ad[oa]s?|id[oa]s?|ed)\b", re.I)


def _related(want: str, got: str) -> bool:
    return bool(want and got) and (want == got or want in got or got in want)


def _uncovered(text: str, pieces: list[str]) -> tuple[str, list[str]]:
    """(início sem cobertura, demais trechos sem cobertura) de ``text`` pelos ``pieces``."""
    marks = [False] * len(text)
    for piece in pieces:
        if piece in text:
            i = text.find(piece)
            for k in range(i, i + len(piece)):
                marks[k] = True
        elif text in piece:
            marks = [True] * len(text)
    first = next((i for i, m in enumerate(marks) if m), len(text))
    rest: list[str] = []
    cur = ""
    for i in range(first, len(text)):
        if marks[i]:
            if cur.strip():
                rest.append(cur)
            cur = ""
        else:
            cur += text[i]
    if cur.strip():
        rest.append(cur)
    return text[:first], rest


def _lead_ok(lead: str, *, losses: bool, conditions: list[str]) -> bool:
    """Início não coberto: só sujeito/modal (ou condição comum). Nunca um resultado; quando
    o lado é o esperado (``losses``), nunca negação, quantificador ou exceção."""
    rest = lead
    for c in conditions:
        if c and c in rest:
            rest = rest.replace(c, " ")
    rest = re.sub(r"[^\w<>=≤≥ ]", " ", rest).strip()
    words = rest.split()
    while words and words[-1].casefold() in _CONNECTORS:
        words.pop()
    rest = " ".join(words)
    if not rest:
        return True
    if losses and texto.read_criterion(rest).markers:
        return False
    if _LEAD_PASSIVE.search(rest):
        return False
    modals = list(_ANY_MODAL.finditer(rest))
    return not modals or (len(modals) == 1 and _LEAD_MODAL.search(rest) is not None)


def _gaps_ok(gaps: list[str]) -> bool:
    words = [w.casefold() for g in gaps for w in re.findall(r"\w+|[<>]=?|≤|≥", g)]
    return all(w in _CONNECTORS for w in words)


class _Group:
    def __init__(self) -> None:
        self.expected: list[ExpectedObligation] = []
        self.obtained: list[Obligation] = []


def _groups(
    case: Case, report: AnalysisReport
) -> tuple[list[_Group], list[ExpectedObligation], list[Obligation]]:
    """Componentes da relação "um trecho contém o outro" entre esperadas e obtidas ativas."""
    na = _na_criteria(report)
    obtained = [o for o in report.obligations if o.criterion_id not in na]
    expected = list(case.expected.obligations)
    parent = list(range(len(expected) + len(obtained)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    ne = [_norm(e.excerpt) for e in expected]
    no = [_norm(o.excerpt) for o in obtained]
    # Igualdade tem precedência: um trecho curto igual a uma esperada (ex.: o qualificador
    # "rapidamente") não se liga às esperadas maiores que o contêm.
    exact_e = {i for i in range(len(ne)) if ne[i] in no}
    exact_o = {j for j in range(len(no)) if no[j] in ne}
    linked: set[int] = set()
    for i, e in enumerate(expected):
        for j, o in enumerate(obtained):
            if (i in exact_e or j in exact_o) and ne[i] != no[j]:
                continue
            if _related(_norm(e.excerpt), _norm(o.excerpt)):
                parent[find(i)] = find(len(expected) + j)
                linked |= {i, len(expected) + j}
    comps: dict[int, _Group] = {}
    for i, e in enumerate(expected):
        if i in linked:
            comps.setdefault(find(i), _Group()).expected.append(e)
    for j, o in enumerate(obtained):
        if len(expected) + j in linked:
            comps.setdefault(find(len(expected) + j), _Group()).obtained.append(o)
    lonely_e = [e for i, e in enumerate(expected) if i not in linked]
    lonely_o = [o for j, o in enumerate(obtained) if len(expected) + j not in linked]
    return list(comps.values()), lonely_e, lonely_o


def _equivalence(g: _Group) -> list[str]:
    """Motivos pelos quais o grupo NÃO é decomposição equivalente (vazio = equivalente)."""
    why: list[str] = []
    conds = [_norm(o.condition_excerpt or "") for o in g.obtained]
    for e in g.expected:
        want = _norm(e.excerpt)
        parts = [o for o in g.obtained if _related(want, _norm(o.excerpt))]
        for o in parts:
            if (o.decision, o.testability) != (e.decision, e.testability):
                why.append(
                    f"{o.excerpt!r}: {o.decision}/{o.testability} ≠ {e.decision}/{e.testability}"
                )
        lead, gaps = _uncovered(want, [_norm(o.excerpt) for o in parts])
        if not _lead_ok(lead, losses=True, conditions=conds) or not _gaps_ok(gaps):
            lost = " | ".join(x.strip() for x in [lead, *gaps] if x.strip())
            why.append(f"parte material perdida de {e.excerpt!r}: {lost}")
        distinct = {_norm(o.excerpt) for o in parts}
        if texto.atomic_span(e.excerpt) and len(distinct) > 1:
            why.append(f"propriedade atômica partida: {e.excerpt!r}")
    for o in g.obtained:
        got = _norm(o.excerpt)
        lead, gaps = _uncovered(got, [_norm(e.excerpt) for e in g.expected])
        if not _lead_ok(lead, losses=False, conditions=[]) or not _gaps_ok(gaps):
            extra = " | ".join(x.strip() for x in [lead, *gaps] if x.strip())
            why.append(f"resultado além do esperado em {o.excerpt!r}: {extra}")
    return why


def _na_criteria(report: AnalysisReport) -> set[str]:
    return {c.criterion_id for c in report.criterion_decisions if c.decision == "nao_aplicavel"}


def _literal_check(case: Case, report: AnalysisReport) -> FieldCheck:
    """Todo trecho de obrigação ativa (e toda evidência) existe literalmente na fonte que cita.

    DEF-RUN-003: a obrigação de critério não aplicável leva o marcador no texto; ela é
    conferida à parte em ``_excluded_trace_checks``, sem sair da rastreabilidade.
    """
    srcs = {k: _norm(v) for k, v in _sources(case).items()}
    na = _na_criteria(report)
    active = [o for o in report.obligations if o.criterion_id not in na]
    bad = [o.excerpt for o in active if _norm(o.excerpt) not in srcs["spec"]]
    for o in report.obligations:
        for e in o.evidence:
            text = srcs.get(e.source_id)
            if text is None or _norm(e.excerpt) not in text:
                bad.append(f"{e.source_id}: {e.excerpt}")
    return _check(
        "trechos_conferidos", "todos na fonte", "; ".join(bad) or "todos na fonte", not bad
    )


_LEADING_MARK = re.compile(r"^\s*(\[[^\]]*\])\s*:?\s*")


def _excluded_trace_checks(case: Case, report: AnalysisReport) -> list[FieldCheck]:
    """Critério excluído continua rastreável (DEF-RUN-003): texto original, origem e
    denominador. Vale para toda exclusão obtida, esperada ou não."""
    spec = _norm(_sources(case)["spec"])
    out: list[FieldCheck] = []
    for c in report.criterion_decisions:
        if c.decision != "nao_aplicavel":
            continue
        cid = c.criterion_id
        obs = [o for o in report.obligations if o.criterion_id == cid]
        bad: list[str] = []
        for o in obs:
            m = _LEADING_MARK.match(o.excerpt)
            mark, body = (m.group(1), o.excerpt[m.end() :]) if m else ("", o.excerpt)
            if _norm(body) not in spec or (mark and _norm(mark) not in spec):
                bad.append(o.excerpt)
        out += [
            _check(
                f"excluido_texto_original:{cid}",
                "obrigação com o texto da spec",
                "; ".join(bad) or ("sem obrigação" if not obs else "texto da spec"),
                bool(obs) and not bad,
            ),
            _check(
                f"excluido_origem:{cid}",
                "marcado_na_spec",
                ", ".join(c.reasons) or "nenhuma",
                "marcado_na_spec" in c.reasons,
            ),
            _check(
                f"excluido_fora_do_denominador:{cid}",
                "nenhuma obrigação ativa",
                ", ".join(o.id for o in obs if o.decision != "nao_aplicavel") or "nenhuma",
                all(o.decision == "nao_aplicavel" for o in obs),
            ),
        ]
    return out


def _excluded_checks(case: Case, report: AnalysisReport) -> list[FieldCheck]:
    na = {
        c.criterion_id: c.not_applicable_reason or ""
        for c in report.criterion_decisions
        if c.decision == "nao_aplicavel"
    }
    want = case.expected.coverage.excluded
    if want is None:
        return [
            _check("nao_aplicavel_inesperado", "nenhum", ", ".join(sorted(na)) or "nenhum", not na)
        ]
    out = [
        _check(
            "excluidos",
            ", ".join(sorted(e.criterion for e in want)) or "nenhum",
            ", ".join(sorted(na)) or "nenhum",
            sorted(e.criterion for e in want) == sorted(na),
        )
    ]
    for e in want:
        got = na.get(e.criterion)
        out.append(
            _check(
                f"motivo_exclusao:{e.criterion}",
                e.reason,
                got if got is not None else "ausente",
                got is not None and bool(got) and _norm(e.reason) == _norm(got),
            )
        )
    return out


def _operational_checks(case: Case, report: AnalysisReport) -> list[FieldCheck]:
    exp = case.expected
    obs = [o for o in report.obligations if o.decision != "nao_aplicavel"]
    if exp.operational is None:
        legacy = exp.coverage.feasibility or case.input.get("expected_feasibility")
        if legacy:
            # A expectativa fala de viabilidade num formato sem comparador: o caso não pode
            # passar sem essa dimensão (pedido do Tony de 05/12; G2-016, G2-022).
            return [
                _check("viabilidade_operacional", legacy, "sem comparador (formato antigo)", None)
            ]
        return []
    needs = sorted({n.kind for o in obs for n in o.operational.needs})
    avail = sorted({o.operational.availability for o in obs}) or ["nao_determinada"]
    return [
        _check(
            "necessidades_operacionais",
            sorted(set(exp.operational.needs)),
            needs,
            sorted(set(exp.operational.needs)) == needs,
        ),
        _check(
            "disponibilidade_ambiente",
            exp.operational.availability,
            ", ".join(avail),
            avail == [exp.operational.availability],
        ),
    ]


def _obligation_checks(case: Case, report: AnalysisReport) -> list[FieldCheck]:
    """Obrigações por decomposição equivalente (D-19); a quantidade é só informativa."""
    exp = case.expected
    na = _na_criteria(report)
    active = [o for o in report.obligations if o.criterion_id not in na]
    out = [
        _check(
            "obrigacoes:quantidade",
            len(exp.obligations),
            len(active),
            len(exp.obligations) == len(active),
            required=False,
        )
    ]
    ids = [o.id for o in report.obligations]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    out.append(_check("ids_unicos", "sem repetição", ", ".join(dup) or "sem repetição", not dup))
    groups, lonely_e, lonely_o = _groups(case, report)
    for e in lonely_e:
        out.append(
            _check(
                f"obligation:{e.excerpt[:60]}", f"{e.decision}/{e.testability}", "ausente", False
            )
        )
        if e.depends_on is not None:
            out.append(_check(f"dependencias:{e.excerpt[:50]}", "-", "obrigação ausente", False))
        if e.evidence_sources is not None:
            out.append(_check(f"evidencias:{e.excerpt[:50]}", "-", "obrigação ausente", False))
    for o in lonely_o:
        out.append(_check(f"obrigacao_inventada:{o.excerpt[:60]}", "nenhuma", o.decision, False))
    for g in groups:
        why = _equivalence(g)
        actual = " + ".join(f"{o.decision}/{o.testability}" for o in g.obtained)
        for e in g.expected:
            out.append(
                _check(
                    f"obligation:{e.excerpt[:60]}",
                    f"{e.decision}/{e.testability}",
                    actual + (f" ({'; '.join(why)})" if why else ""),
                    not why,
                )
            )
        if any(e.depends_on is not None for e in g.expected):
            want = sorted({f"{d.id}:{d.kind}" for e in g.expected for d in e.depends_on or []})
            have = sorted({f"{d.criterion_id}:{d.kind}" for o in g.obtained for d in o.depends_on})
            out.append(
                _check(
                    f"dependencias:{g.expected[0].excerpt[:50]}",
                    want or "nenhuma",
                    have or "nenhuma",
                    want == have,
                )
            )
        if any(e.evidence_sources is not None for e in g.expected):
            want = sorted({x for e in g.expected for x in e.evidence_sources or []})
            have = sorted({x.source_id for o in g.obtained for x in o.evidence})
            out.append(
                _check(
                    f"evidencias:{g.expected[0].excerpt[:50]}",
                    want or "nenhuma",
                    have or "nenhuma",
                    want == have,
                )
            )
    return out


def compare(case: Case, report: AnalysisReport) -> list[FieldCheck]:
    exp = case.expected
    checks = [
        _check(
            "decision", exp.decision, case_decision(report), exp.decision == case_decision(report)
        ),
        _check(
            "testability",
            exp.testability,
            case_testability(report),
            exp.testability == case_testability(report),
        ),
        _check(
            "coverage.extent",
            exp.coverage.extent,
            coverage_extent(report),
            exp.coverage.extent == coverage_extent(report),
        ),
    ]
    declared = declared_criteria(case)
    if declared is not None:
        found = sorted(report.criteria_found)
        checks.append(
            _check(
                "criterios_reconhecidos",
                ", ".join(declared) or "nenhum",
                ", ".join(found) or "nenhum",
                declared == found,
            )
        )
    if report.intake is not None and not report.intake.functional_checks:
        # Documento fora do escopo funcional: confere a classificação e que nada foi liberado
        # para geração de testes funcionais (DEC-12).
        doc_type = str(case.input.get("document_type", ""))
        released = [o for o in report.obligations if o.decision == "liberado"]
        checks += [
            _check(
                "classificacao",
                doc_type,
                report.intake.effective_type,
                doc_type == report.intake.effective_type,
            ),
            _check("sem_teste_funcional", 0, len(released), not released),
        ]
    checks += _obligation_checks(case, report)
    checks.append(_literal_check(case, report))
    for gone in case.input.get("expected_discarded", []):
        kept = [
            o.id
            for o in report.obligations
            if str(gone).casefold() in (o.excerpt + " " + o.criterion_id).casefold()
        ] + [c.criterion_id for c in report.criterion_decisions if c.criterion_id == gone]
        checks.append(
            _check(f"descartado:{gone}", "ausente", ", ".join(kept) or "ausente", not kept)
        )
    checks += _excluded_checks(case, report)
    checks += _excluded_trace_checks(case, report)
    checks += _operational_checks(case, report)
    expected_codes = set()
    for f in exp.findings:
        ok, actual = _finding_present(f, report)
        expected_codes.add(FINDING_CODES.get(f.category, f.category.upper()).casefold())
        checks.append(_check(f"finding:{f.category}", f.severity, actual, ok))
    surprise = sorted(
        {
            x.code
            for x in report.findings
            if x.severity == "Critical" and x.code not in expected_codes
        }
    )
    checks.append(
        _check("critical_inesperado", "nenhum", ", ".join(surprise) or "nenhum", not surprise)
    )
    return checks


def outcome_of(checks: list[FieldCheck]) -> Outcome:
    req = [c for c in checks if c.required]
    if any(c.status == "divergente" for c in req):
        return "falhou"
    if any(c.status == "nao_avaliado" for c in req):
        return "nao_avaliado"  # campo obrigatório sem comparação invalida a aprovação
    return "passou"


def run_case(case: Case, llm: StructuredLLM | None) -> CaseResult:
    def result(
        outcome: Outcome, detail: str = "", checks: list[FieldCheck] | None = None
    ) -> CaseResult:
        return CaseResult(
            id=case.id,
            category=case.category,
            split=case.split,
            approval=case.effective_approval(),
            outcome=outcome,
            detail=detail,
            checks=checks or [],
        )

    if probs := fixture_problems(case):
        return result("fixture_invalida", "; ".join(probs))
    if "simulated_ai_answer" in case.input:
        llm = SimulatedAnswerLLM(case.input["simulated_ai_answer"])
    functional = profile(str(case.input.get("document_type", "functional_spec"))).functional_checks
    if llm is None and functional:
        return result("nao_executado", "caso precisa de IA")
    report = _analyze(case, llm)
    if report is None or (functional and report.semantic_review != "executada"):
        why = "análise não gerada" if report is None else f"revisão {report.semantic_review}"
        return result("nao_executado", why)
    checks = compare(case, report)
    return result(outcome_of(checks), checks=checks)


SCORED_OUTCOMES = ("passou", "falhou", "nao_avaliado", "fixture_invalida")


def run(
    gf: GoldenV2File, llm: StructuredLLM | None, *, include_held_out: bool = False
) -> GoldenV2Report:
    cases = [c for c in gf.cases if include_held_out or c.split == "desenvolvimento"]
    results = [run_case(c, llm) for c in cases]
    agreement: dict[str, list[int]] = {}
    for r in results:
        for chk in r.checks:
            if chk.status == "nao_avaliado":
                continue
            key = chk.field.split(":", 1)[0]
            slot = agreement.setdefault(key, [0, 0])
            slot[0] += int(chk.ok)
            slot[1] += 1
    # Caso aprovado que não passou por falta de comparação ou por fixture inválida conta no
    # placar como não aprovado: nunca some do denominador.
    scored = [r for r in results if r.approval == "aprovado" and r.outcome in SCORED_OUTCOMES]
    return GoldenV2Report(
        dataset_version=gf.dataset_version,
        held_out_used=include_held_out,
        ai=llm is not None,
        cases=results,
        scored_total=len(scored),
        scored_passed=sum(r.outcome == "passou" for r in scored),
        pending_total=sum(r.approval == "pendente_revisao_humana" for r in results),
        field_agreement=agreement,
    )


INFORMATIVE_FIELDS = (
    "obligations[].missing_info",
    "findings[].about",
    "coverage.note",
    "justification",
)


def summarize(rep: GoldenV2Report) -> str:
    out = Counter(r.outcome for r in rep.cases)
    lines = [
        f"Golden v2 {rep.dataset_version} · {len(rep.cases)} casos · IA "
        f"{'ligada' if rep.ai else 'desligada'} · reservada "
        f"{'incluída' if rep.held_out_used else 'fora'}",
        f"Resultado: {out['passou']} passaram, {out['falhou']} falharam, "
        f"{out['nao_avaliado']} não avaliados, {out['fixture_invalida']} com fixture inválida, "
        f"{out['nao_executado']} não executados",
        f"Placar (só aprovados por pessoa): {rep.scored_passed}/{rep.scored_total}",
        f"{rep.pending_total} casos pendentes de revisão humana não contam no placar "
        "(expectativa proposta, não referência)",
        "Campos informativos, fora do placar: " + ", ".join(INFORMATIVE_FIELDS),
    ]
    for key, (ok, n) in sorted(rep.field_agreement.items()):
        lines.append(f"  {key}: {ok}/{n} concordam com a expectativa proposta")
    for r in rep.cases:
        if r.outcome in ("falhou", "nao_avaliado"):
            bad = "; ".join(
                f"{c.field} esperado {c.expected}, obtido {c.actual}"
                + (" (não avaliado)" if c.status == "nao_avaliado" else "")
                for c in r.checks
                if not c.ok
            )
            lines.append(f"  {r.id} ({r.category}, {r.outcome}): {bad}")
        elif r.outcome in ("fixture_invalida", "nao_executado"):
            lines.append(f"  {r.id} ({r.category}, {r.outcome}): {r.detail}")
    return "\n".join(lines)
