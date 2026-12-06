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

## CONST-003 — Constituição 1.1.0: complementos da diretriz "Quality Investigation Hub"

- **Quando:** 06/12/2026 20:52 UTC, diretriz do Tony "SDQE — Alinhamento da Constituição,
  especificações e roadmap do Dashboard", seção 3. A seção 11 da mesma diretriz autoriza os
  ajustes coerentes com ela; alterações além destas continuam exigindo aprovação (Artigo XI).
- **O quê:** sem duplicar princípios nem remover garantias, os itens 3.1 a 3.7 foram
  incorporados assim (mapa completo em `ADERENCIA.md`, seção 6):
  - 3.1 Independência tecnológica e organizacional e 3.6 Independência de CI/CD → **Artigo XII**
    (novo). O Artigo I trata de independência do processo de desenvolvimento e não foi alterado.
  - 3.2 Separação de responsabilidades → **Artigo XIII** (novo).
  - 3.3 Integridade e rastreabilidade → **Artigo XIV** (novo); complementa o Artigo VII, sem
    repetir as linhas dele.
  - 3.4 Transparência epistemológica → **complemento do Artigo VII** (as linhas já existentes sobre
    simulado, ausência ≠ aprovação e indeterminado não foram repetidas).
  - 3.5 Autoridade humana → **complemento do Artigo V** ("fabricar aprovações" já estava no texto
    e não foi repetido; Human Override e CONST-002 preservados).
  - 3.7 Privacidade e segurança → **complemento do Artigo X**.
- **Escolha de redação (reversível):** a diretriz cita nominalmente a empresa onde o SDQE é
  validado. O repositório é público e não nomeia a empresa em nenhum documento; a seção 12 da
  mesma diretriz pede não expor informações internas em artefatos públicos. O Artigo XII diz "a
  organização em que o SDQE é aplicado e validado". Se o Tony quiser o nome no texto, é uma troca
  de uma linha.
- **Versão:** 1.0.0 → 1.1.0 (acréscimos; nenhuma garantia removida).
