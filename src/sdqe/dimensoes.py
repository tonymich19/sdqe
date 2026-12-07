"""Dimensões avaliadas ou não num ciclo (experimento ``--sem-analise-semantica``, NS-03/NS-04).

Experimental (benchmark de 07/12/2026, docs/experimentos/semantica-opcional/). Só é gravado
quando a análise semântica foi desligada de propósito; o ciclo padrão não muda. Dimensão
desligada fica ``nao_avaliada``: o SDQE não simula o resultado nem a dá por aprovada.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Literal

from pydantic import BaseModel, ConfigDict

DimensionState = Literal["avaliada", "nao_avaliada", "nao_aplicavel", "nao_solicitada", "falhou"]

MODE_NO_SEMANTIC: Literal["sem_analise_semantica"] = "sem_analise_semantica"
FLAG = "--sem-analise-semantica"
GATE_REASON = "dimensao_nao_avaliada"
SEMANTIC = ("analise_semantica", "decomposicao_semantica", "revisao_semantica")
_SEMANTIC_LABELS = {
    "analise_semantica": "Análise semântica por IA",
    "decomposicao_semantica": "Decomposição semântica em obrigações",
    "revisao_semantica": "Revisão semântica por IA (revisor)",
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Dimension(_Strict):
    id: str
    label: str
    state: DimensionState
    reason: str


class DimensionsReport(_Strict):
    schema_version: Literal["0.1-experimental"] = "0.1-experimental"
    kind: Literal["dimensions"] = "dimensions"
    mode: Literal["sem_analise_semantica"] = MODE_NO_SEMANTIC
    dimensions: list[Dimension]

    def not_evaluated(self) -> list[str]:
        return sorted(d.id for d in self.dimensions if d.state == "nao_avaliada")

    def evaluated(self) -> list[str]:
        return [d.id for d in self.dimensions if d.state == "avaliada"]


_STEP_DIMS = (
    ("validacao_estrutural", "Validação estrutural", "analysis"),
    ("impacto_mudanca", "Change Impact Analysis", "impact"),
    ("geracao_testes", "Geração de testes por IA", "generation"),
    ("execucao_testes", "Execução de testes", "execution"),
    ("cobertura_criterios", "Specification Compliance (cobertura por critério)", "coverage"),
    ("rastreabilidade", "Rastreabilidade critério → teste", "coverage"),
    ("mutacao_codigo", "Code Mutation Testing", "mutation"),
)
_FROM_STEP: dict[str, DimensionState] = {
    "ok": "avaliada",
    "parcial": "avaliada",
    "falhou": "falhou",
    "bloqueado": "falhou",
    "pulado": "nao_solicitada",
    "nao_aplicavel": "nao_aplicavel",
}


def build(steps: Mapping[str, str], *, has_prd: bool) -> DimensionsReport:
    """Dimensões do ciclo com a análise semântica desligada (estado lido das etapas)."""
    dims = [
        Dimension(
            id=k,
            label=_SEMANTIC_LABELS[k],
            state="nao_avaliada",
            reason=f"desativada por {FLAG} (modo experimental); resultado não simulado",
        )
        for k in SEMANTIC
    ]
    dims.append(
        Dimension(
            id="comparacao_semantica_prd",
            label="Comparação semântica spec × PRD",
            state="nao_avaliada" if has_prd else "nao_aplicavel",
            reason=f"desativada por {FLAG}" if has_prd else "projeto sem PRD",
        )
    )
    for did, label, step in _STEP_DIMS:
        raw = steps.get(step)
        state: DimensionState = _FROM_STEP.get(raw or "pulado", "nao_solicitada")
        if step == "analysis" and raw == "parcial":
            state = "avaliada"  # a parte estrutural concluiu; a semântica está acima
        reason = f"etapa {step}: {raw}" if raw else f"etapa {step} não executada neste ciclo"
        dims.append(Dimension(id=did, label=label, state=state, reason=reason))
    dims.append(
        Dimension(
            id="mutacao_especificacao",
            label="Specification Mutation Testing",
            state="nao_solicitada",
            reason="comando separado (sdqe mutar-spec); não depende da análise semântica",
        )
    )
    return DimensionsReport(dimensions=dims)
