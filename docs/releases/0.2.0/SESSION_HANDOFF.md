# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_intake.py tests/unit/test_fontes.py tests/unit/test_normalizacao.py tests/integration/test_intake_ciclo.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (04/12/2026, ~23:15 UTC)

- Branch `claude/project-thread-hogd83`, PR #7 em rascunho para `main` (sem merge).
- M0, M1 (salvo adjudicação do Golden v2) e M2 concluídas. HD-01..06 aprovadas (HUM-010..015).

## Próxima ação concreta

1. M3, motor semântico: contrato `Obligation` (ARCHITECTURE.md), decomposição do critério em
   obrigações com trecho conferido (AC-040..044), dimensões independentes (AC-050..055),
   bloqueio por obrigação (HUM-010), conflito/esclarecimento por fonte (AC-031, AC-032, usando
   `SourceRegistry.can_clarify` e `find_excerpt`), gate determinístico e dependências
   (AC-070..072, inclusive o "os demais seguem" do DIV-01), runner do Golden v2 (AC-161).
2. Golden v2 aguarda adjudicação do Tony (HD-05); metas percentuais só depois dela.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
