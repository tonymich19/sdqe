# SDQE 0.2.0 — Relatório final (M8, NO-GO consolidado em 05/12/2026)

**Recomendação: NO-GO.** O motivo não é um defeito aberto conhecido no código: é a falta das
aprovações humanas (HD-07, HD-08, HD-09) e da referência humana do conjunto reservado (D-21),
sem as quais nenhuma meta pode ser declarada atingida (HD-05). A reservada **não** foi executada.
Este relatório é refeito se o Tony decidir as pendências; merge, tag e release continuam
dependendo de ordem explícita dele.

## 1. Estado inicial
Baseline 0.1.3 em `BASELINE.md` e `evidence/m0/` (matriz com 99 achados históricos).

## 2. Arquitetura implementada
`ARCHITECTURE.md`. Motor semântico por obrigação (`src/sdqe/semantica/`, regras 0.2.0-m7.3),
ingestão por tipo e fontes (`src/sdqe/intake/`), revisor independente e reuso só de decisão
humana (`agents/revisor.py`, `semantica/reuso.py`), achados canônicos (`contracts/achados.py`),
cobertura por obrigação com extensão × maturidade e propriedade atômica nunca integral
(`agents/coverage_impact.py`), avaliador do Golden v2 com decomposição equivalente
(`golden_v2.py`) e mutation testing do avaliador (`golden_mutacao.py`).

## 3. Funcionalidades preservadas
Os comandos da 0.1.3 continuam; `indicators.v1` sem mudança; regressões históricas na suíte
(`REGRESSION_PLAN.md`).

## 4. Problemas históricos reconciliados
`TRACEABILITY.csv` (verificador: 0 problemas; 62 achados abertos, a maioria aguardando
confirmação humana). Resumo por tipo em `HISTORICAL_FINDINGS.md`.

## 5. Problemas corrigidos
SEM-001/002 (bloqueio por obrigação), RC-01..07 (DEC-12), DEF-GOLDEN-001/002, DEF-ACH-001,
DEF-OPER-001, DEF-DEF-001, DEF-OBS-001, DEF-ATOM-001 (DEC-13), DEF-RUN-003, DEF-GHK-001,
OBS-G2-RF-01, DEF-COMP-D19, DEF-DEP-DV13, DEF-ATOM-COV (DEC-14). Os cinco primeiros da rodada 3
foram confirmados na rodada real 0b90477.

## 6. Requisitos implementados
REQ-01..REQ-27 (`SPECIFICATION.md`).

## 7. Critérios atendidos
AC-001..AC-265 com teste existente (`ACCEPTANCE_CRITERIA.md`; nenhum `planejado:`).

## 8. Matriz final
`TRACEABILITY.csv`; `python scripts/verificar_rastreabilidade.py` sem problemas no modo padrão.
O modo `--estrito` (release gate) reprova: há pendências humanas e achados não finais.

## 9. Testes executados
`scripts/verificar.sh` na candidata: 1282 aprovados, 2 pulados (`evidence/m7d/verificar-rodada3.txt`).
Cada correção começou com teste vermelho (`evidence/m7d/tdd-vermelho-*.txt`).

## 10. Cobertura do código
94,02% (mínimo do projeto: 90%, HUM-007).

## 11. Mutation scores
Avaliador do Golden: 16/16 mutações materiais detectadas (`evidence/m7d/mutacao-avaliador.txt`;
o avaliador de c3996f7 reprovava a própria base). Mutation score do código do SDQE não foi
medido de novo para a candidata 0.2.0.

## 12. Resultados de IA real
Split de desenvolvimento (33 casos), contra expectativas **não aprovadas**: 24 passaram,
9 falharam, 0 não avaliados, 0 fixture inválida, 0 não executados
(`evidence/m7d/ia-real-rodada3-2026-12-05.md`). Todas as 9 falhas na direção conservadora.

## 13. Resultados comparativos
Série no mesmo split: 9/15/4 (28) → 20/8/0 (28) → 22/6/0 (28) → 19/14/0 (33, avaliador mais
estrito) → 24/9/0 (33, avaliador D-19). O benchmark do §26 contra a 0.1.x com referência
humana não foi executado: não há referência humana aprovada.

## 14. Evidências de isolamento
`sdqe diagnosticar` isolada; 48 chamadas isoladas; `.claude\projects` 40 → 40 → 40.

## 15. Custos e desempenho
Rodada 3: 48 chamadas, US$ 2,5168 (modelo efetivo claude-opus-5-5, CLI 2.1.336).

## 16. Compatibilidade
`analysis.json` 1.2 com campos novos opcionais (`Obligation.example`, tipos de dependência,
`ObligationCoverage.property` e `scenarios`); manifest 1.0/1.1; `indicators.v1` inalterado.

## 17. Limitações restantes
`RISKS.md` (RSK-18..24): equivalência de decomposição não é prova semântica completa; instância
de Examples depende dos valores escritos pela IA; disponibilidade do ambiente não declarável;
cenários atômicos só "implementados", nunca "validados"; OBS-R3-01..04 da rodada 3 sem
investigação (não há rodada 4).

## 18. Aprovações humanas pendentes
HD-07, HD-08, HD-09, HD-10 (adjudicações de 01:14, 02:14 e 03:01 UTC; DV-01..DV-17; D-19; G2-007, 019,
020 v2; G2-042..046). Revisão humana das 13 expectativas reservadas, que foram propostas pelo
Claude no M1 (`evidence/m7d/reservada-registro.txt`).

## 19. Changelog
Ver `docs/` e o PR #7 (rascunho); CHANGELOG da versão não foi publicado (não há release).

## 20. Recomendação

Decisões consolidadas de 03:48 UTC registradas como proposta (HD-10); expectativas G2-007 v3,
G2-019 v3, G2-044 v2 e G2-046 v2 revisadas com histórico (dataset `2026-12-05.v5-proposta`) e
não medidas de novo. MUD-01..06 (DV-01, 05, 06, 07, 08, 14) exigem código e não foram feitas:
não há rodada 4 sem autorização. A reservada não tem referência aprovada por pessoa, então não
foi executada.

**NO-GO** até: (1) confirmação humana de HD-07..HD-09; (2) revisão humana das expectativas
reservadas, sem mostrar o conteúdo ao agente; (3) uma execução única da reservada sobre a
candidata congelada 0b90477; (4) benchmark com a referência humana. Se a reservada não atingir
os gates, o resultado continua NO-GO, sem ajustar expectativas.
