# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py tests/unit/test_cobertura_obrigacoes.py tests/unit/test_compat_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~03:40 UTC)

- Branch `claude/project-thread-hogd83` (PR #7 rascunho, sem merge). Rodada 3 excepcional
  autorizada pelo Tony em 05/12 03:01 UTC (exceção ao §29; DEC-14) implementada e congelada
  (`evidence/m7d/congeladas.txt`).
- Adjudicações de 01:14, 02:14 e 03:01 UTC registradas só como proposta (HD-07, HD-08, HD-09).
  Nada aprovado; placar 0/0. Reservada registrada por hash (`evidence/m7d/reservada-registro.txt`)
  sem leitura do conteúdo.
- Rodada real dos casos de desenvolvimento sobre a candidata congelada pedida ao Windows do Tony
  (saída em `C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada3-0512`).

## Próxima ação concreta

1. Transcrever a rodada para `evidence/m7d/` sem mudar código nem expectativa (não há rodada 4).
2. Verificar os gates de desenvolvimento (`BENCHMARK_PROTOCOL.md` §10). Se falharem: NO-GO, sem
   rodar a reservada.
3. Só se passarem: reservada uma vez (resultado indicativo sem referência humana, D-21),
   benchmark e `FINAL_REPORT.md` com GO/NO-GO.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
