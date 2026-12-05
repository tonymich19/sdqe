# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py tests/unit/test_cobertura_obrigacoes.py tests/unit/test_compat_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~04:45 UTC)

- Rodada 4 (DEC-15, HUM-016) feita: MUD-01..06 com TDD, congelada em ec41aac e medida na IA
  real uma única vez: placar oficial 6/13, 23/10/0 nos 33 dev, todas conservadoras.
- `FINAL_REPORT.md`: NO-GO com os impedimentos restantes. Reservada não executada.
- Sem quinta rodada automática (ordem do Tony de 04:00 UTC).

## Próxima ação concreta

Esperar o Tony: HD-11 (pendências depois da rodada 4), aprovação dos 20 casos dev restantes,
revisão das 13 reservadas sem mostrar ao Claude; só então a reservada uma vez sobre ec41aac e
o benchmark. Nenhuma mudança de código sem nova autorização explícita.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
