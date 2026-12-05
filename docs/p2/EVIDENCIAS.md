# P2 — Evidências de validação

Base `main` 22c82eb, integrada com a `main` 14cb630 (P1, PR #19); branch `claude/project-thread-d60h6s` (PR #18, rascunho). Decisões aprovadas
em P2-001 (05/12/2026 22:50 UTC). IA simulada nos testes; nada aqui usou IA real.

## TDD
Cada frente começou com os testes vermelhos (`evidencias/tdd-vermelho-*.txt`):
reclassificação (módulo inexistente), gate por risco (`RiskConfig`/`risco` inexistentes),
calibração (comando inexistente). Depois da implementação, 43 testes novos verdes.

## Verificação completa (`scripts/verificar.sh`)
`evidencias/verificar.txt`: ruff, ruff format, mypy, rastreabilidade (0 problemas) e a suíte
inteira depois da integração com o P1: 1413 aprovados, 2 pulados, 1 xfail; cobertura 93,98% (mínimo 90%); código 0.
Os schemas publicados em `docs/schemas/` foram regenerados (`analysis`, `run`, `sdqe-config`;
só campos opcionais novos).

## Demonstração no CLI, sem IA
`evidencias/demo-cli-sem-ia.txt` (fixture `app_python`, níveis fictícios):
- `ciclo --sem-ia --gate-risco`: RF-001 reprova por falta de suíte oficial (código 1); RF-002,
  com tudo presente e autonomia declarada, fica com validação manual "dispensável".
- `ciclo --sem-ia` com o mesmo `sdqe.json`: código 0, sem `risk_gate` (o bloco é ignorado sem
  a opção).
- `calibrar`: 2 execuções comparáveis, 4/4 critérios iguais; "nenhum confirmado por pessoa".

## Contratos afetados (todos aditivos)
- `analysis.json`: `severity_reclassification` opcional em obrigações e alertas;
  `unconfirmed_reclassifications` e `expired_reclassifications` (padrão vazio). A
  `schema_version` **não** mudou de propósito: ela entra na chave das decisões humanas, e
  mudá-la faria todas as exceções do Human Override expirarem.
- `manifest.json` (run.v1): `risk_gate` opcional. `quality_gate` e seus enums sem mudança;
  dois códigos novos de motivo (`evidencia_risco_insuficiente`, `risco_nao_classificado`) só
  com `--gate-risco`.
- `sdqe.json`: bloco opcional `risk`.
- Novos: `.sdqe/reclassificacoes.jsonl` (log separado do de decisões, para não mudar o leitor
  do Human Override) e `.sdqe/calibracao/calibration-*.json`.
- `indicators.v1` e o painel: sem mudança.

## Riscos residuais
- A reclassificação tem a mesma limitação de identidade do Human Override (D-HO-03); por isso
  ela não libera nada. O pré-requisito de identidade forte do ROADMAP continua aberto.
- `mutation_score_min` usa o score da execução inteira, não por requisito.
- A consistência compara só execuções com a mesma spec, regras e modelo; não mede variação
  entre modelos nem entre versões de regras.
- Falsos positivos só aparecem quando uma pessoa age; o número não é a taxa real de falso
  positivo da IA. A calibração do motor (OBS-R3-02 etc.) e o Golden (HD-11, 20 casos dev,
  13 reservados) continuam pendentes do Tony.
- O modelo de CI precisa ter o commit fixado (AJUSTE 2) depois do merge; ainda não rodou no
  Actions.
- Depois do merge: repetir o ensaio geral com IA real no Windows do Tony.
