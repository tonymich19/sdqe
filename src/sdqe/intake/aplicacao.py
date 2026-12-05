"""Liga a entrada de documentos ao ciclo (REQ-03, REQ-04, REQ-05).

* A spec do ``sdqe.json`` é sempre a fonte ``spec`` (``define_comportamento``); as demais vêm
  de ``sources[]``. O relatório guarda todas, com o SHA-256.
* O tipo efetivo (declarado ou sugerido) escolhe o perfil. Tipo sem verificações funcionais não
  recebe alertas de RF/CA nem vai para a IA; tipo que não pode liberar fica todo bloqueado,
  com o alerta ``TIPO_FORA_DO_ESCOPO``. Nada aqui libera o que a análise bloqueou.
* Perdas de conversão ficam em ``intake.suspected_losses``, fora dos alertas da spec.
"""

from __future__ import annotations

from pathlib import Path

from sdqe.contracts import (
    Alert,
    AnalysisReport,
    IntakeInfo,
    IntakeLoss,
    IntakeSource,
    Location,
    Severity,
    SpecDocument,
)
from sdqe.intake.classificacao import AnalysisProfile, classify, profile
from sdqe.intake.fontes import SourceDecl, SourceRegistry, register_sources
from sdqe.intake.normalizacao import normalize, parse_by_type
from sdqe.project import Project
from sdqe.spec.parser import ParseResult

SCHEMA_VERSION = "1.2"


def parse_spec_text(project: Project, text: str, path: str | None = None) -> ParseResult:
    """A spec do projeto lida conforme o tipo efetivo (Gherkin e caso manual inclusos)."""
    cls = classify(text, project.config.document_type)
    return parse_by_type(text, cls.effective, path or project.config.spec)


def read_spec(project: Project, path: Path | None = None) -> ParseResult:
    """Lê a spec do projeto (ou outra versão dela, como o snapshot) pelo tipo efetivo."""
    target = path or project.spec_path
    text = target.read_text(encoding="utf-8")
    return parse_spec_text(project, text, str(target) if path else None)


def build_intake(
    project: Project, spec_text: str
) -> tuple[IntakeInfo, AnalysisProfile, SourceRegistry]:
    cfg = project.config
    cls = classify(spec_text, cfg.document_type)
    prof = profile(cls.effective)
    spec_decl = SourceDecl(
        id="spec",
        path=cfg.spec,
        type=cls.effective,  # type: ignore[arg-type]  # os tipos de documento são SourceType
        purpose="especificação aprovada: define o comportamento esperado",
        authority="define_comportamento",
    )
    registry = register_sources(project.root, [spec_decl, *cfg.sources])
    norm = normalize(spec_text, cls.effective, source_id="spec", path=cfg.spec)
    info = IntakeInfo(
        declared_type=cls.declared,
        suggested_type=cls.suggested,
        effective_type=cls.effective,
        markers=cls.markers,
        functional_checks=prof.functional_checks,
        may_release=prof.may_release,
        sources=[IntakeSource(**s.model_dump()) for s in registry.sources],
        suspected_losses=[
            IntakeLoss(line=p.line, reason=p.reason, excerpt=p.excerpt)
            for p in norm.suspected_losses
        ],
        limitations=norm.limitations,
    )
    return info, prof, registry


def apply_profile(
    report: AnalysisReport, info: IntakeInfo, prof: AnalysisProfile, doc: SpecDocument
) -> AnalysisReport:
    update: dict[str, object] = {"intake": info, "schema_version": SCHEMA_VERSION}
    if not prof.functional_checks or not prof.may_release:
        out_of_scope = Alert(
            id="AL-000",
            severity=Severity.WARNING,
            code="TIPO_FORA_DO_ESCOPO",
            message=f"Documento do tipo '{info.effective_type}': fora do escopo de geração de "
            "testes. Nenhum critério é liberado; declare outro tipo em 'document_type' se a "
            "classificação estiver errada.",
            location=Location(line=1),
            source="estrutural",
        )
        alerts = report.alerts if prof.functional_checks else []
        if not prof.functional_checks:
            update |= {"questions": [], "cause_groups": []}
        reason = "tipo_fora_do_escopo"
        update |= {
            "criterion_decisions": [
                c.model_copy(update={"decision": "bloqueado", "reasons": [*c.reasons, reason]})
                for c in report.criterion_decisions
            ],
            "obligations": [
                o.model_copy(update={"decision": "bloqueado", "reasons": [*o.reasons, reason]})
                for o in report.obligations
            ],
            "partially_released_criteria": [],
            "alerts": [out_of_scope, *alerts],
            "blocked_requirements": [r.id for r in doc.requirements],
            "blocked_criteria": [c.id for _, c in doc.all_criteria()],
        }
    return report.model_copy(update=update).with_findings()
