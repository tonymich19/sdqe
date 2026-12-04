"""Golden Dataset: avaliação versionada dos próprios agentes do SDQE.

Cada caso guarda entrada, evidência, resultado esperado, justificativa, origem, versão e
estado de aprovação humana. Escolhas de implementação:

* Origens: ``politica_aprovada`` (regra já decidida e documentada), ``tecnico_objetivo``
  (fato verificável sem julgamento, ex.: formato) e ``proposta_ia`` (caso sugerido pela IA).
  Só casos aprovados entram no placar; os pendentes rodam e aparecem à parte.
* Divisão: ``desenvolvimento`` (usado enquanto o SDQE é ajustado) e ``avaliacao``
  (reservado). A divisão reservada só roda com pedido explícito, e o relatório registra.
* Quem decide se o caso passou é o Python, comparando campos objetivos. A saída de uma IA
  nunca vira resultado esperado.
* Casos de agentes com IA (``analise_semantica``) só rodam com IA ligada; sem ela ficam
  ``nao_executado``, nunca ``passou``.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from sdqe.agents import spec_analyzer
from sdqe.contracts import ExecutionReport, MutationStatus, StepError, TestOutcome, TestResult
from sdqe.contracts.spec_mutation import SpecMutant, SpecOperator
from sdqe.llm.claude_cli import StructuredLLM
from sdqe.mutation.engine import Equivalence, compute_score
from sdqe.mutation.spec_engine import classify
from sdqe.mutation.spec_operators import OPERATORS
from sdqe.spec.parser import parse_text

Agent = Literal[
    "analise_estrutural",
    "analise_semantica",
    "operador_spec",
    "classificacao_mutacao_spec",
    "score_mutacao",
]
Origin = Literal["politica_aprovada", "tecnico_objetivo", "proposta_ia"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CaseApproval(_Strict):
    state: Literal["aprovado", "pendente"]
    by: str | None = None
    on: str | None = None
    source: str = Field(description="Onde a regra está escrita ou quem a decidiu")
    approved_version: int | None = Field(
        default=None,
        description="Versão do caso que a pessoa aprovou; se o caso mudar de versão, a "
        "aprovação não vale para a nova versão",
    )

    @model_validator(mode="after")
    def _who(self) -> CaseApproval:
        if self.state == "aprovado" and not (self.by and self.on):
            raise ValueError("caso aprovado precisa de quem aprovou e quando")
        return self


class GoldenCase(_Strict):
    id: str = Field(pattern=r"^GD-\d{3}$")
    version: int = Field(ge=1)
    agent: Agent
    input: dict[str, Any]
    evidence: str = Field(min_length=1)
    expected: dict[str, Any]
    justification: str = Field(min_length=10)
    origin: Origin
    approval: CaseApproval
    split: Literal["desenvolvimento", "avaliacao"]

    @model_validator(mode="after")
    def _origin_rules(self) -> GoldenCase:
        if self.origin == "politica_aprovada" and self.approval.state != "aprovado":
            raise ValueError("caso de política aprovada precisa citar a aprovação")
        return self

    def effective_approval(self) -> Literal["aprovado", "pendente"]:
        """Aprovação só vale para a versão aprovada (nunca reaproveitada em outra versão)."""
        a = self.approval
        if a.state == "aprovado" and a.approved_version not in (None, self.version):
            return "pendente"
        return a.state


class GoldenFile(_Strict):
    schema_version: Literal["1.0"] = "1.0"
    dataset_version: str
    cases: list[GoldenCase]

    @model_validator(mode="after")
    def _unique(self) -> GoldenFile:
        dup = [k for k, n in Counter(c.id for c in self.cases).items() if n > 1]
        if dup:
            raise ValueError(f"IDs repetidos: {dup}")
        return self


class CaseResult(_Strict):
    id: str
    agent: Agent
    split: str
    origin: Origin
    approval: Literal["aprovado", "pendente"]
    outcome: Literal["passou", "falhou", "nao_executado"]
    detail: str


class GoldenReport(_Strict):
    kind: Literal["golden"] = "golden"
    dataset_version: str
    splits: list[str]
    held_out_used: bool
    results: list[CaseResult]
    scored_passed: int
    scored_total: int
    pending_passed: int
    pending_total: int
    not_run: int


# ------------------------------------------------------------------ avaliadores


def _analysis(case: GoldenCase, llm: StructuredLLM | None) -> tuple[bool | None, str]:
    if case.agent == "analise_semantica" and llm is None:
        return None, "precisa de IA (rode com IA ligada)"
    report = spec_analyzer.analyze(
        parse_text(case.input["spec"]), llm if case.agent == "analise_semantica" else None
    )
    exp = case.expected
    problems: list[str] = []
    codes = {a.code for a in report.alerts}
    if "blocked_criteria" in exp and sorted(report.blocked_criteria) != sorted(
        exp["blocked_criteria"]
    ):
        problems.append(f"bloqueados {report.blocked_criteria} != {exp['blocked_criteria']}")
    for cid in exp.get("blocked_include", []):
        if cid not in report.blocked_criteria:
            problems.append(f"{cid} deveria estar bloqueado")
    for cid in exp.get("not_blocked", []):
        if cid in report.blocked_criteria:
            problems.append(f"{cid} não deveria estar bloqueado")
    for code in exp.get("codes_present", []):
        if code not in codes:
            problems.append(f"falta o alerta {code}")
    for code in exp.get("codes_absent", []):
        if code in codes:
            problems.append(f"alerta indevido {code}")
    return not problems, "; ".join(problems) or "ok"


def _operator(case: GoldenCase) -> tuple[bool, str]:
    fn = OPERATORS[SpecOperator(case.input["operator"])]
    got = [m for m, _ in fn(case.input["text"])]
    exp = case.expected
    if "contains" in exp:
        missing = [t for t in exp["contains"] if t not in got]
        return not missing, f"faltou {missing}; gerado {got}" if missing else "ok"
    if exp.get("empty"):
        return not got, f"devia gerar nada; gerou {got}" if got else "ok"
    return False, "caso sem expectativa reconhecida"


def _outcome(v: str) -> TestOutcome:
    return TestOutcome(v)


def _classification(case: GoldenCase) -> tuple[bool, str]:
    i = case.input
    mutant = SpecMutant(
        id="SM-GOLD",
        requirement_id="RF-001",
        criterion_id=i["criterion_id"],
        operator=SpecOperator.IA,
        original_text="original",
        mutated_text="mutado",
    )
    run = {t: _outcome(o) for t, o in i["run"].items()}
    errors = (
        [StepError(step="execucao", code="tempo_esgotado", message="x")] if i.get("timeout") else []
    )
    report = ExecutionReport(
        adapter="golden",
        command=["golden"],
        exit_code=0,
        results=[
            TestResult(
                test_id=t,
                name=t,
                outcome=o,
                message=None if o is TestOutcome.PASSED else "x",
            )
            for t, o in run.items()
        ],
        global_success=False,
        errors=errors,
    )
    eq = (
        Equivalence(mutation_id="SM-GOLD", justification="j" * 25, evidence="e")
        if i.get("equivalence")
        else None
    )
    verdict = classify(
        mutant, {t: _outcome(o) for t, o in i["baseline"].items()}, i["criteria"], report, eq
    )
    status = verdict.get("status")
    got = {
        "status": status.value if isinstance(status, MutationStatus) else None,
        "invalid_reason": getattr(verdict.get("invalid_reason"), "value", None),
    }
    want = {k: case.expected.get(k) for k in ("status", "invalid_reason")}
    return got == want, f"obtido {got}; esperado {want}"


def _score(case: GoldenCase) -> tuple[bool, str]:
    i = case.input
    _, display = compute_score(i["killed"], i["survived"], i.get("reference_ok", True))
    return display == case.expected["display"], f"obtido {display}"


def evaluate_case(case: GoldenCase, llm: StructuredLLM | None) -> tuple[bool | None, str]:
    if case.agent in ("analise_estrutural", "analise_semantica"):
        return _analysis(case, llm)
    if case.agent == "operador_spec":
        return _operator(case)
    if case.agent == "classificacao_mutacao_spec":
        return _classification(case)
    return _score(case)


def load(path: Path) -> GoldenFile:
    return GoldenFile.model_validate(json.loads(path.read_text(encoding="utf-8")))


def run_golden(
    data: GoldenFile, llm: StructuredLLM | None, *, include_held_out: bool = False
) -> GoldenReport:
    splits = ["desenvolvimento", "avaliacao"] if include_held_out else ["desenvolvimento"]
    results: list[CaseResult] = []
    for case in data.cases:
        if case.split not in splits:
            continue
        try:
            ok, detail = evaluate_case(case, llm)
        except Exception as exc:  # o caso falha; o SDQE segue para os outros
            ok, detail = False, f"{type(exc).__name__}: {exc}"[:300]
        outcome: Literal["passou", "falhou", "nao_executado"] = (
            "nao_executado" if ok is None else ("passou" if ok else "falhou")
        )
        results.append(
            CaseResult(
                id=case.id,
                agent=case.agent,
                split=case.split,
                origin=case.origin,
                approval=case.effective_approval(),
                outcome=outcome,
                detail=detail,
            )
        )
    run = [r for r in results if r.outcome != "nao_executado"]
    scored = [r for r in run if r.approval == "aprovado"]
    pending = [r for r in run if r.approval == "pendente"]
    return GoldenReport(
        dataset_version=data.dataset_version,
        splits=splits,
        held_out_used=include_held_out,
        results=results,
        scored_passed=sum(r.outcome == "passou" for r in scored),
        scored_total=len(scored),
        pending_passed=sum(r.outcome == "passou" for r in pending),
        pending_total=len(pending),
        not_run=sum(r.outcome == "nao_executado" for r in results),
    )


def summarize_golden(report: GoldenReport) -> str:
    lines = [
        f"Golden Dataset {report.dataset_version} · divisões: {', '.join(report.splits)}"
        + (" (inclui a divisão reservada)" if report.held_out_used else ""),
        f"Casos aprovados: {report.scored_passed} de {report.scored_total} passaram",
        f"Casos pendentes de aprovação (não contam): {report.pending_passed} de "
        f"{report.pending_total} passaram",
        f"Não executados: {report.not_run}",
    ]
    lines += [
        f"  {r.id} [{r.agent}, {r.origin}, {r.approval}] {r.outcome}: {r.detail[:160]}"
        for r in report.results
        if r.outcome != "passou"
    ]
    return "\n".join(lines)
