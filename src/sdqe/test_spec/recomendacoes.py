"""P1 — Test Recommendations (D-TS-05): manuais, exploratórias, E2E e lacunas de cobertura.

Determinístico, sem IA. Lê a Test Spec e os artefatos das últimas execuções (análise, cobertura e
mutação) e só aponta: recomendação não é aprovação nem cobertura e não muda o código de saída.
Cada item diz o critério, o cenário quando houver, o motivo e o artefato de origem (Art. VII).
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from sdqe.contracts import (
    AnalysisReport,
    CoverageReport,
    Envelope,
    MutationReport,
    MutationStatus,
    SpecDocument,
    TestOutcome,
)
from sdqe.project import Project
from sdqe.test_spec import FUNCTIONAL_BEHAVIORS, _id_key, load, review_states

T = TypeVar("T", bound=BaseModel)
Kind = Literal["manual", "exploratorio", "e2e", "lacuna"]
_OPEN_ALERTS = {"FRONTEIRA_ABERTA", "DETALHE_EM_ABERTO"}


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Kind
    code: str
    criterion_id: str | None = None
    scenario_id: str | None = None
    message: str
    source: str = Field(description="artefato que originou a recomendação")


class RecommendationsReport(Envelope):
    kind: Literal["recommendations"] = "recommendations"
    spec_sha256: str
    sources: dict[str, str] = Field(default={}, description="artefato -> caminho lido")
    notes: list[str] = Field(default_factory=list)
    items: list[Recommendation] = Field(default_factory=list)


def _latest(project: Project, name: str, model: type[T]) -> tuple[T | None, str | None]:
    runs = project.state_dir / "runs"
    found = [d / f"{name}.json" for d in runs.iterdir()] if runs.is_dir() else []
    found = [p for p in found if p.is_file()]
    if not found:
        return None, None
    path = max(found, key=lambda p: (p.parent.name[:16], p.stat().st_mtime_ns))
    rel = path.relative_to(project.root).as_posix()
    try:
        return model.model_validate_json(path.read_text(encoding="utf-8")), rel
    except ValidationError:
        return None, rel


def recommend(project: Project, spec: SpecDocument) -> RecommendationsReport:  # noqa: PLR0915
    rep = RecommendationsReport(spec_sha256=spec.sha256)
    items = rep.items
    ts_file = project.config.test_spec.file
    ts = load(project)
    states = review_states(project, spec)
    kinds = {c.id: r.kind for r, c in spec.all_criteria()}

    analysis, a_path = _latest(project, "analysis", AnalysisReport)
    if analysis is not None and analysis.spec_sha256 != spec.sha256:
        rep.notes.append(f"análise ignorada: é de outra versão da spec ({a_path})")
        analysis = None
    coverage, c_path = _latest(project, "coverage", CoverageReport)
    if coverage is not None and coverage.spec_sha256 != spec.sha256:
        rep.notes.append(f"cobertura ignorada: é de outra versão da spec ({c_path})")
        coverage = None
    mutation, m_path = _latest(project, "mutation", MutationReport)
    for key, path, value in (
        ("analysis", a_path, analysis),
        ("coverage", c_path, coverage),
        ("mutation", m_path, mutation),
    ):
        if value is not None and path:
            rep.sources[key] = path
    if ts.criteria:
        rep.sources["test_spec"] = ts_file
    if coverage is None:
        rep.notes.append(
            "sem cobertura da spec atual: rode 'sdqe ciclo'. Nenhuma cobertura foi presumida."
        )
    elif not coverage.measured:
        rep.notes.append("a última cobertura não foi medida (nenhum teste executado)")

    by_crit = {
        c.criterion_id: c for r in (coverage.requirements if coverage else []) for c in r.criteria
    }
    blocked = set(analysis.blocked_criteria) if analysis else set()
    blocked |= {
        c.id
        for r, c in spec.all_criteria()
        if analysis is not None and r.id in analysis.blocked_requirements
    }

    # ---------------------------------------------------------------- Test Spec
    for entry in ts.criteria:
        cid = entry.criterion_id
        cov = by_crit.get(cid)
        passed_names = [
            t.name + " " + t.test_id
            for t in (cov.tests if cov else [])
            if t.outcome is TestOutcome.PASSED
        ]
        for s in entry.scenarios:
            if s.strategy == "manual":
                items.append(
                    Recommendation(
                        kind="manual",
                        code="cenario_manual",
                        criterion_id=cid,
                        scenario_id=s.id,
                        message=f"executar manualmente e registrar evidência: {s.title}",
                        source=ts_file,
                    )
                )
            if s.strategy == "exploratorio":
                items.append(
                    Recommendation(
                        kind="exploratorio",
                        code="cenario_exploratorio",
                        criterion_id=cid,
                        scenario_id=s.id,
                        message=f"sessão exploratória: {s.title}",
                        source=ts_file,
                    )
                )
            if s.dimension == "nao_funcional" and s.strategy != "exploratorio":
                items.append(
                    Recommendation(
                        kind="exploratorio",
                        code="risco_nao_funcional",
                        criterion_id=cid,
                        scenario_id=s.id,
                        message=f"explorar o risco não funcional ({s.quality}): {s.title}",
                        source=ts_file,
                    )
                )
            if s.strategy in ("e2e", "api") and not any(s.id in n for n in passed_names):
                items.append(
                    Recommendation(
                        kind="e2e",
                        code=f"sugestao_{s.strategy}",
                        criterion_id=cid,
                        scenario_id=s.id,
                        message=f"automatizar como teste {s.strategy.upper()} (sugestão; o SDQE "
                        f"não gera este teste): {s.title}",
                        source=ts_file,
                    )
                )
        classified = {
            s.behavior
            for s in entry.scenarios
            if s.dimension == "funcional" and s.behavior != "nao_classificado"
        }
        if classified:
            missing = [b for b in FUNCTIONAL_BEHAVIORS if b not in classified]
            if missing:
                items.append(
                    Recommendation(
                        kind="lacuna",
                        code="comportamento_ausente",
                        criterion_id=cid,
                        message="verificar se aplicável (Art. IV), não é defeito: sem cenário de "
                        + ", ".join(missing),
                        source=ts_file,
                    )
                )
        else:
            items.append(
                Recommendation(
                    kind="lacuna",
                    code="test_spec_nao_classificada",
                    criterion_id=cid,
                    message="Test Spec sem comportamento classificado: complete os cenários",
                    source=ts_file,
                )
            )
        state = states.get(cid, "pendente")
        if state != "aprovada":
            items.append(
                Recommendation(
                    kind="lacuna",
                    code=f"test_spec_{state}",
                    criterion_id=cid,
                    message="Test Spec "
                    + ("sem revisão humana" if state == "pendente" else "com aprovação expirada")
                    + ": revisar e aprovar com 'sdqe aprovar-test-spec'",
                    source=project.config.test_spec.approvals_file,
                )
            )

    with_ts = {e.criterion_id for e in ts.criteria}
    for _, c in spec.all_criteria():
        if c.id in blocked:
            items.append(
                Recommendation(
                    kind="lacuna",
                    code="bloqueado_critical",
                    criterion_id=c.id,
                    message="bloqueado por Critical na análise da spec: sem Test Spec e sem "
                    "teste até o esclarecimento",
                    source=a_path or project.config.spec,
                )
            )
        if c.id not in with_ts and c.id not in blocked:
            items.append(
                Recommendation(
                    kind="lacuna",
                    code="sem_test_spec",
                    criterion_id=c.id,
                    message="critério sem Test Spec: rode 'sdqe especificar-testes'",
                    source=project.config.spec,
                )
            )
        if kinds.get(c.id) == "nao_funcional" and c.id not in with_ts and c.id not in blocked:
            items.append(
                Recommendation(
                    kind="exploratorio",
                    code="requisito_nao_funcional",
                    criterion_id=c.id,
                    message="requisito não funcional: incluir na sessão exploratória",
                    source=project.config.spec,
                )
            )

    # ---------------------------------------------------------------- análise
    if analysis is not None and a_path:
        seen: set[tuple[str, str]] = set()
        for a in analysis.alerts:
            acid = a.location.criterion_id
            if a.code in _OPEN_ALERTS and acid and (acid, a.code) not in seen:
                seen.add((acid, a.code))
                items.append(
                    Recommendation(
                        kind="exploratorio",
                        code=a.code.lower(),
                        criterion_id=acid,
                        message=f"explorar o que a spec deixa em aberto: {a.message}",
                        source=a_path,
                    )
                )

    # ---------------------------------------------------------------- cobertura
    if coverage is not None and c_path:
        for exc_id in coverage.exception_criteria:
            items.append(
                Recommendation(
                    kind="exploratorio",
                    code="excecao_humana",
                    criterion_id=exc_id,
                    message="liberado por exceção humana (não é comprovação de qualidade): "
                    "explorar o risco aceito",
                    source=c_path,
                )
            )
        for cid, cov in by_crit.items():
            if cov.kind == "manual" and (
                cov.manual_result is None or cov.manual_result.status != "passou"
            ):
                st = cov.manual_result.status if cov.manual_result else "sem registro"
                items.append(
                    Recommendation(
                        kind="manual",
                        code="roteiro_manual_pendente",
                        criterion_id=cid,
                        message=f"roteiro manual sem resultado aprovado ({st}): executar e "
                        "registrar resultado, evidência e executor",
                        source=c_path,
                    )
                )
            gap = {
                "sem_teste": "sem teste automático",
                "coberto_parcial": "cobertura parcial: " + (cov.note or "casos não escritos"),
                "nao_medido": "não medido: nenhum teste executado",
            }.get(cov.status)
            if gap:
                items.append(
                    Recommendation(
                        kind="lacuna",
                        code=f"cobertura_{cov.status}",
                        criterion_id=cid,
                        message=gap,
                        source=c_path,
                    )
                )
            failed = [t.test_id for t in cov.tests if t.outcome is not TestOutcome.PASSED]
            if failed:
                items.append(
                    Recommendation(
                        kind="lacuna",
                        code="teste_com_falha",
                        criterion_id=cid,
                        message="teste falhou ou não executou: " + ", ".join(failed),
                        source=c_path,
                    )
                )
            if cov.status == "coberto" and cov.origin in ("experimental", "qualificada"):
                items.append(
                    Recommendation(
                        kind="lacuna",
                        code="so_teste_experimental",
                        criterion_id=cid,
                        message=f"coberto só por teste {cov.origin}: revisão humana do teste "
                        "pendente (nunca promovido sozinho)",
                        source=c_path,
                    )
                )

    # ---------------------------------------------------------------- mutação
    if mutation is not None and m_path:
        for m in mutation.mutants:
            if m.status is MutationStatus.SURVIVED:
                items.append(
                    Recommendation(
                        kind="lacuna",
                        code="mutante_sobrevivente",
                        message=f"mutante sobrevivente em {m.file}:{m.line} "
                        f"({m.original} → {m.replacement}): falta asserção que o detecte",
                        source=m_path,
                    )
                )

    order = {"lacuna": 0, "manual": 1, "exploratorio": 2, "e2e": 3}
    rep.items.sort(
        key=lambda i: (order[i.kind], _id_key(i.criterion_id or "~"), i.scenario_id or "", i.code)
    )
    return rep


_TITLES = {
    "lacuna": "Lacunas de cobertura",
    "manual": "Testes manuais recomendados",
    "exploratorio": "Testes exploratórios recomendados",
    "e2e": "Sugestões de automação E2E / API",
}


def render_markdown(rep: RecommendationsReport) -> str:
    lines = [
        "# Recomendações de testes",
        "",
        "Geradas pelo SDQE sem IA, a partir dos artefatos abaixo. Recomendação não é aprovação "
        "nem cobertura.",
        "",
    ]
    lines += [f"- {k}: `{v}`" for k, v in sorted(rep.sources.items())] or ["- nenhum artefato"]
    if rep.notes:
        lines += ["", "**Avisos**", ""] + [f"- {n}" for n in rep.notes]
    for kind, title in _TITLES.items():
        mine = [i for i in rep.items if i.kind == kind]
        lines += ["", f"## {title} ({len(mine)})", ""]
        if not mine:
            lines.append("- nenhuma")
        for i in mine:
            where = " · ".join(x for x in (i.criterion_id, i.scenario_id) if x)
            lines.append(f"- {f'**{where}** — ' if where else ''}{i.message} (`{i.source}`)")
    return "\n".join(lines) + "\n"


def summary_lines(rep: RecommendationsReport, md_path: Path | None) -> list[str]:
    count = {k: sum(1 for i in rep.items if i.kind == k) for k in _TITLES}
    lines = [
        "Recomendações (sem IA; não são aprovação nem cobertura): "
        f"{count['lacuna']} lacuna(s), {count['manual']} manual(is), "
        f"{count['exploratorio']} exploratória(s), {count['e2e']} sugestão(ões) E2E/API."
    ]
    lines += [f"  aviso: {n}" for n in rep.notes]
    if md_path is not None:
        lines.append(f"Relatório: {md_path.as_posix()}")
    return lines
