"""Agente 3 — Executor de Testes (RF03). Lógica programada, sem IA."""

from __future__ import annotations

from sdqe.adapters.base import TechAdapter
from sdqe.contracts import ExecutionReport, StepError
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
