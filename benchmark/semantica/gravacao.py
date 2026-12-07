"""Gravador e reprodutor de chamadas à IA (ablação de regras sem nova chamada paga)."""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from typing import Any, TypeVar

from pydantic import BaseModel

from sdqe.llm.claude_cli import StructuredLLM

T = TypeVar("T", bound=BaseModel)


def sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


class ChamadaNaoGravada(LookupError):
    """O reprodutor recebeu uma chamada que não está na gravação (prompt diferente)."""


class Gravador:
    def __init__(self, llm: StructuredLLM) -> None:
        self.llm = llm
        self.registros: list[dict[str, Any]] = []

    def ask(self, prompt: str, response_model: type[T], *, task: str) -> T:
        t0 = time.monotonic()
        r = self.llm.ask(prompt, response_model, task=task)
        self.registros.append(
            {
                "task": task,
                "prompt_sha256": sha(prompt),
                "modelo_resposta": response_model.__name__,
                "resposta": r.model_dump(mode="json"),
                "duracao_s": round(time.monotonic() - t0, 3),
            }
        )
        return r


class Reprodutor:
    """Responde pela gravação; chamadas repetidas iguais saem na ordem gravada."""

    def __init__(self, registros: list[dict[str, Any]]) -> None:
        self._filas: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for reg in registros:
            self._filas[(reg["task"], reg["prompt_sha256"])].append(reg)

    def ask(self, prompt: str, response_model: type[T], *, task: str) -> T:
        fila = self._filas.get((task, sha(prompt)))
        if not fila:
            raise ChamadaNaoGravada(f"{task}: prompt não gravado")
        reg = fila.pop(0)
        return response_model.model_validate(reg["resposta"])
