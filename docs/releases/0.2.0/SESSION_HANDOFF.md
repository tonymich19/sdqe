# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (04/12/2026, ~23:45 UTC)

- Branch `claude/project-thread-hogd83`, PR #7 em rascunho para `main` (sem merge).
- M0–M3 concluídas (M1 salvo a adjudicação do Golden v2). Motor em `src/sdqe/semantica/`.

## Próxima ação concreta

1. M4: revisor independente (REQ-10, HUM-013: mesmo modelo, outra sessão isolada, sem ver a
   decisão inicial, teto `llm.revisao.max_chamadas` = 20), deduplicação por causa (REQ-11),
   perguntas específicas a partir de `semantic_problems` e alertas (REQ-12), reaproveitamento
   só de decisões humanas (REQ-16, HUM-011). AC-080..084, 090..092, 100..105, 140..143.
2. M5: geração por obrigação (tirar o interino DEC-08.5), cobertura por obrigação,
   denominador sem não aplicáveis, `--exigir-oficial` (AC-073).
3. M7: runner do Golden v2 com `--incluir-reservada` (AC-161), depois da adjudicação (HD-05).

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
