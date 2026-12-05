# P2 — Requisitos e critérios de aceitação

Base: decisões D-P2-01..10 (`README.md`). Cada CA tem teste em `tests/unit/test_p2_*.py` ou
`tests/integration/test_p2_*.py` (o ID aparece no nome ou na docstring do teste).
IA simulada nos testes; pessoas e textos são fictícios.

## RF-P2-01 — Reclassificação humana de severidade (D-P2-01..03)

- CA-P2-001: `sdqe reclassificar OB --para Warning --por P --justificativa J` num terminal, com o
  ID do alvo digitado, grava uma linha `RS-…` em `.sdqe/reclassificacoes.jsonl` com `original`,
  `to`, `by`, `on`, `justification`, `origin = terminal_interativo`, `status = confirmada` e a
  chave por conteúdo do critério.
- CA-P2-002: sem `--justificativa` (ou só espaços) nada é gravado e o código é 2.
- CA-P2-003: fora de terminal a linha fica `nao_confirmada`, sem efeito na análise, e aparece em
  `unconfirmed_reclassifications`; `--confirmar RS-…` num terminal, digitando o ID do alvo, a
  torna efetiva; fora de terminal `--confirmar` não grava nada (código 2).
- CA-P2-004: no ciclo seguinte, a obrigação (ou o alerta) ganha `severity_reclassification`;
  o campo `severity` continua o original; `decision`, `blocked_criteria`, testes gerados e o
  Quality Gate não mudam.
- CA-P2-005: se o texto do critério muda, a reclassificação expira: some da obrigação e o ID
  aparece em `expired_reclassifications`.
- CA-P2-006: reclassificar de volta para a severidade original revoga (o bloco some); o
  histórico continua no arquivo, que só recebe linhas no fim.
- CA-P2-007: alvo inexistente, alvo sem severidade, alerta sem critério ou `--para` igual à
  severidade efetiva: erro, nada gravado, código 2.
- CA-P2-008: o resumo do ciclo mostra "Critical → Warning", quem, a justificativa e que a
  reclassificação não libera nada nem autentica quem decidiu.

## RF-P2-02 — Relatório de calibração (D-P2-04, D-P2-05)

- CA-P2-010: `sdqe calibrar` grava `.sdqe/calibracao/calibration-<id>.json` e imprime o resumo;
  não chama IA nem altera análises, logs ou Golden.
- CA-P2-011: a tabela de dimensões conta obrigações por (severidade, testabilidade, decisão)
  e destaca `critical_sem_bloqueio` e `bloqueio_sem_critical`.
- CA-P2-012: consistência: execuções com a mesma spec, a mesma versão de regras e o mesmo
  modelo formam um grupo; em cada grupo com 2+ execuções, cada critério conta como
  concordante só se decisão e severidade forem iguais em todas; divergentes são listados.
- CA-P2-013: falsos positivos só por ato humano efetivo: Critical rebaixados por
  reclassificação e obrigações Critical liberadas por exceção, sobre o total de Critical.
  Sem nenhum ato humano, o número é 0 e o texto diz "nenhum confirmado por pessoa", nunca
  "nenhum falso positivo".
- CA-P2-014: com `--golden ARQ`, conta casos por aprovação efetiva (aprovado por pessoa ou
  pendente) e por divisão; com `--golden-relatorio ARQ` (saída de `sdqe golden --saida`),
  repete o placar oficial (só aprovados por pessoa). Sem os arquivos, a seção diz "não
  informado". Nenhuma aprovação é gravada.
- CA-P2-015: nenhuma meta nem limite aparece no relatório; o código de saída é 0 (2 em erro de
  configuração ou sem análise).

## RF-P2-03 — Risco declarado por pessoa (D-P2-06, D-P2-07)

- CA-P2-020: sem bloco `risk` no `sdqe.json`, nada muda (gate e manifest iguais aos de antes).
- CA-P2-021: `risk.levels` (lista não vazia, sem repetição), `risk.requirements` (RF → nível
  existente) e `risk.policy` (nível existente → evidências). Chave desconhecida, nível
  inexistente ou `mutation_score_min` fora de 0..100: erro de configuração (código 2).
- CA-P2-022: evidências aceitas: `testes_passaram`, `testes_oficiais`, `sem_excecao_humana`,
  `execucao_manual`, `assercoes_revisadas`, `mutation_score_min` e `autonomia` (permissão, não
  evidência). Nenhuma tem valor padrão ligado.

## RF-P2-04 — Gate por risco (D-P2-08, D-P2-09)

- CA-P2-030: `sdqe ciclo --gate-risco` sem bloco `risk`: erro de configuração (código 2).
- CA-P2-031: com o bloco, o manifest ganha `risk_gate` com, por requisito, nível, evidências
  exigidas, presentes, faltantes e `manual_validation`.
- CA-P2-032: requisito com evidência faltante → motivo `evidencia_risco_insuficiente` (código 1).
- CA-P2-033: requisito sem nível → motivo `risco_nao_classificado` (código 1).
- CA-P2-034: o gate por risco nunca remove motivo: um requisito de nível sem exigências com
  teste falhando continua reprovando por `testes_falharam`.
- CA-P2-035: `manual_validation = dispensavel` só com `autonomia: true` no nível e nenhuma
  evidência faltante; caso contrário `necessaria`.
- CA-P2-036: sem `--gate-risco`, mesmo com bloco `risk`, nem motivo nem `risk_gate` aparecem.
- CA-P2-037: `QualityGate` (status, perfil, códigos) e os enums de run.v1/indicators.v1 não
  mudam.
- CA-P2-038: definições das evidências, por requisito (critérios não aplicáveis ficam fora):
  `testes_passaram` = há ao menos um teste, todos passaram e nenhum critério está
  `sem_teste`, `nao_medido` ou `bloqueado_critical`; `testes_oficiais` = há ao menos um teste e
  todo critério com teste tem origem `oficial`; `sem_excecao_humana` = nenhum critério com
  exceção humana; `execucao_manual` = todo critério tem roteiro manual com status `passou`;
  `assercoes_revisadas` = todo critério com teste tem ao menos uma revisão de asserções
  (`sdqe rastrear`) válida contra os arquivos atuais;
  `mutation_score_min: N` = referência da mutação passou e o score do ciclo é ≥ N (o score é
  da execução inteira, não por requisito).

## RF-P2-05 — CI/CD (D-P2-10)

- CA-P2-040: `exemplos/ci/sdqe-gate-risco.yml` roda `sdqe ciclo --sem-ia --gate-risco`, publica
  `.sdqe/runs` como artefato, escreve o resumo por requisito no Step Summary e falha o job com
  código 1 ou 2; o workflow consultivo não muda.
