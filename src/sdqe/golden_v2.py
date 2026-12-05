"""Golden Dataset v2 da 0.2.0 (REQ-18, AC-161): execução e comparação objetiva.

* Cada caso roda pelo ciclo real (``run_cycle`` só com a análise), num projeto temporário com
  o tipo de documento e as fontes do caso. Não há reaproveitamento de decisões (HUM-011): o
  projeto temporário começa vazio.
* Quem decide se o caso passou é o Python, campo a campo, pelas regras fixas da DEC-11
  (decisão e testabilidade do caso, obrigações por trecho, achados esperados, Critical
  inesperado e extensão possível da cobertura). A saída do SDQE nunca vira expectativa.
* Sem IA, os casos ficam ``nao_executado`` (nunca ``passou``). A divisão ``avaliacao`` só
  roda com ``include_held_out`` e o relatório registra o uso.
* Só caso aprovado por pessoa, com registro e preso à versão, entra no placar. Expectativa
  ``proposta_ia`` aparece à parte e não conta.
* Casos com ``simulated_ai_answer`` usam um formato livre que não é o contrato da análise:
  ficam ``nao_executado`` com o motivo, para revisão na adjudicação.
"""

from __future__ import annotations

import json
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from sdqe.contracts import AnalysisReport, Severity
from sdqe.intake.classificacao import profile
from sdqe.llm.claude_cli import LLMError, StructuredLLM

Decision = Literal[
    "liberado", "liberado_parcialmente", "bloqueado", "pendente_revisao", "nao_aplicavel"
]
T = TypeVar("T", bound=BaseModel)
Outcome = Literal["passou", "falhou", "nao_executado"]
# Vocabulário do Golden -> código do SDQE, quando os nomes diferem (DEC-11).
FINDING_CODES = {"aplicabilidade_sem_motivo": "NAO_APLICAVEL_SEM_MOTIVO"}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExpectedObligation(_Strict):
    excerpt: str
    decision: Literal["liberado", "bloqueado", "pendente_revisao"]
    testability: str
    missing_info: list[str] = []
    depends_on: list[dict[str, str]] = []  # registrado, não comparado (DEC-11)


class ExpectedFinding(_Strict):
    category: str
    severity: Literal["Critical", "Warning", "Info"]
    about: str = ""


class ExpectedCoverage(_Strict):
    extent: Literal[
        "integral_possivel", "parcial_no_maximo", "sem_cobertura_possivel", "nao_aplicavel"
    ]
    note: str = ""
    feasibility: str | None = None  # registrado, não comparado (DEC-11)
    excluded: list[dict[str, str]] = []  # registrado, não comparado (DEC-11)


class Expected(_Strict):
    obligations: list[ExpectedObligation]
    findings: list[ExpectedFinding]
    testability: str
    decision: Decision
    coverage: ExpectedCoverage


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

    def effective_approval(self) -> Literal["aprovado", "pendente"]:
        a = self.approval
        ok = a.state == "aprovado" and a.by and a.on and a.record
        return "aprovado" if ok and a.approved_version == self.version else "pendente"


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
    ok: bool


class CaseResult(_Strict):
    id: str
    category: str
    split: str
    approval: Literal["aprovado", "pendente"]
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


def _finding_present(f: ExpectedFinding, report: AnalysisReport) -> tuple[bool, str]:
    code = FINDING_CODES.get(f.category, f.category.upper())
    hits = [a for a in report.alerts if a.code == code]
    if hits:
        sevs = sorted({a.severity.value for a in hits})
        return f.severity in sevs, f"{code} ({', '.join(sevs)})"
    if any(p.code == f.category for p in report.semantic_problems):
        return True, f"problema {f.category}"
    if f.category == "conversao_suspeita" and report.intake and report.intake.suspected_losses:
        return True, "intake.suspected_losses"
    return False, "ausente"


def compare(case: Case, report: AnalysisReport) -> list[FieldCheck]:
    exp = case.expected
    checks = [
        FieldCheck(
            field="decision",
            expected=exp.decision,
            actual=case_decision(report),
            ok=exp.decision == case_decision(report),
        ),
        FieldCheck(
            field="testability",
            expected=exp.testability,
            actual=case_testability(report),
            ok=exp.testability == case_testability(report),
        ),
        FieldCheck(
            field="coverage.extent",
            expected=exp.coverage.extent,
            actual=coverage_extent(report),
            ok=exp.coverage.extent == coverage_extent(report),
        ),
    ]
    if report.intake is not None and not report.intake.functional_checks:
        # Documento fora do escopo funcional: confere a classificação e que nada foi liberado
        # para geração de testes funcionais (DEC-12).
        declared = str(case.input.get("document_type", ""))
        released = [o for o in report.obligations if o.decision == "liberado"]
        checks += [
            FieldCheck(
                field="classificacao",
                expected=declared,
                actual=report.intake.effective_type,
                ok=declared == report.intake.effective_type,
            ),
            FieldCheck(
                field="sem_teste_funcional",
                expected="0",
                actual=str(len(released)),
                ok=not released,
            ),
        ]
    for ob in exp.obligations:
        want = _norm(ob.excerpt)
        match = next(
            (
                o
                for o in report.obligations
                if want == _norm(o.excerpt)
                or want in _norm(o.excerpt)
                or (_norm(o.excerpt) and _norm(o.excerpt) in want)
            ),
            None,
        )
        actual = f"{match.decision}/{match.testability}" if match else "ausente"
        checks.append(
            FieldCheck(
                field=f"obligation:{ob.excerpt[:60]}",
                expected=f"{ob.decision}/{ob.testability}",
                actual=actual,
                ok=match is not None
                and match.decision == ob.decision
                and match.testability == ob.testability,
            )
        )
    for gone in case.input.get("expected_discarded", []):
        kept = [
            o.id
            for o in report.obligations
            if str(gone).casefold() in (o.excerpt + " " + o.criterion_id).casefold()
        ] + [c.criterion_id for c in report.criterion_decisions if c.criterion_id == gone]
        checks.append(
            FieldCheck(
                field=f"descartado:{gone}",
                expected="ausente",
                actual=", ".join(kept) or "ausente",
                ok=not kept,
            )
        )
    expected_codes = set()
    for f in exp.findings:
        ok, actual = _finding_present(f, report)
        expected_codes.add(FINDING_CODES.get(f.category, f.category.upper()))
        checks.append(
            FieldCheck(field=f"finding:{f.category}", expected=f.severity, actual=actual, ok=ok)
        )
    surprise = sorted(
        {
            a.code
            for a in report.alerts
            if a.severity is Severity.CRITICAL and a.code not in expected_codes
        }
    )
    checks.append(
        FieldCheck(
            field="critical_inesperado",
            expected="nenhum",
            actual=", ".join(surprise) or "nenhum",
            ok=not surprise,
        )
    )
    return checks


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

    if "simulated_ai_answer" in case.input:
        answer = case.input["simulated_ai_answer"]
        problem = simulated_answer_problem(answer)
        if problem is not None:
            return result("nao_executado", problem)
        llm = SimulatedAnswerLLM(answer)
    functional = profile(str(case.input.get("document_type", "functional_spec"))).functional_checks
    if llm is None and functional:
        return result("nao_executado", "caso precisa de IA")
    report = _analyze(case, llm)
    if report is None or (functional and report.semantic_review != "executada"):
        why = "análise não gerada" if report is None else f"revisão {report.semantic_review}"
        return result("nao_executado", why)
    checks = compare(case, report)
    return result("passou" if all(c.ok for c in checks) else "falhou", checks=checks)


def run(
    gf: GoldenV2File, llm: StructuredLLM | None, *, include_held_out: bool = False
) -> GoldenV2Report:
    cases = [c for c in gf.cases if include_held_out or c.split == "desenvolvimento"]
    results = [run_case(c, llm) for c in cases]
    agreement: dict[str, list[int]] = {}
    for r in results:
        for chk in r.checks:
            key = chk.field.split(":", 1)[0]
            slot = agreement.setdefault(key, [0, 0])
            slot[0] += int(chk.ok)
            slot[1] += 1
    scored = [r for r in results if r.approval == "aprovado" and r.outcome != "nao_executado"]
    return GoldenV2Report(
        dataset_version=gf.dataset_version,
        held_out_used=include_held_out,
        ai=llm is not None,
        cases=results,
        scored_total=len(scored),
        scored_passed=sum(r.outcome == "passou" for r in scored),
        pending_total=sum(r.approval == "pendente" for r in results),
        field_agreement=agreement,
    )


def summarize(rep: GoldenV2Report) -> str:
    out = Counter(r.outcome for r in rep.cases)
    lines = [
        f"Golden v2 {rep.dataset_version} · {len(rep.cases)} casos · IA "
        f"{'ligada' if rep.ai else 'desligada'} · reservada "
        f"{'incluída' if rep.held_out_used else 'fora'}",
        f"Resultado: {out['passou']} passaram, {out['falhou']} falharam, "
        f"{out['nao_executado']} não executados",
        f"Placar (só aprovados por pessoa): {rep.scored_passed}/{rep.scored_total}",
        f"{rep.pending_total} casos sem aprovação humana não contam no placar "
        "(expectativa proposta, não referência)",
    ]
    for key, (ok, n) in sorted(rep.field_agreement.items()):
        lines.append(f"  {key}: {ok}/{n} concordam com a expectativa proposta")
    for r in rep.cases:
        if r.outcome == "falhou":
            bad = "; ".join(
                f"{c.field} esperado {c.expected}, obtido {c.actual}" for c in r.checks if not c.ok
            )
            lines.append(f"  {r.id} ({r.category}): {bad}")
    return "\n".join(lines)
