# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_rastreabilidade_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (04/12/2026, ~22:45 UTC)

- Branch `claude/project-thread-hogd83`, PR em rascunho aberto para `main` (sem merge).
- M0 concluída; M1 com documentos prontos e o pedido único de decisões (HD-01..HD-06) enviado ao
  Tony na thread "Implementar SDQE 0.2.0".
- Nenhum arquivo de `src/` foi alterado.

## Próxima ação concreta

1. Golden v2 feito (41 casos, proposta). Falta adjudicação (HD-05) e o runner (AC-161, M3).
2. M2 em andamento: classificação, fontes e normalização prontos (unidade). Próximo: `sources[]`
   e `document_type` no `sdqe.json` (project.py), registro das fontes e da classificação no
   manifest/analysis 1.2, perfis aplicados na análise (AC-012..014), e análise cruzada (M3).
3. HD-01..HD-06 aprovadas (HUM-010..015, 04/12 22:52 UTC) e registradas na matriz. M3 pode
   aplicar o bloqueio por obrigação; M4 o revisor e o reuso só de decisões humanas.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
