"""Etapa 2: valida Python -> Claude Code CLI -> Pydantic com chamadas reais.

Uso: python scripts/validar_integracao_cli.py [saida.json]
Registra, para cada caso, o resultado obtido (inclusive erros e saída inesperada).
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from typing import Literal

from pydantic import BaseModel, field_validator

from sdqe.llm.claude_cli import ClaudeCLI, LLMError


class Eco(BaseModel):
    status: Literal["ok"]
    numero: int


class EcoPar(BaseModel):
    numero: int

    @field_validator("numero")
    @classmethod
    def par(cls, v: int) -> int:
        if v % 2:
            raise ValueError("numero precisa ser par")
        return v


class AlertaSimples(BaseModel):
    severidade: Literal["Critical", "Warning", "Info"]
    criterio: str
    motivo: str


class Revisao(BaseModel):
    alertas: list[AlertaSimples]


SPEC = """## RF-001 — Prazo de entrega
### Descrição
A entrega deve ser rápida.
### Critérios de aceite
- CA-001: Ao confirmar o pedido, a entrega deve ocorrer em prazo razoável.
"""


def caso(nome: str, cli: ClaudeCLI, prompt: str, modelo: type[BaseModel]) -> dict[str, object]:
    t = time.monotonic()
    try:
        r = cli.ask(prompt, modelo, task=nome)
        out: dict[str, object] = {"ok": True, "resposta": r.model_dump()}
    except LLMError as e:
        out = {
            "ok": False,
            "erro": e.code,
            "mensagem": e.message,
            "detalhe": (e.detail or "")[:600],
        }
    out["caso"] = nome
    out["segundos"] = round(time.monotonic() - t, 2)
    out["tentativas"] = len([c for c in cli.calls if c.task == nome])
    return out


def main() -> None:
    versao = subprocess.run(["claude", "--version"], capture_output=True, text=True, check=False)
    resultados = [
        caso("1_sucesso", ClaudeCLI(retries=0), 'Responda status "ok" e numero 42.', Eco),
        caso(
            "2_pydantic_mais_estrito_que_schema",
            ClaudeCLI(retries=0),
            "Responda com numero igual a 7.",
            EcoPar,
        ),
        caso("3_tempo_esgotado", ClaudeCLI(retries=0, timeout_s=0.5), "Responda 1.", EcoPar),
        caso("4_executavel_ausente", ClaudeCLI(executable="claude-inexistente"), "x", Eco),
        caso(
            "5_modelo_inexistente",
            ClaudeCLI(retries=0, model="modelo-que-nao-existe"),
            "Responda status ok e numero 1.",
            Eco,
        ),
        caso(
            "6_revisao_de_especificacao",
            ClaudeCLI(retries=0),
            "Revise a especificação abaixo e aponte problemas que impeçam um teste confiável "
            "(Critical), ambiguidades (Warning) ou sugestões (Info).\n\n" + SPEC,
            Revisao,
        ),
    ]
    rel = {
        "claude_version": versao.stdout.strip(),
        "python": sys.version.split()[0],
        "casos": resultados,
    }
    destino = sys.argv[1] if len(sys.argv) > 1 else "validacao-cli.json"
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(rel, f, ensure_ascii=False, indent=2)
    print(json.dumps(rel, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
