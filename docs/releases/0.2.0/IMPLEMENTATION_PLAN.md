# SDQE 0.2.0 — Plano de implementação

Uma iniciativa, etapas internas, sem release por etapa. Cada etapa termina com: suíte verde,
verificador da matriz sem problemas, `PROGRESS.md` e `SESSION_HANDOFF.md` atualizados e um
commit de checkpoint na branch `claude/project-thread-hogd83`.

| Etapa | Entregas | Depende de | Critérios |
| --- | --- | --- | --- |
| **M0** Contexto e baseline | arquivos persistentes, baseline, inventário, matriz, verificador | — | AC-001, AC-003, AC-004, AC-191 |
| **M1** Especificação e referência | SPECIFICATION, ACCEPTANCE_CRITERIA, ARCHITECTURE, BENCHMARK_PROTOCOL, Golden v2 (proposta, não aprovado), pedido único HD-01..06 | M0 | AC-160..163 (estrutura) |
| **M2** Ingestão e fontes | `intake/` (classificação, normalização, fontes), compatibilidade RF/CA | M1; HD-03 para autoridade `esclarece` | AC-010..014, AC-020..024, AC-030..034 |
| **M3** Motor semântico | obrigações, dimensões, motor determinístico, decisão por obrigação, dependências, N/A, assíncronos, mensagens (SEM-005) | M2; HD-01 | AC-040..055, AC-060..063, AC-070..074, AC-120..122, AC-130..131 |
| **M4** Revisão e estabilidade | revisor, divergências, dedup, perguntas, reaproveitamento | M3; HD-02, HD-04 | AC-080..084, AC-090..092, AC-100..105, AC-140..143 |
| **M5** Ciclo de qualidade | geração parcial, cobertura por obrigação, gate, aprovação, compatibilidade com relatórios e dashboard | M4 | AC-110..115, AC-180..182 |
| **M6** Regressão e segurança | REGRESSION_PLAN completo, IA real com CLI validado, segurança (§20), pacote | M5 | AC-002, AC-150..153, AC-190 |
| **M7** Benchmark | BENCHMARK_PROTOCOL executado, 0.1.3 × candidata, reservados | M6; Golden adjudicado (HD-05) | AC-170..172 |
| **M8** Encerramento | auditoria `--estrito`, documentação, FINAL_REPORT, RC, GO/NO-GO | M7 | todos |

## Ordem dentro de cada etapa (TDD)

1. Escrever os testes planejados da etapa (trocar `planejado:` pelo teste real na tabela de
   critérios) e registrar a falha em `evidence/<etapa>/tdd-vermelho-*.txt`.
2. Implementar o mínimo.
3. Rodar a suíte e o verificador; atualizar a matriz (estado `implemented` → `verified` só com
   evidência).

## Paralelismo e dependências de decisão

- M2 pode começar sem HD-03 (classificação, normalização, registro de fontes com autoridade
  `contexto`); só a autoridade `esclarece` espera HD-03.
- M3 pode começar sem HD-01 nas partes que não mudam política (obrigações, rastreabilidade,
  dependências, N/A, SEM-005). O escopo do bloqueio por obrigação espera HD-01.
- Golden v2 (M1) é escrito agora como proposta; precisa de adjudicação antes da M7.

## Controle de ciclos (§29)

Depois da validação integrada (M6+M7), no máximo duas rodadas de correção direcionadas. Se
restar impedimento, NO-GO com evidências, causa raiz e decisões necessárias.
