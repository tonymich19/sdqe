"""Agente 3 — Executor de Testes (RF03). Lógica programada, sem IA."""

from __future__ import annotations

import re
import unicodedata

from sdqe.adapters.base import TechAdapter
from sdqe.agents.test_generator import manual_header, settings_sha
from sdqe.approvals import criterion_sha
from sdqe.contracts import (
    ExecutionReport,
    ManualExecutionReport,
    ManualResult,
    SpecDocument,
    StepError,
)
from sdqe.project import Project


def execute(project: Project, adapter: TechAdapter) -> ExecutionReport:
    paths = [p for p in project.test_paths if project.inside(p).exists()]
    if not paths:
        return ExecutionReport(
            adapter=adapter.name,
            command=[],
            exit_code=None,
            results=[],
            expected_files=project.test_paths,
            global_success=False,
            errors=[
                StepError(
                    step="execucao",
                    code="sem_testes",
                    message="nenhum diretório de testes existe ainda",
                )
            ],
        )
    return adapter.run(project.root, paths)


# ---------------------------------------------------------------- roteiros manuais
# Os testes manuais dependem de execução humana. O SDQE não executa nada aqui: só lê o
# que a pessoa registrou no roteiro e confere se há evidência. Os resultados ficam num
# relatório separado da execução automática (kind ``manual_execution``).

_FIELD = re.compile(r"^-\s*(?P<key>[^:]+):[ \t]*(?P<value>.*)$", re.M)
_KEYS = {
    "situacao": "status",
    "resultado observado": "observed",
    "evidencia": "evidence",
    "ambiente usado": "environment",
    "executado por": "executed_by",
    "data": "executed_at",
}


def _fields(text: str) -> dict[str, str]:
    part = text.split("## Execução", 1)
    out: dict[str, str] = {}
    if len(part) < 2:
        return out
    for m in _FIELD.finditer(part[1]):
        key = unicodedata.normalize("NFKD", m["key"]).encode("ascii", "ignore").decode()
        name = _KEYS.get(key.strip().lower())
        if name:
            out[name] = m["value"].strip()
    return out


def read_manual(project: Project, doc: SpecDocument) -> ManualExecutionReport:
    current = {c.id: criterion_sha(r.id, c) for r, c in doc.all_criteria()}
    results: list[ManualResult] = []
    base = project.manual_dir
    for path in sorted(base.glob("CA-*.md")) if base.is_dir() else []:
        header = manual_header(path)
        if header is None:
            continue
        cid = str(header.get("criterion", ""))
        if cid not in current:
            continue
        rel = path.relative_to(project.root).as_posix()
        f = _fields(path.read_text(encoding="utf-8"))
        status_raw = unicodedata.normalize("NFKD", f.get("status", "")).lower()
        values = {
            k: f.get(k) or None
            for k in ("observed", "evidence", "environment", "executed_by", "executed_at")
        }
        wanted = settings_sha(project.config.manual_settings.get(cid))
        if (
            header.get("criterion_sha256") != current[cid]
            or header.get("settings_sha256") != wanted
        ):
            results.append(
                ManualResult(
                    criterion_id=cid,
                    path=rel,
                    status="desatualizado",
                    message="o critério ou a configuração de execução mudou depois deste "
                    "roteiro; execute de novo",
                    **values,
                )
            )
            continue
        if status_raw.startswith(("passou", "falhou")):
            missing = [
                label
                for key, label in (
                    ("observed", "resultado observado"),
                    ("evidence", "evidência"),
                    *([("environment", "ambiente usado")] if wanted else []),
                    ("executed_by", "executado por"),
                )
                if not values[key]
            ]
            if missing:
                results.append(
                    ManualResult(
                        criterion_id=cid,
                        path=rel,
                        status="invalido",
                        message="resultado sem " + ", ".join(missing),
                        **values,
                    )
                )
            else:
                results.append(
                    ManualResult(
                        criterion_id=cid,
                        path=rel,
                        status="passou" if status_raw.startswith("passou") else "falhou",
                        **values,
                    )
                )
        else:
            results.append(ManualResult(criterion_id=cid, path=rel, status="pendente", **values))
    return ManualExecutionReport(results=results)
