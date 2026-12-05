# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py tests/unit/test_cobertura_obrigacoes.py tests/unit/test_compat_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~00:55 UTC)

- Branch `claude/project-thread-hogd83`, PR #7 em rascunho para `main` (sem merge).
- M0–M6 concluídas (M6 sem a IA real: CLI do container sem login); M7 com as ferramentas prontas
  (runner do Golden v2, métricas do benchmark), sem medição real (M1 salvo a adjudicação do Golden v2).

## Próxima ação concreta

1. IA real pendente (AC-153, HIST-008, Golden e benchmark): precisa de um ambiente com o CLI
   2.1.336 autenticado. Teste: `SDQE_LIVE=1 SDQE_LIVE_CLI=<prefixo>/node_modules/.bin/claude
   pytest -m live tests/integration/test_live_cli.py`.
2. M7 real: congelar entradas (`evidence/m7/congeladas.txt`), rodar `sdqe golden --com-ia`
   (desenvolvimento) e `sdqe benchmark` na baseline 864b61b e na candidata; reservada uma vez
   só, depois da adjudicação (HD-05). Pedido ao Tony em 05/12 ~00:35 UTC: onde rodar a IA real.
3. M8: relatório final com GO/NO-GO (sem merge/tag/release).

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
