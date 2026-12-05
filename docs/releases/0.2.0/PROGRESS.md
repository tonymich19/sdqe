# SDQE 0.2.0 — Progresso real

Atualize ao fim de cada etapa e antes de compactar o contexto. Só marque concluído com evidência.

## Estado geral (05/12/2026, ~00:00 UTC)

| Etapa | Estado | Evidência |
| --- | --- | --- |
| M0 Contexto e baseline | **concluída** | `BASELINE.md`, `evidence/m0/`, matriz com 99 achados, verificador com testes |
| M1 Especificação e referência | **concluída**, salvo a adjudicação humana do Golden v2 (HD-05, com o Tony); HD-01..06 aprovadas (HUM-010..015) | `SPECIFICATION.md`, `ACCEPTANCE_CRITERIA.md`, `DECISIONS.md` |
| M2 Ingestão e fontes | **concluída**: classificação, fontes e normalização ligadas ao ciclo (`document_type`, `sources[]`, bloco `intake` no `analysis.json` 1.2). Análise cruzada entre fontes fica no M3 | `src/sdqe/intake/`, `evidence/m2/` |
| M3 Motor semântico | **concluída** (com o interino DEC-08.5 até a M5); runner do Golden v2 (AC-161) passa para a M7 | `src/sdqe/semantica/`, `evidence/m3/` |
| M4 Revisão e estabilidade | **concluída** | `src/sdqe/agents/revisor.py`, `src/sdqe/semantica/perguntas.py`, `src/sdqe/semantica/reuso.py`, `evidence/m4/` |
| M5 Ciclo de qualidade | **concluída** (DEC-09; interino DEC-08.5 removido) | `src/sdqe/agents/test_generator.py`, `src/sdqe/agents/coverage_impact.py`, `evidence/m5/` |
| M6 Segurança e regressões | **concluída, exceto a IA real** (não medida: CLI do container sem login em 05/12) | `src/sdqe/semantica/instrucao.py`, `src/sdqe/instalacao.py`, `evidence/m6/` |
| M7 Golden v2 e benchmark | **ferramentas prontas** (IA simulada); execução real bloqueada: CLI sem login e Golden sem adjudicação | `src/sdqe/golden_v2.py`, `src/sdqe/benchmark.py`, `evidence/m7/` |
| M8 | não iniciada | — |

## M0 — feito

- Contexto reconstruído: repositório (`864b61b`, 0.1.3), memória do projeto, PRs #1–#6,
  relatórios das rodadas 1–6, benchmark 0.1.1, validação 0.1.2, encerramento do M1.
- Baseline: 925 aprovados, 1 pulado, cobertura 93,53%, ruff e mypy limpos.
- Divergências DIV-01..06 registradas (`BASELINE.md` §5).
- Inventário: HIST-001..030, D-01..D-22, SEM-001..018, 31 observações (`TRACEABILITY.csv`).
  Os 23 testes de regressão nomeados da 0.1.2 e os testes de P-01..P-15 conferidos.
- Verificador `scripts/verificar_rastreabilidade.py` + `tests/unit/test_rastreabilidade_020.py`
  (26 testes). TDD: o teste que exige o verificador no `verificar.sh` falhou antes da mudança
  (`evidence/m0/tdd-vermelho-verificar-sh.txt`). `verificar.sh` e CI rodam o verificador.

## M1 — feito até agora

- `SPECIFICATION.md`: REQ-01..REQ-21.
- `ACCEPTANCE_CRITERIA.md`: 84 critérios; 79 testes planejados e os existentes ligados.
- `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `RISKS.md`, `REGRESSION_PLAN.md`,
  `BENCHMARK_PROTOCOL.md`, `RELEASE_GATE.md`.
- `DECISIONS.md`: HUM-001..009 recuperadas com fonte; HD-01..HD-06 pendentes (pedido único ao
  Tony); DEC-01..07.

- Golden v2 `golden/semantica-v2.json`: 41 casos sintéticos, 29 categorias, todos `proposta_ia` e
  `nao_aprovado`; `tests/unit/test_golden_020.py` (AC-160, 162, 163) confere estrutura, que todo
  trecho esperado está no documento de entrada e que nada está aprovado sem registro humano.
  O runner (AC-161) fica para a M3, quando o motor existir.

## M2 — feito até agora

- `src/sdqe/intake/classificacao.py`: 11 tipos, sugestão determinística por marcadores, tipo
  declarado prevalece (sugestão registrada), perfis por tipo (checklist, plano, suporte e
  desconhecido sem verificações funcionais e sem liberação). Ainda não ligado ao pipeline.
- `src/sdqe/intake/fontes.py`: `sources[]` com id, tipo, finalidade, autoridade (padrão
  `contexto`) e SHA-256; recusa URL, caminho fora do projeto, link simbólico e arquivo
  inexistente; uma só fonte `define_comportamento`; implementação só `localizacao`; conferência
  de trecho literal na fonte.
- `src/sdqe/intake/normalizacao.py`: elementos com fonte, linhas, texto literal e trecho; RF/CA
  pelo parser da 0.1.3 (mesmo `SpecDocument` nas demos); Gherkin com Background ligado,
  passos em ordem, tabelas e Examples; caso manual por tabela passo/resultado; prosa não vira
  critério; `conversao_suspeita` para tabela/definição citada e ausente, Then sem When,
  Outline sem Examples, Examples vazio, passo sem resultado; limitação registrada para tipos
  sem normalização dedicada.
- TDD: os testes falharam na coleta antes do código (`evidence/m2/tdd-vermelho-*.txt`).
- Ligação ao ciclo: `sdqe.json` ganha `document_type` e `sources[]` (validados ao carregar:
  tipo inválido, URL, caminho externo, link simbólico, id `spec` reservado e segunda fonte
  `define_comportamento` viram `ConfigError`). `intake/aplicacao.py` monta o bloco `intake`
  (tipos declarado/sugerido/efetivo, marcadores, fontes com SHA-256, perdas de conversão,
  limitações). Tipo sem verificações funcionais não vai para a IA nem recebe alertas de RF/CA;
  tipo que não libera fica todo bloqueado com o Warning `TIPO_FORA_DO_ESCOPO`.
- Regressão achada pelos testes do fluxo PRD: spec RF/CA com seção "Origem no PRD" era
  sugerida como `prd` e ficava toda bloqueada. Corrigido: estrutura RF + CA completa é spec
  funcional (teste novo `test_spec_rf_ca_que_cita_o_prd_continua_spec_funcional`).
- Compatibilidade: só o `analysis.json` sobe para 1.2; o manifest e os demais seguem 1.0/1.1 e
  recusam versão desconhecida (teste N-09 da 0.1.3 mantido sem alteração; DEC-06 ajustada).
  As duas demos continuam classificadas como `functional_spec`.
- Fim do M2: `scripts/verificar.sh` verde, 1009 aprovados, 1 pulado, 93,71%
  (`evidence/m2/verificar-fim-m2.txt`).

## M3 — feito

- `src/sdqe/semantica/` (novo): `proposta.py` (o que a IA pode propor: obrigações, evidências,
  dependências, assíncrono, conflitos; sem campo de não aplicável nem de decisão),
  `texto.py` (condição comum, verbos de obrigação, marcadores lógicos, literais, marcação de
  não aplicável, janela de tempo) e `motor.py` (`decide`, `gate_message`). Regras em DEC-08.
- Contratos: `Obligation`, `CriterionDecision`, `SemanticProblem`; `AnalysisReport` ganha
  `obligations`, `criterion_decisions`, `partially_released_criteria`,
  `pending_review_criteria`, `not_applicable_criteria`, `semantic_problems`,
  `decision_rules_version` (analysis 1.2).
- `spec_analyzer`: o prompt pede a decomposição (parte e) e recebe as fontes `esclarece` e
  `contexto` (nunca a implementação; texto mascarado; corte em 20 mil caracteres com aviso).
  Definição de termo vinda de fonte só vale com autoridade `esclarece` e trecho conferido.
  Sem decomposição, a decisão é a da 0.1.3 (todas as 1.012 regressões anteriores passam).
- Console: "os demais seguem" só quando algum critério segue (SEM-005, DIV-01).
- TDD: `evidence/m3/tdd-vermelho-motor.txt` (pacote inexistente) e
  `tdd-vermelho-fontes.txt`. Os testes de integração `test_ciclo_obrigacoes.py` foram
  escritos depois da ligação ao ciclo (não houve vermelho registrado para eles).
- Regressões achadas pela suíte e corrigidas: Warning `FRONTEIRA_ABERTA` deixava o critério
  sem testes (agora parcial por testabilidade continua recebendo testes, como na 0.1.3).
- Fim do M3: 1.046 aprovados, 1 pulado, 93,85% (`evidence/m3/verificar-fim-m3.txt`).

## M4 — feito

- Causas únicas e perguntas (`semantica/perguntas.py`): grupo por termo literal (ou par da
  contradição, ou critério); a pergunta sai de molde fixo com o que falta, por quê,
  obrigações, decisão e fonte; o texto da IA só aparece como "Hipótese da IA (não é regra)".
  `analysis.json` ganha `questions`, `cause_groups` e `semantic_summary`.
- Sinal da rejeição (SEM-006): critério que já escreve um sinal observável (não gravado,
  HTTP, estado em maiúsculas, desabilitado, mensagem, evento…) não recebe o alerta.
- Revisor (`agents/revisor.py`, HUM-013): seleção determinística, mesma instrução da análise
  numa sessão nova, sem decisão inicial, obrigações nem alertas; comparação por obrigação;
  divergência vai para pessoa (`divergencia_revisor`); concordância não é aprovação; teto
  `llm.revisao.max_chamadas` (20); custo, tokens, modelo e latência em `reviews`. Ligado ao
  ciclo depois da análise; critérios instáveis no histórico entram na seleção.
- Reaproveitamento (`semantica/reuso.py`, HUM-011) e `sdqe decidir`: só decisão de pessoa,
  presa à versão da pergunta e à chave completa (texto, obrigações, fontes, configuração,
  contrato, prompt, regras, modelo, dependências obrigatórias). Benchmark e Golden não usam.
  Decisão reaproveitada não volta ao revisor.
- TDD: vermelho registrado para perguntas/dedup e reuso (`evidence/m4/`). Os testes do
  revisor foram escritos antes do módulo, mas só rodaram depois dele (sem vermelho registrado).
- Fim do M4: 1.066 aprovados, 1 pulado, 93,83% (`evidence/m4/verificar-fim-m4.txt`).

## M5 — feito

- Geração por obrigação: `generation_restrictions` manda à IA `testar_somente` (obrigações
  liberadas) e `nao_testar` (retidas) por critério; a impressão digital da geração inclui as
  restrições. Critério parcial agora recebe testes só do que foi liberado (fim do DEC-08.5).
  Critério não aplicável não é gerado.
- Cobertura por obrigação (`coverage.json` 1.2): `obligations[]` com estado por obrigação,
  `obligation_totals`, `not_applicable`; critério com obrigação retida fica `coberto_parcial`
  mesmo com todos os testes passando; `extent` (integral/parcial/nenhuma) separado de
  `maturity` (experimental/qualificada/oficial). Não aplicável sai do denominador e dos
  indicadores (Validation Readiness).
- Gate: `--exigir-oficial` reprova com `cobertura_parcial`; o gate de qualidade lista
  `obrigacao_retida`.
- Compatibilidade: hash do schema `indicators.v1` conferido em teste (`test_compat_020.py`);
  relatórios 1.0/1.1 continuam legíveis.
- TDD: vermelho registrado em `evidence/m5/tdd-vermelho-cobertura.txt`.
- Risco novo RSK-14: sem OB-id no teste, a verificação é atribuída pelo critério.
- Fim do M5: 1.076 aprovados, 1 pulado, 93,89% (`evidence/m5/verificar-fim-m5.txt`).

## M6 — feito

- Instrução no documento (AC-150, DEC-10): `INSTRUCAO_NO_DOCUMENTO` (Warning) na spec,
  comentários HTML e fontes enviadas à IA; não muda decisão; o prompt diz que o documento é
  dado. Resposta fora do contrato continua recusada (AC-151). Segredos (AC-152): a nota e o
  autor de `sdqe decidir` passaram a ser mascarados (o teste de ciclo achou o vazamento).
- AC-002: instalador usa `sdqe.instalacao` (só login e método; nunca e-mail, organização ou
  chave), teste da dica de `llm.env_extra` (D-16), ZIP reprodutível conferido num clone
  limpo (AC-190). Instalação limpa, reinstalação e Quickstart sem IA validados a partir do
  ZIP (`evidence/m6/instalacao-limpa.txt`).
- IA real (AC-153, HIST-008, AC-150 com modelo): teste escrito
  (`test_isolamento_real_020_e_sem_residuos`), CLI 2.1.336 instalado em prefixo temporário,
  mas o CLI do container está sem login para processos filhos: **não medido**
  (`evidence/m6/ia-real-nao-medido.txt`). Nenhuma credencial foi copiada.
- TDD: vermelho registrado (`evidence/m6/tdd-vermelho-seguranca.txt`,
  `tdd-vermelho-regressoes.txt`).
- Fim do M6: 1.100 aprovados, 2 pulados (testes reais), 93,83%
  (`evidence/m6/verificar-fim-m6.txt`).

## M7 — ferramentas feitas, medição real pendente

- `sdqe golden --arquivo golden/semantica-v2.json` reconhece o formato 2.0 e roda cada caso
  pelo ciclo real num projeto temporário; comparação campo a campo pelas regras da DEC-11
  (fixadas antes de qualquer execução real); reservada só com `--incluir-reservada`; placar
  só com aprovação humana presa à versão.
- Parser aceita "Critérios de aceitação" além de "Critérios de aceite" (todos os documentos
  do Golden v2 usam essa forma e nenhum era lido).
- `sdqe benchmark` ganha `metrics_020`: concordância por obrigação entre execuções,
  pendentes, redundância, Jaccard das causas, perguntas por execução, problemas de conversão à
  parte; as métricas que precisam de referência por obrigação ficam "não medida" (HD-05).
- Execução sem IA: 28 casos de desenvolvimento, todos `nao_executado`
  (`evidence/m7/verificar-ferramentas-m7.txt`). Nenhum caso reservado foi rodado.
- Fim das ferramentas da M7: 1.111 aprovados, 2 pulados, 93,59%.

## Arquivos modificados nesta iniciativa

- novos: `docs/releases/0.2.0/*`, `scripts/verificar_rastreabilidade.py`,
  `tests/unit/test_rastreabilidade_020.py`
- alterados: `scripts/verificar.sh`, `.github/workflows/ci.yml` (verificador e ruff no script)
- M0/M1: nenhum código de `src/` alterado (regra da seção 31). M2: pacote novo
  `src/sdqe/intake/`; alterados `contracts/models.py` (IntakeInfo, analysis 1.2),
  `project.py` (document_type, sources), `pipeline.py` (run_cycle) e os schemas publicados
  `analysis.v1` e `sdqe-config.v1` (só campos opcionais). `indicators.v1` intacto.

## Testes executados

| Quando | Comando | Resultado |
| --- | --- | --- |
| M0 baseline | `scripts/verificar.sh` em `864b61b` | 925 passaram, 1 pulado, 93,53% |
| M0 TDD | `pytest tests/unit/test_rastreabilidade_020.py` antes da mudança do `verificar.sh` | 25 passaram, 1 falhou (esperado) |
| M0 fim | `scripts/verificar.sh` na branch | 951 passaram (925 + 26 novos), 1 pulado, 93,53%; verificador sem problemas (`evidence/m0/verificar-fim-m0.txt`) |
| M7 ferramentas | `scripts/verificar.sh` | 1111 passaram, 2 pulados, 93,59% (`evidence/m7/verificar-ferramentas-m7.txt`) |
| M6 fim | `scripts/verificar.sh` | 1100 passaram, 2 pulados, 93,83% (`evidence/m6/verificar-fim-m6.txt`) |
| M5 fim | `scripts/verificar.sh` (inclui pytest) | 1076 passaram, 1 pulado, 93,89% (`evidence/m5/verificar-fim-m5.txt`) |
| M4 fim | `scripts/verificar.sh` + `pytest` | 1066 passaram, 1 pulado, 93,83% (`evidence/m4/verificar-fim-m4.txt`) |
| M3 fim | `scripts/verificar.sh` + `pytest` | 1046 passaram, 1 pulado, 93,85% (`evidence/m3/verificar-fim-m3.txt`) |
| M2 fim | `scripts/verificar.sh` + `pytest` | 1009 passaram, 1 pulado, 93,71%; verificador sem problemas (`evidence/m2/verificar-fim-m2.txt`) |

## Pendências

- Decisões HD-01..HD-06: **aprovadas** pelo Tony em 04/12 22:52 UTC (HUM-010..015).
- Golden v2: adjudicação humana (HD-05).
- Verificador em modo `--estrito` falha por desenho até o fim (testes planejados e P0 abertos).

## 05/12/2026 — Adjudicação proposta e correção consolidada (M7b)

- 01:14 UTC: Tony propõe a adjudicação (10 expectativas certas, 2 com o SDQE certo, 3 com outra
  resposta, 4 não executados) e 7 causas raiz. Registrada como proposta (HD-07), sem HUM.
- RC-06 (commit e37b2fc): dependências escritas no critério; 10 regressões (TDD, vermelho em
  `evidence/m7b/tdd-vermelho-rc06.txt`).
- RC-01..05 e RC-07 no motor e nos prompts (7bd328e); 18 regressões (vermelho em
  `evidence/m7b/tdd-vermelho-rc.txt`).
- Gherkin e caso manual analisáveis; checklist e G2-037 avaliados sem IA (ambos passam).
- Golden com `history`; G2-004, 008, 017, 037, 040 na versão 2 (proposta).
- `scripts/verificar.sh`: 1149 passaram, 2 pulados, 93,75%.
- Rodada real dos casos de desenvolvimento enviada ao Windows do Tony (Remote Control).


## 05/12/2026 — Rodada final real e rodada 2 de correção (M7c)

- ~03:10 UTC: rodada real sobre a candidata 0c2a28b: 22 passaram, 6 falharam, 0 não executados
  (`evidence/m7b/ia-real-rodada-final-2026-12-05.md`).
- 02:14 UTC: Tony propõe a adjudicação dos 9 casos que passaram e pede a auditoria do avaliador
  (HD-08, DV-12..18, DEC-13). Rodada 2 de 2 do §29:
  - DEF-GOLDEN-001 parser (4c9af7e); achados canônicos (REQ-24); viabilidade operacional (REQ-23).
  - Avaliador: matriz `RUNNER_AUDIT.md`, estados novos, campos comparados; mutation testing do
    avaliador 12/12 (antes 5/12) (a9e423e).
  - Regressões G2-006, 023, 033, 039 (4b83fcf); Golden v3 proposto (d5b50a8).
  - `scripts/verificar.sh`: 1220 passaram, 2 pulados, 93,94% (`evidence/m7c/verificar-rodada2.txt`).
  - Regras do motor 0.2.0-m7.2; congelamento em c3996f7 (`evidence/m7c/congeladas.txt`).
- Rodada real dos 33 casos de desenvolvimento sobre c3996f7 pedida ao Windows do Tony.
- 03:01 UTC: Tony autoriza a rodada 3 como exceção ao §29 e propõe a adjudicação final (HD-09,
  DEC-14). Feito:
  - DEF-RUN-003, DEF-GHK-001, OBS-G2-RF-01 com TDD (0216195); causas confirmadas no detalhe da
    rodada c3996f7.
  - Avaliador D-19 (decomposição equivalente), IDs únicos, mutações M13..M16: 16/16 (43331bc).
  - Tipos de dependência DV-13 (e1204af); cobertura de propriedade atômica DV-17; variações
    sintéticas; Golden v4 proposto (G2-007, 019, 020 com histórico).
  - `scripts/verificar.sh`: 1282 aprovados, 2 pulados, 94,02% (`evidence/m7d/verificar-rodada3.txt`).
  - Regras do motor 0.2.0-m7.3; congelamento em `evidence/m7d/congeladas.txt`.
- ~03:50 UTC: rodada 3 real em 0b90477: 24/9/0, isolada (`evidence/m7d/ia-real-rodada3-2026-12-05.md`);
  FINAL_REPORT provisório NO-GO; reservada não executada.
- 03:48 UTC: decisões consolidadas propostas pelo Tony (HD-10): G2-007 v3, G2-019 v3, G2-044 v2,
  G2-046 v2 com histórico; MUD-01..06 registradas, sem código (não há rodada 4). NO-GO consolidado.
- 04:00 UTC: Tony confirma a HD-10 (HUM-016) e autoriza excepcionalmente a rodada 4, restrita a
  MUD-01..06. Feito:
  - HUM-016 registrado; 13 casos dev aprovados no Golden (33a58f0).
  - MUD-01..06 com TDD (ca8b1c4): `evidence/m7e/tdd-vermelho-mud01-06.txt`; regras do motor
    0.2.0-m7.4; REQ-28, AC-266..271, DEC-15, HD-11, OBS-GATE-01.
  - `scripts/verificar.sh`: 1309 aprovados, 2 pulados, 94,09%; avaliador 16/16.
  - Congelado em ec41aac (`evidence/m7e/congeladas.txt`); CI verde.
  - ~04:40 UTC: rodada real única em ec41aac: placar oficial 6/13; 23/10/0 nos 33 dev; 49
    chamadas isoladas, US$ 2,4981 (`evidence/m7e/ia-real-rodada4-2026-12-05.md`).
    OBS-R3-02 com causa confirmada; OBS-RD4-01/02 novas. FINAL_REPORT: NO-GO.

