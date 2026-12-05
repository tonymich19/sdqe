"""Contrato canônico de achados (0.2.0, DEF-ACH-001; pedido do Tony em 05/12/2026).

Um achado do SDQE nasce em um de dois canais: ``alerts`` (análise estrutural e semântica) ou
``semantic_problems`` (validações determinísticas do motor e do revisor). Os consumidores
(relatório, Quality Gate, indicadores, Golden, matriz) leem a lista canônica, para que a
diferença de canal nunca esconda um problema crítico:

* o código é normalizado em minúsculas (``CONTRADICAO`` → ``contradicao``);
* a severidade do alerta é a dele; a do problema vem da tabela fixa abaixo, nunca da IA;
* a origem (``alerta`` ou ``problema``) e a referência ao item original são preservadas.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sdqe.contracts.models import Alert, SemanticProblem

FindingSeverity = Literal["Critical", "Warning", "Info"]

# Severidade de cada código de problema do motor e do revisor. Critical: integridade da
# referência (conflito com fonte declarada, trecho ou valor fabricado). Os demais deixam a
# obrigação pendente ou bloqueada pelo motor, mas não são, sozinhos, defeito da spec.
PROBLEM_SEVERITY: dict[str, FindingSeverity] = {
    "conflito_entre_fontes": "Critical",
    "referencia_fabricada": "Critical",
    "resultado_inventado": "Critical",
    "assincrono_incompleto": "Warning",
    "ciclo_de_dependencias": "Warning",
    "classificacao_incoerente": "Warning",
    "condicao_partida": "Warning",
    "dependencia_inexistente": "Warning",
    "dependencia_parcialmente_bloqueada": "Warning",
    "divergencia_revisor": "Warning",
    "marcador_logico_perdido": "Warning",
    "obrigacao_sem_resultado": "Warning",
    "parte_material_sem_obrigacao": "Warning",
    "perda_de_conversao": "Warning",
    "atomicidade_partida": "Warning",
    "trecho_nao_conferido": "Warning",
    "instancia_sem_distincao": "Warning",
    "exemplo_sem_obrigacao": "Warning",
    "revisao_pulada_teto": "Info",
    "obrigacao_duplicada": "Info",
    "exemplo_repetido": "Info",
}
# Código sem entrada na tabela: Warning, e o achado diz que a severidade é a padrão.
DEFAULT_PROBLEM_SEVERITY: FindingSeverity = "Warning"


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    origin: Literal["alerta", "problema"]
    ref: str
    code: str
    severity: FindingSeverity
    severity_source: Literal["alerta", "tabela", "padrao"]
    requirement_id: str | None = None
    criterion_id: str | None = None
    obligation_id: str | None = None
    message: str


def canonical_findings(
    alerts: Sequence[Alert], problems: Sequence[SemanticProblem]
) -> list[Finding]:
    out = [
        Finding(
            id=f"AC-{i:03d}",
            origin="alerta",
            ref=a.id,
            code=a.code.casefold(),
            severity=a.severity.value,
            severity_source="alerta",
            requirement_id=a.location.requirement_id,
            criterion_id=a.location.criterion_id,
            message=a.message,
        )
        for i, a in enumerate(alerts, 1)
    ]
    for j, p in enumerate(problems, 1):
        sev = PROBLEM_SEVERITY.get(p.code)
        out.append(
            Finding(
                id=f"AC-{len(alerts) + j:03d}",
                origin="problema",
                ref=f"semantic_problems/{j - 1}",
                code=p.code,
                severity=sev or DEFAULT_PROBLEM_SEVERITY,
                severity_source="tabela" if sev else "padrao",
                criterion_id=p.criterion_id,
                obligation_id=p.obligation_id,
                message=p.message,
            )
        )
    return out
