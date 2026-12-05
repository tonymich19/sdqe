# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~00:00 UTC)

- Branch `claude/project-thread-hogd83`, PR #7 em rascunho para `main` (sem merge).
- M0–M4 concluídas (M1 salvo a adjudicação do Golden v2).

## Próxima ação concreta

1. M5: geração por obrigação (tirar o interino DEC-08.5: critério parcial recebe testes só
   das obrigações liberadas), cobertura por obrigação com extensão × maturidade (REQ-13,
   AC-110..114), denominador sem não aplicáveis, `--exigir-oficial` (AC-073),
   compatibilidade de relatórios e `indicators.v1` (AC-180..182).
2. M6: segurança (AC-150..153: instrução no documento, resposta fora do contrato, segredos no
   caminho novo), regressões AC-002, pacote AC-190; IA real com CLI 2.1.336 (DEC-05).
3. M7: runner do Golden v2 (AC-161) e benchmark (AC-170..172), depois da adjudicação (HD-05).

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
