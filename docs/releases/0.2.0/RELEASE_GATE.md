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
| G-12 | Aprovações humanas registradas | HD-01..HD-06 aprovadas (HUM-010..015, 04/12 22:52 UTC); adjudicações do Golden v2 propostas em 05/12 (01:14, 02:14 e 03:01 UTC) e ainda não confirmadas (HD-07, HD-08, HD-09, HD-10) | parcial |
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

Estado: **NO-GO**. Rodada real da candidata congelada 0b90477: 24/9/0 em 33 casos de desenvolvimento, todas as falhas na direção conservadora, isolamento confirmado (`evidence/m7d/ia-real-rodada3-2026-12-05.md`). Os gates de tolerância zero do desenvolvimento passaram (nenhuma liberação indevida, nenhum parcial declarado integral, nenhum resultado inventado, nenhuma fixture inválida). Mas G-12 (aprovações humanas: HD-07..HD-10; MUD-01..06 não implementadas) e a referência humana da reservada (D-21) estão abertas, então um GO oficial não é possível; a reservada não foi executada para não gastar a execução única antes da revisão humana. Detalhes em `FINAL_REPORT.md`.
