# SDQE 0.2.0 — Inventário dos achados históricos

A fonte de verdade é `TRACEABILITY.csv` (99 linhas no M0). Este arquivo explica a reconciliação
e resume. Nenhum achado foi apagado; duplicados estão ligados por `relacionado:`.

## Legenda de `evidence_status`

| Valor | Significado |
| --- | --- |
| `confirmado_em_teste` | há teste automatizado nomeado, existente e aprovado na baseline |
| `confirmado_em_validacao_real` | só validação real registrada (sem teste automatizado) |
| `confirmado_no_codigo` | a causa técnica foi localizada no código da 0.1.3 durante o M0 |
| `confirmado_em_benchmark` | medido em benchmark real gravado |
| `confirmado_no_relatorio` | registrado num relatório histórico; não reproduzido no M0 |
| `observado_em_avaliacao` | observado em avaliação real em que **a classificação foi feita por IA**; julgamento semântico sujeito a validação humana |
| `relatado_prompt` | trazido pelo prompt da 0.2.0; causa ainda **hipótese** |
| `pendente_externo` | depende de recurso que o ambiente não tem |
| `confirmado_no_ambiente` | observado no container desta sessão |

## Resumo por grupo

| Grupo | Linhas | Origem | Estado no M0 |
| --- | --- | --- | --- |
| HIST-001..015 | 15 | P-01..P-15 (`docs/mudancas-0.1.1.md`) | 12 `verified` (teste na baseline); HIST-008, 012, 013 `specified` (só validação manual; AC-002) |
| HIST-016..030 | 15 | D-01..D-22 agrupados (`docs/mudancas-0.1.2.md`) | 14 `verified`; HIST-028 `specified` |
| D-01..D-22 | 22 | `docs/mudancas-0.1.2.md`, um a um | 21 `verified` (23 testes nomeados conferidos); D-16 `specified` |
| SEM-001..018 | 18 | prompt §6, corroborados no código e nos relatórios | `specified` (requisito e critérios escritos no M1) |
| OBS-R4-* | 8 | rodada 4 de estresse (pontos abertos) | ligados a SEM-* ou propostos ao backlog (HD-06) |
| OBS-R6-* | 5 | rodada 6 de estabilidade | ligados a SEM-*; OBS-R6-05 impede usar decisões simuladas como referência |
| OBS-M1-* | 5 | encerramento do M1 do dashboard | encaminhados ao roadmap do dashboard ou backlog; OBS-M1-05 limitação aceita (HUM-008) |
| OBS-V-01/02/08/11 | 4 | pendências V1, V2, V8, V11 | `external_issue`, roteiro corporativo |
| OBS-VAL-*, OBS-DOC-*, OBS-ENV-01, OBS-PEND-01 | 7 | validação 0.1.2, divergências do M0, ambiente, aplicações pendentes | ver matriz |

## SEM-*: o que está comprovado e o que é hipótese

| Achado | Causa técnica comprovada no código? | Onde |
| --- | --- | --- |
| SEM-001 | sim | `CATEGORY_SEVERITY` + `blocked_sets` em `src/sdqe/agents/spec_analyzer.py` |
| SEM-002 | sim | unidade de decisão é o critério; débito já registrado em `decisoes-de-implementacao.md` §9 |
| SEM-003 | parcial | um alerta por termo; o recorte variável foi medido na rodada 6 (classificação por IA) |
| SEM-004 | sim | moldes fixos em `_checks_to_findings` |
| SEM-005 | sim | `pipeline.py` imprime "(os demais seguem)" sem checar se algum segue |
| SEM-006 | sim | `rejection_signal == "nao_fixado"` exige código, status ou mensagem |
| SEM-007 | parcial | não há registro de fontes; a regra HUM-003 é deliberada (por isso HD-03) |
| SEM-008 | sim | parser só RF/CA e PRD |
| SEM-009 | sim (medido) | benchmark-0.1.1: 15 de 18 critérios oscilam; bloqueio estável ~99% |
| SEM-010, SEM-011 | sim | parser sem aplicabilidade; sem grafo de dependências |
| SEM-012 | sim | só spec + PRD |
| SEM-013, SEM-014, SEM-018 | **hipótese** | relatados no prompt; a rodada 6 mostra o mecanismo parecido em `testability` (perguntas v2–v4), mas sem caso que prove no analisador |
| SEM-015 | sim (medido) | revocação de Critical não medida por falta de Critical confirmado na referência |
| SEM-016 | parcial | conversores do ensaio existem (`converter*.py`); efeito observado por IA |
| SEM-017 | sim | `Alert.location` tem linha e termo, sem trecho por comportamento |

A "avaliação semântica da 0.1.2 com documentos de naturezas diferentes" citada no prompt não foi
encontrada (BASELINE §6). Pedido em HD-05.

## Duplicações relacionadas (não descartadas)

- HIST-015 ↔ SEM-009 ↔ OBS-R4-01 ↔ OBS-R6-01/03: variabilidade semântica.
- SEM-003 ↔ OBS-R4-04 ↔ OBS-R6-02: alertas e esclarecimentos repetidos.
- SEM-007 ↔ OBS-R4-08: contexto/premissas fora da fonte.
- HIST-001 ↔ OBS-V-01/02/08/11: isolamento real ainda pendente de recursos externos.
- OBS-R4-07 ↔ OBS-M1-03: mutantes de configuração/equivalentes.
- HIST-021 ↔ OBS-ENV-01: CLI não validado no container.

## Causas raiz da adjudicação proposta do Golden v2 (05/12/2026)

Achados novos na matriz (`RC-01..RC-07`, `OBS-G2-NE-01..03`), ligados aos casos divergentes da
execução real de 05/12 (9 passaram, 15 falharam, 4 não executados). Nenhum achado anterior foi
retirado; SEM-011 e SEM-014 continuam, com as regras refinadas pela RC-06 e pela RC-05.

| Causa | Casos | Achado relacionado |
| --- | --- | --- |
| RC-01 observabilidade | G2-001, 011, 012, 034 | SEM-013, SEM-018 |
| RC-02 decomposição | G2-007, 008, 019 | SEM-001, SEM-002 |
| RC-03 taxonomia impossível × indeterminada | G2-003, 004, 015, 040 | SEM-001, GD-018 |
| RC-04 contradições | G2-009 | AC-063 |
| RC-05 viabilidade operacional | G2-017 | SEM-014 |
| RC-06 dependências obrigatórias | G2-020 | SEM-011 |
| RC-07 integridade das fontes | G2-036 | SEM-016, SEM-007 |
| Não executados | G2-026, 028, 029, 037 | SEM-008, SEM-017 |

## Adjudicação proposta dos nove casos e integridade do benchmark (05/12/2026 02:14 UTC)

Nenhum achado anterior foi retirado. Achados novos, separados pelo tipo pedido pelo Tony:

| Tipo | Achados |
| --- | --- |
| Defeitos do motor | DEF-ACH-001 (canal do achado), DEF-OPER-001 (viabilidade), DEF-DEF-001 (definições contraditórias), DEF-OBS-001 (HTTP, log, evento), DEF-ATOM-001 (atomicidade), OBS-G2-RF-01 (parte repetida com obrigação implícita) |
| Defeitos do parser | DEF-GOLDEN-001 (não aplicável antes dos dois-pontos) |
| Defeitos do runner | DEF-GOLDEN-002 (campos não comparados; avaliador antigo detectava 5 de 12 mutações) |
| Ambiguidades do Golden | AMB-G2-014 (pontas do intervalo), AMB-G2-031 (motivo de escopo amplo) |
| Limitações de infraestrutura | LIM-OPER-01 (disponibilidade do ambiente não declarável), LIM-ATOM-01 (cenários atômicos não conferidos) |
| Divergências entre avaliadores | DV-AVAL-01 (revisor × analisador em G2-008, 011, 019) |
| Decisões humanas pendentes | HD-07 (adjudicação de 01:14, DV-01..11), HD-08 (adjudicação de 02:14, DV-12..18), aprovação das expectativas reservadas |

Rodada final real anterior (0c2a28b): 22 passaram, 6 falharam, 0 não executados, contra
expectativa não aprovada (`evidence/m7b/ia-real-rodada-final-2026-12-05.md`).

## Rodada 3 excepcional (05/12/2026 03:01 UTC, DEC-14)

Rodada final real sobre c3996f7: 19 passaram, 14 falharam, 0 não executados em 33
(`evidence/m7c/ia-real-rodada-final2-2026-12-05.md`). Nada foi descartado; os achados novos e
a disposição de cada um:

| Tipo | Achados |
| --- | --- |
| Defeito do runner | DEF-RUN-003 (trecho da obrigação não aplicável conferido como ativo; causa confirmada no detalhe: o texto leva o marcador sem os dois-pontos) |
| Defeito do motor | DEF-GHK-001 (mesmo ID para duas instâncias de Examples; causa confirmada no detalhe da rodada), OBS-G2-RF-01 (implícita ficava pendente com Critical conferido; confirmado em G2-003, 015, 040), DEF-DEP-DV13 (toda referência escrita era obrigatória) |
| Defeito do avaliador | DEF-COMP-D19 (quantidade idêntica exigida; decomposição equivalente reprovada) |
| Defeito da cobertura | DEF-ATOM-COV (propriedade atômica contada como verificada) |
| Decisões humanas pendentes | HD-07, HD-08, HD-09 (DV-01..DV-17, D-19, D-21) e a revisão humana das 13 expectativas reservadas |
| Divergências que seguem | DV-12 (G2-040, impossível × indeterminada), DV-14 (G2-014 v2 e G2-046), variação do revisor (DV-AVAL-01) |
