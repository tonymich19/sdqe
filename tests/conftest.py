from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

import pytest
from pydantic import BaseModel

from sdqe.llm.claude_cli import LLMError

FIXTURES = Path(__file__).parent / "fixtures"
T = TypeVar("T", bound=BaseModel)


class FakeLLM:
    """LLM simulado: respostas roteirizadas por tarefa, validadas pelo mesmo modelo Pydantic."""

    def __init__(self, handlers: dict[str, Callable[[str], Any]] | None = None) -> None:
        self.handlers = handlers or {}
        self.prompts: list[tuple[str, str]] = []

    def ask(self, prompt: str, response_model: type[T], *, task: str) -> T:
        self.prompts.append((task, prompt))
        key = next((k for k in self.handlers if task == k or task.startswith(k + ":")), None)
        if key is None:
            raise LLMError("sem_roteiro", f"tarefa sem resposta simulada: {task}")
        value = self.handlers[key](prompt) if callable(self.handlers[key]) else self.handlers[key]
        if isinstance(value, LLMError):
            raise value
        if task == "analise_semantica" and isinstance(value, dict) and "criteria" not in value:
            # Roteiros antigos só listam achados: os critérios não citados são avaliados
            # como claros (resultado literal, sem termo indefinido, sem contradição).
            spec = json.loads(prompt.split("ESPECIFICAÇÃO:", 1)[1])
            value = {
                **value,
                "criteria": [
                    {
                        "criterion_id": c["id"],
                        "result_excerpt": c["texto"],
                        "undefined_terms": [],
                        "contradicts": [],
                    }
                    for r in spec
                    for c in r["criterios"]
                ],
            }
        return response_model.model_validate(value)


@pytest.fixture
def fake_llm() -> type[FakeLLM]:
    return FakeLLM


@pytest.fixture
def app_python(tmp_path: Path) -> Path:
    dst = tmp_path / "app_python"
    shutil.copytree(FIXTURES / "app_python", dst)
    return dst


@pytest.fixture
def app_ts(tmp_path: Path) -> Path:
    dst = tmp_path / "app_ts"
    shutil.copytree(FIXTURES / "app_ts", dst)
    return dst
