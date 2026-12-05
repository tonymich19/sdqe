# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py tests/unit/test_cobertura_obrigacoes.py tests/unit/test_compat_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~00:15 UTC)

- Branch `claude/project-thread-hogd83`, PR #7 em rascunho para `main` (sem merge).
- M0–M5 concluídas (M1 salvo a adjudicação do Golden v2).

## Próxima ação concreta

1. M6: segurança (AC-150..153: instrução no documento, resposta fora do contrato, segredos no
   caminho novo), regressões AC-002, pacote AC-190; IA real com CLI 2.1.336 (DEC-05).
2. M7: runner do Golden v2 (AC-161) e benchmark (AC-170..172), depois da adjudicação (HD-05).
3. M8: relatório final com GO/NO-GO (sem merge/tag/release).

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
