# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py tests/unit/test_cobertura_obrigacoes.py tests/unit/test_compat_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~04:00 UTC)

- Branch `claude/project-thread-hogd83` (PR #7 rascunho, sem merge). Candidata congelada em
  c3996f7 (`evidence/m7c/congeladas.txt`); a rodada 2 de 2 do §29 foi usada (DEC-13).
- Adjudicações do Tony de 01:14 e 02:14 UTC registradas só como proposta (HD-07, HD-08);
  divergências DV-01..DV-18 em DECISIONS.md. Nada aprovado; placar 0/0.
- Rodada real dos 33 casos de desenvolvimento sobre c3996f7 pedida ao Windows do Tony (saída em
  `C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada-final2-0512`).

## Próxima ação concreta

1. Transcrever a rodada para `evidence/m7c/` sem mudar código nem expectativa (não há rodada 3).
2. Pedir ao Tony, em lote: HD-07 + HD-08 (adjudicações, DV-01..18, Golden v3, casos G2-042..046)
   e a aprovação das 13 expectativas reservadas (sem que o Claude as leia).
3. Só depois: reservada uma vez, benchmark, M8 `FINAL_REPORT.md` com GO/NO-GO. Se os gates não
   forem atingidos: NO-GO, sem ajustar expectativas.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
