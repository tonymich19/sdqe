# Decisões sobre a Constituição do SDQE

Alterações constitucionais exigem aprovação explícita do mantenedor (Artigo XI). Cada decisão
abaixo foi dada pelo Tony no thread do projeto; o horário é UTC.

## CONST-001 — Constituição 1.0.0 aprovada sem mudanças de texto

- **Quando:** 05/12/2026 20:26 UTC, mensagem "aprovados", em resposta à lista de pendências
  (aprovação do texto e C-1).
- **O quê:** o texto de `CONSTITUTION.md` (versão 1.0.0) passa a valer como está. As sugestões
  S-1 a S-6 de `ADERENCIA.md` **não** foram incorporadas; continuam como propostas.
- O roadmap (`ROADMAP.md`) continua sendo o plano de evolução; os P0 do hackathon estão
  concluídos (modo consultivo pelo CI e ensaio geral).

## CONST-002 — C-1: contestar um Critical muda o bloqueio, não a severidade

- **Quando:** mesma mensagem (05/12/2026 20:26 UTC), aceitando a recomendação da C-1.
- **O quê:** a contestação humana de um Critical muda só a **decisão de bloqueio** da obrigação
  ou do critério. A severidade original (Critical) é preservada, com a justificativa, a autoria e o
  histórico. Coerente com HUM-002 e HUM-010.
- **Consequência para o Human Override (pós-hackathon):** construir sobre o `sdqe decidir`,
  com justificativa obrigatória, marca de exceção no `analysis.json` e no `indicators.v1` (nunca
  contando como cobertura) e registro da origem do ato humano. Reclassificação de severidade, se
  um dia for necessária, é um ato separado e precisa de nova decisão.
