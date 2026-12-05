# P2 do roadmap — Decision Calibration e Risk-Based Quality Gates

**Status:** D-P2-01 a D-P2-10 aprovadas pelo Tony em 05/12/2026 22:50 UTC, no cartão de decisão, opção "Aprovar todas como recomendadas" (registro P2-001 no fim deste arquivo).
**Base:** `main` em `22c82eb`. **Branch:** `claude/project-thread-d60h6s`, PR em rascunho.
Merge só com autorização do Tony; sem tag nem release. Outra frente (P1, Test Specification)
mexe no núcleo em paralelo: tudo aqui é aditivo (campos opcionais, comandos e opções novos,
comportamento padrão inalterado).

## Princípios que limitam o desenho (Constituição 1.0.0)

- Art. V: nenhum agente reclassifica severidade nem simula aprovação humana; a reclassificação
  preserva o original, a justificativa, a autoria e o histórico.
- Art. VI e CONST-002: severidade, testabilidade e bloqueio são dimensões distintas;
  reclassificar severidade não libera nada (liberar continua sendo `sdqe decidir`).
- Art. VII: ausência de evidência não é aprovação; Critical rebaixado continua visível.
- Art. IX: autonomia conquistada por evidência, nunca presumida.
- Regra do projeto: o SDQE não inventa níveis de risco, thresholds nem aprovações. Tudo isso
  vem declarado por pessoa no `sdqe.json`; sem declaração, nada muda.

## Frente A — Decision Calibration

### D-P2-01 — Reclassificação humana de severidade: comando próprio
Novo `sdqe reclassificar ALVO --para Critical|Warning|Info --por P --justificativa J`, em que
ALVO é o ID de um alerta (A-…) ou de uma obrigação (OB-…) da última análise. Usa o mesmo log
(`.sdqe/decisoes-humanas.jsonl`), as mesmas regras de origem e confirmação do Human Override
(D-HO-03: terminal + ID digitado; fora disso fica `nao_confirmada` até `--confirmar`) e a mesma
chave por conteúdo (se o critério muda, a reclassificação expira e aparece como expirada).
Justificativa sempre obrigatória. Revogar = reclassificar de volta para a severidade original.

### D-P2-02 — O que a reclassificação muda (e o que não muda)
O campo `severity` continua sendo o da análise automática (compatível com todos os
consumidores). A obrigação ou o alerta ganha o bloco opcional `severity_reclassification`
(`decision_id`, `original`, `to`, `by`, `on`, `justification`, `origin`). Bloqueio, testes
gerados, cobertura e gate **não mudam** por causa dela (Art. VI). O resumo e o relatório mostram
"Critical → Warning por P (justificativa)", com o original sempre visível (Art. VII).
`analysis.json` 1.3 → 1.4 (aditivo).

### D-P2-03 — Pré-requisito de identidade (ROADMAP, acréscimo)
O ROADMAP pede identidade mais forte que o registro de terminal antes da reclassificação.
Recomendação: implementar agora com o mesmo nível do Human Override (D-HO-03, declarado como
limitação em ajuda, guia e relatórios) porque a reclassificação **não libera nada**; o
pré-requisito fica registrado como pendente para qualquer uso futuro em que ela passe a ter
efeito. Alternativa: adiar a reclassificação até existir autenticação (ex.: aprovação no GitHub).

### D-P2-04 — Relatório de calibração
Novo `sdqe calibrar`, só leitura, sem IA, gera `.sdqe/calibracao/calibration.json` + resumo:
1. **Separação das três dimensões:** tabela severidade × testabilidade × decisão por obrigação
   na última análise (quantos Critical não bloqueiam, quantos bloqueios não vêm de Critical etc.).
2. **Consistência entre execuções:** para cada critério analisado em 2+ execuções com a mesma
   chave de conteúdo, se a decisão e a severidade foram iguais; taxa de concordância.
3. **Falsos positivos confirmados por pessoa:** Critical rebaixados por reclassificação e
   obrigações liberadas por exceção, sobre o total de Critical. Só conta ato humano efetivo;
   o SDQE nunca rotula falso positivo sozinho.
4. **Golden Dataset:** quantos casos estão aprovados por pessoa, pendentes e reservados (lido do
   arquivo, sem rodar IA), e o placar oficial se um relatório de `sdqe golden --saida` for dado.
Só mede; não há meta nem threshold, e nada muda no gate.

### D-P2-05 — Golden revisado por humanos
Nenhuma aprovação do Golden é feita por agente. Esta entrega não altera expectativas nem
aprovações de `golden/semantica-v2.json`. Ficam com o Tony, como antes: HD-11, os 20 casos dev
e a revisão das 13 reservadas. O `sdqe calibrar` só mostra o que falta.

## Frente B — Risk-Based Quality Gates

### D-P2-06 — Risco declarado por pessoa no `sdqe.json`
Bloco opcional `risk`: `levels` (nome → lista ordenada, ex. definida pelo Tony),
`requirements` (RF-… → nível) e `policy` (nível → evidências exigidas). Sem bloco `risk`, nada
muda. O SDQE não sugere nível nem valor.

### D-P2-07 — Evidências que uma política pode exigir (conjunto fechado)
`testes_oficiais` (critérios cobertos só por suíte oficial), `testes_passaram`,
`sem_excecao_humana`, `mutation_score_min: N` (N dado pela pessoa; nenhum valor padrão),
`execucao_manual` (roteiro manual executado e aprovado), `assercoes_revisadas` (`sdqe rastrear`).
Qualquer outra chave é erro de configuração (código 2).

### D-P2-08 — Gate por risco é opcional e só endurece
Nova opção `sdqe ciclo --gate-risco`. Para cada requisito, compara as evidências exigidas pelo
nível com as do ciclo; falta → motivo `evidencia_risco_insuficiente` (código 1). O risco
**nunca** remove um motivo existente (um requisito de risco baixo com teste falhando continua
reprovando). Requisito sem nível com política declarada → motivo `risco_nao_classificado`
(conservador). Manifest ganha bloco opcional `risk_gate`; `QualityGate` e seus enums não mudam,
para não quebrar run.v1, indicators.v1 e o painel.

### D-P2-09 — Autonomia baseada em evidência (Art. IX)
O bloco `risk_gate` diz, por requisito, `validacao_manual: necessaria | dispensavel`.
"Dispensável" só quando a política do nível declara `autonomia: true` **e** todas as evidências
exigidas estão presentes neste ciclo. Sem declaração, sempre "necessária". É informação para a
pessoa; o SDQE não pula nenhuma etapa por conta própria.

### D-P2-10 — CI/CD
Novo modelo `exemplos/ci/sdqe-gate-risco.yml` (bloqueante: falha o job com código 1 ou 2, resumo
por requisito no Step Summary, artefato `.sdqe/runs`), ao lado do consultivo, que continua como
está. Guia em `docs/p2/GATE-RISCO.md`. Sem segredo, sem IA no CI (`--sem-ia`), pinado no commit
do merge.

## Fora desta entrega
Thresholds ou níveis de risco padrão; mudar regras do motor para reduzir falsos positivos (exige
rodada nova e decisão do Tony, como no NO-GO da 0.2.0); aprovar casos do Golden; autenticação
forte de identidade.

## Depois do merge
Repetir o ensaio geral com IA real no Windows do Tony (`C:\repository\sdqe-validacao-020`).

## Registro

- **P2-001** — 05/12/2026 22:50 UTC: Tony aprovou D-P2-01 a D-P2-10 como recomendadas. Isso não
  autoriza merge, tag nem release, e não aprova nenhum caso do Golden.
