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

1. **Golden v2** (`golden/semantica-v2.json`, DEC-07): ~60 casos sintéticos cobrindo as 29
   categorias do §21, com os 9 campos; `origin: proposta_ia`, `approval.state: nao_aprovado`;
   split desenvolvimento/reservada. Escrever junto `tests/unit/test_golden_020.py` (AC-160..163)
   e ligar o formato ao `sdqe golden` sem alterar `golden/casos.json`.
2. Depois, M2 sem esperar HD-03: classificação documental, normalização, registro de fontes com
   autoridade `contexto`.
3. Quando o Tony responder: registrar cada resposta como HUM-0xx em `DECISIONS.md`, atualizar
   `human_review_status` na matriz e o `RELEASE_GATE.md`.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
