# SDQE 0.2.0 — Relatório final (M8, NO-GO depois da rodada 4, 05/12/2026)

**Recomendação: NO-GO.** Placar oficial (só casos aprovados por pessoa, HUM-016): **6/13**
na rodada real única sobre a candidata congelada ec41aac. Nenhuma falha é de liberação
indevida, cobertura parcial declarada integral ou resultado inventado: as 10 divergências
(7 delas em casos aprovados) vão para o lado conservador e vêm, quase todas, da proposta da IA
(informação ausente declarada, Critical a mais, decomposição incompleta), não das regras da
rodada 4. Além disso, 20 casos dev e os 13 reservados continuam sem aprovação humana; a
reservada **não** foi executada. Merge, tag e release continuam dependendo de ordem do Tony.

## 1. Estado inicial
Baseline 0.1.3 em `BASELINE.md` e `evidence/m0/` (matriz com 99 achados históricos).

## 2. Arquitetura implementada
`ARCHITECTURE.md`. Motor semântico por obrigação (`src/sdqe/semantica/`, regras 0.2.0-m7.4),
ingestão por tipo e fontes (`src/sdqe/intake/`), revisor independente e reuso só de decisão
humana (`agents/revisor.py`, `semantica/reuso.py`), achados canônicos (`contracts/achados.py`),
cobertura por obrigação com extensão × maturidade e propriedade atômica nunca integral
(`agents/coverage_impact.py`), avaliador do Golden v2 com decomposição equivalente
(`golden_v2.py`) e mutation testing do avaliador (`golden_mutacao.py`).

## 3. Funcionalidades preservadas
Os comandos da 0.1.3 continuam; `indicators.v1` sem mudança; regressões históricas na suíte
(`REGRESSION_PLAN.md`).

## 4. Problemas históricos reconciliados
`TRACEABILITY.csv` (verificador: 0 problemas; 65 achados abertos, a maioria aguardando
confirmação humana). Resumo por tipo em `HISTORICAL_FINDINGS.md`.

## 5. Problemas corrigidos
SEM-001/002 (bloqueio por obrigação), RC-01..07 (DEC-12), DEF-GOLDEN-001/002, DEF-ACH-001,
DEF-OPER-001, DEF-DEF-001, DEF-OBS-001, DEF-ATOM-001 (DEC-13), DEF-RUN-003, DEF-GHK-001,
OBS-G2-RF-01, DEF-COMP-D19, DEF-DEP-DV13, DEF-ATOM-COV (DEC-14). Os cinco primeiros da rodada 3
foram confirmados na rodada real 0b90477. Rodada 4 (DEC-15, HUM-016): MUD-01..06, verificadas
por regressão e sem falha atribuível a elas na rodada real ec41aac.

## 6. Requisitos implementados
REQ-01..REQ-28 (`SPECIFICATION.md`).

## 7. Critérios atendidos
AC-001..AC-271 com teste existente (`ACCEPTANCE_CRITERIA.md`; nenhum `planejado:`).

## 8. Matriz final
`TRACEABILITY.csv`; `python scripts/verificar_rastreabilidade.py` sem problemas no modo padrão.
O modo `--estrito` (release gate) reprova: há pendências humanas e achados não finais.

## 9. Testes executados
`scripts/verificar.sh` na candidata ec41aac: 1309 aprovados, 2 pulados
(`evidence/m7e/verificar-rodada4.txt`); CI verde em ec41aac. Cada correção começou com teste
vermelho (`evidence/m7d/tdd-vermelho-*.txt`, `evidence/m7e/tdd-vermelho-mud01-06.txt`).

## 10. Cobertura do código
94,09% (mínimo do projeto: 90%, HUM-007).

## 11. Mutation scores
Avaliador do Golden: 16/16 mutações materiais detectadas, inalterado desde 0b90477
(`evidence/m7e/mutacao-avaliador.txt`). Mutation score do código do SDQE não foi
medido de novo para a candidata 0.2.0.

## 12. Resultados de IA real
Rodada 4, execução única sobre ec41aac, split de desenvolvimento (33 casos):
- placar oficial (casos aprovados por pessoa): **6/13** (passaram G2-009, 020, 042, 043, 044,
  045; falharam G2-007, 008, 014, 017, 019, 040, 046);
- contra todas as expectativas atuais: 23 passaram, 10 falharam, 0 não avaliados, 0 fixture
  inválida, 0 não executados (`evidence/m7e/ia-real-rodada4-2026-12-05.md`).

Causas das falhas, vistas no detalhe: faltas declaradas pela IA fora da lista de detalhe de
implementação rebaixam a parcial (G2-007, 011, 014, 017, 019, 034; OBS-R3-02, agora com causa
confirmada); Critical a mais da IA (G2-040 RESULTADO_AUSENTE, G2-046 "O desconto"); obrigação
não proposta ou parte material perdida → pendente (G2-007, 012); pendência de critério
(G2-008); regra do início no avaliador (G2-019, OBS-R3-01).

## 13. Resultados comparativos
Série no mesmo split: 9/15/4 (28) → 20/8/0 (28) → 22/6/0 (28) → 19/14/0 (33, avaliador mais
estrito) → 24/9/0 (33, avaliador D-19) → 23/10/0 (33, rodada 4). Entre as rodadas 3 e 4
passaram G2-004 e G2-042 e passaram a falhar G2-014, 034 e 040, todas por variação da proposta
da IA. O benchmark do §26 contra a 0.1.x não foi executado: a referência humana cobre só 13
dos 33 casos dev e nenhum reservado.

## 14. Evidências de isolamento
`sdqe diagnosticar` isolada; 49 chamadas isoladas; `.claude\projects` 40 → 40 → 40.

## 15. Custos e desempenho
Rodada 4: 49 chamadas, US$ 2,4981 (modelo efetivo claude-opus-5-5, CLI 2.1.336). Rodada 3:
48 chamadas, US$ 2,5168.

## 16. Compatibilidade
`analysis.json` 1.2 com campos novos opcionais (`Obligation.example`, tipos de dependência,
`ObligationCoverage.property` e `scenarios`, `Obligation.condition_kind`,
`ObligationDependency.reference_excerpt`); manifest 1.0/1.1; `indicators.v1` inalterado.

## 17. Limitações restantes
`RISKS.md` (RSK-18..24): equivalência de decomposição não é prova semântica completa; instância
de Examples depende dos valores escritos pela IA; disponibilidade do ambiente não declarável;
cenários atômicos só "implementados", nunca "validados"; tipo de condição e parte usada do
alvo por marcadores do texto (RSK-25, RSK-26). Abertos sem correção (não há quinta rodada):
OBS-R3-01 (avaliador, "deve conseguir"), OBS-R3-02 (faltas declaradas pela IA rebaixam a
parcial), OBS-R3-03 e OBS-RD4-01 (Critical a mais da IA), OBS-R3-04 (pendências),
OBS-RD4-02 (parte material perdida), OBS-GATE-01 (gate conta propriedade atômica como
obrigação retida).

## 18. Aprovações humanas pendentes
HD-10 aprovada (HUM-016): 13 casos dev aprovados. Pendentes: HD-11 (OBS-GATE-01; o que da
HD-07..HD-09 não entrou na HD-10, como a adjudicação dos nove casos de 02:14 e a DV-18; os 20
casos dev sem aprovação; os achados abertos acima) e a revisão humana das 13 expectativas
reservadas, propostas pelo Claude no M1 (`evidence/m7d/reservada-registro.txt`; hashes
conferidos e intactos no congelamento ec41aac).

## 19. Changelog
Ver `docs/` e o PR #7 (rascunho); CHANGELOG da versão não foi publicado (não há release).

## 20. Recomendação

**NO-GO**, com evidência objetiva: placar oficial 6/13 na rodada real única da candidata
congelada ec41aac, todas as divergências conservadoras, isolamento confirmado.

Impedimentos restantes:
1. Concordância insuficiente nos casos aprovados (6/13). A causa dominante é a IA declarar
   informação ausente que o motor trata como lacuna (OBS-R3-02); decidir quais faltas são de
   negócio e quais são detalhe é decisão humana (DV-08), e mudar a regra exigiria uma quinta
   rodada, que não foi autorizada.
2. Referência humana incompleta: 20 casos dev sem aprovação (HD-11) e 13 reservados sem
   revisão; sem isso a reservada não roda e o benchmark do §26 não tem base.
3. Achados abertos sem correção: OBS-R3-01, 03, 04, OBS-RD4-01, 02, OBS-GATE-01 (P2, todos
   conservadores).

Se o Tony quiser seguir: revisar as 13 reservadas sem mostrar ao agente, decidir a HD-11 e,
só então, executar a reservada uma vez sobre ec41aac e o benchmark. Se a reservada não atingir
os gates, o resultado continua NO-GO, sem ajustar expectativas.
