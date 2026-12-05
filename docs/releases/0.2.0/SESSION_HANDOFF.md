# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py tests/unit/test_cobertura_obrigacoes.py tests/unit/test_compat_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~04:10 UTC)

- Rodada 3 (DEC-14) feita, congelada em 0b90477 e medida na IA real: 24/9/0 em 33.
- Decisões de 01:14, 02:14, 03:01 e 03:48 UTC registradas só como proposta (HD-07..HD-10).
  Golden `2026-12-05.v5-proposta`; expectativas novas ainda não medidas na IA real.
- MUD-01..06 (DECISIONS.md) exigem código e autorização de nova rodada.
- `FINAL_REPORT.md`: NO-GO consolidado. Reservada não executada (sem referência aprovada).

## Próxima ação concreta

Esperar o Tony: (1) confirmação explícita de HD-07..HD-10 (só então registrar HUM); (2) se ele
autorizar, rodada 4 restrita a MUD-01..06, congelar, rodada real; (3) revisão humana das 13
reservadas sem mostrar ao Claude; (4) só então a reservada uma vez e o benchmark.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
