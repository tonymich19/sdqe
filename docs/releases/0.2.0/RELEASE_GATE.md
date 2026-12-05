# SDQE 0.2.0 — Release Gate (definição de pronto)

A 0.2.0 só pode ser recomendada como GO quando **todas** as condições abaixo forem verdadeiras e
comprovadas por evidência em `evidence/`. Nenhuma condição sai daqui sem decisão registrada em
`DECISIONS.md` e aprovação do Tony. Mesmo com GO, merge, tag e release dependem de ordem
explícita do Tony.

## Condições objetivas

| # | Condição | Como verificar | Estado |
| --- | --- | --- | --- |
| G-01 | Todos os achados conhecidos registrados | `TRACEABILITY.csv` contém HIST-001..030, D-01..D-22, SEM-001..018 e as observações; `python scripts/verificar_rastreabilidade.py` sem problemas | parcial (M0) |
| G-02 | Itens impeditivos (P0) corrigidos e verificados | `python scripts/verificar_rastreabilidade.py --estrito` sem problemas | aberto |
| G-03 | Critérios obrigatórios atendidos | todos os AC de `ACCEPTANCE_CRITERIA.md` com teste existente e aprovado (nenhum `planejado:`) | aberto |
| G-04 | Regressões aplicáveis passando | `scripts/verificar.sh` completo, sem falha; `REGRESSION_PLAN.md` executado na M6 | baseline ok |
| G-05 | Funcionalidades existentes disponíveis | os 20 comandos de `sdqe --help` da 0.1.3 continuam, com os testes de integração atuais | baseline ok |
| G-06 | Isolamento validado | testes de isolamento + validação real com CLI validado (AC-153), sem regressão | aberto |
| G-07 | Cobertura parcial representada corretamente | AC-110..AC-114 aprovados; métrica "parcial declarada integral" = 0 | aberto |
| G-08 | Nenhuma oficialização indevida | concordância ≠ aprovação (AC-083); gate oficial (AC-073, HIST-026) | aberto |
| G-09 | Nenhum resultado esperado inventado na referência | AC-061, AC-163; auditoria do Golden v2 | aberto |
| G-10 | Evolução mensurável no benchmark | `BENCHMARK_PROTOCOL.md` executado; metas do §26 conforme HD-05 | aberto |
| G-11 | Riscos restantes documentados | `RISKS.md` atualizado; todo `remaining_risk` da matriz revisto | parcial |
| G-12 | Aprovações humanas registradas | HD-01..HD-06 aprovadas (HUM-010..015, 04/12 22:52 UTC); HD-10 aprovada (HUM-016, 13 casos dev); pendentes HD-11, 20 casos dev e 13 reservados | parcial |
| G-13 | Documentação coerente com a implementação | README, guia, compatibilidade, CHANGELOG revisados; DIV-01..06 resolvidas | aberto |
| G-14 | Pacote de distribuição validado | ZIP + BUILD, instalação limpa e reinstalação (AC-190) | aberto |
| G-15 | CI aprovado | último commit da branch com CI verde | aberto |

## Pendências impeditivas abertas (P0)

Lista mantida em sincronia com a matriz; o verificador reprova se um P0 aberto faltar aqui.

| Achado | Por que impede | Destino |
| --- | --- | --- |
| SEM-001 | bloqueio do critério inteiro por um Critical parcial | M3 (HUM-010) |
| SEM-002 | sem testabilidade parcial por comportamento | M3/M5 |
| SEM-009 | instabilidade das decisões | M4 (HUM-011, HUM-013) |
| SEM-015 | precisão e recall não medidos com referência humana | M7; adjudicação do Golden pendente (HUM-014) |
| OBS-R4-01 | revalidação instável (mesma causa de SEM-009) | M4 |
| OBS-R6-05 | aprovações e decisões simuladas no histórico não podem virar referência | M1 (Golden v2) |
| OBS-SEC-01 | instrução no documento: achado e regra no prompt feitos; efeito sobre o modelo real não medido | M6 (IA real) / M7 |
| RC-02 | obrigação inequívoca bloqueada por qualificador vago de outra propriedade | correção feita (DEC-12); falta IA real e confirmação (HD-07, DV-01) |
| RC-03 | impossível × indeterminada sem regra consistente | correção feita (DEC-12); falta IA real e confirmação (HD-07) |
| RC-06 | dependência escrita no critério não propagava o bloqueio | correção feita (DEC-12); falta IA real e confirmação (HD-07) |
| DEF-GOLDEN-001 | critério não aplicável sumia do parser (G2-031) | correção feita (DEC-13); falta rodada real e confirmação (HD-08) |
| DEF-GOLDEN-002 | avaliador aprovava sem comparar exclusões, viabilidade e dependências | correção e mutation testing do avaliador feitos (12/12); falta confirmação (HD-08) |
| DEF-RUN-003 | avaliador reprova resultado correto de critério não aplicável (G2-031) | corrigido e confirmado na rodada real 0b90477; falta confirmação humana (HD-08, HD-09) |

## Recomendação

Estado: **NO-GO**. Rodada real única da candidata congelada ec41aac (rodada 4, HUM-016): placar oficial 6/13 nos casos aprovados por pessoa; 23/10/0 nos 33 dev; todas as divergências conservadoras; isolamento confirmado (`evidence/m7e/ia-real-rodada4-2026-12-05.md`). Gates de tolerância zero passaram (nenhuma liberação indevida, nenhum parcial declarado integral, nenhum resultado inventado, nenhuma fixture inválida). Abertos: G-10 (concordância e benchmark), G-12 (HD-11, 20 dev sem aprovação, 13 reservadas sem revisão). Reservada não executada. Detalhes em `FINAL_REPORT.md`.
