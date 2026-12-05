# SDQE 0.2.0 — Handoff para a próxima sessão

## Protocolo de retomada

1. Ler `PROMPT.md`, `CONTEXT.md`, `PROGRESS.md` e este arquivo.
2. Consultar `TRACEABILITY.csv` e rodar `python scripts/verificar_rastreabilidade.py`.
3. `git fetch origin claude/project-thread-hogd83 && git status && git log --oneline -5`.
4. Rodar os testes da etapa atual (hoje: `pytest tests/unit/test_obrigacoes.py tests/unit/test_dimensoes.py tests/unit/test_motor_testabilidade.py tests/unit/test_gate_obrigacoes.py tests/integration/test_ciclo_obrigacoes.py tests/unit/test_cobertura_obrigacoes.py tests/unit/test_compat_020.py`).
5. Retomar a primeira atividade não concluída abaixo.

## Onde parou (05/12/2026, ~02:30 UTC)

- Branch `claude/project-thread-hogd83` (PR #7 rascunho, sem merge). Último commit: 92bf869.
- Tony mandou em 05/12 01:14 UTC a adjudicação do Golden v2 como **proposta** e 7 causas raiz.
  Registrado em DECISIONS.md (seção da adjudicação, HD-07 pendente, DV-01..DV-11, DEC-12),
  SPECIFICATION REQ-22 (TAX-01..06), AC-200..215, matriz RC-01..07 e OBS-G2-NE-01..03.
- Correções feitas e testadas (1149 testes, 93,75%): `semantica/motor.py` (0.2.0-m7.1),
  `semantica/texto.py`, prompts da análise e da geração, `intake/normalizacao.parse_by_type`,
  `intake/aplicacao.read_spec`, runner `golden_v2.py` (não funcional sem IA, resposta simulada
  no contrato, `history`).
- Rodada real dos 28 casos de desenvolvimento pedida ao Remote Control no Windows do Tony com
  `scripts/golden_v2_detalhado.py` (saída em `C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada-rc-0512`).

## Próxima ação concreta

1. Transcrever a rodada real para `evidence/m7b/` e analisar sem mudar expectativas.
2. Folha dos 9 casos que passaram na rodada de 00:45 (G2-006, 014, 016, 022, 023, 025, 031,
   033, 039) com entrada, esperado, obtido e justificativa.
3. Validação consolidada (BENCHMARK_PROTOCOL §8), congelamento em `evidence/m7b/congeladas.txt`.
4. Pedido em lote ao Tony: HD-07 (adjudicação + DV-01..11 + aprovação das 13 reservadas).
5. Só depois: reservada uma vez, benchmark, M8 com GO/NO-GO.

## Cuidados

- Não mexer na branch `claude/m2-design-system` (PR #6) nem no schema `indicators.v1`.
- CLI do container é 2.1.337 (não validado): para IA real, instalar 2.1.336 num prefixo
  temporário (DEC-05).
- Sem merge, tag ou release sem ordem do Tony. Decisões simuladas nunca viram referência.
