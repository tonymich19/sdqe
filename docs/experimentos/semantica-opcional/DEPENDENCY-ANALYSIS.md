# Análise de dependências: o que depende da análise semântica

Experimento de 07/12/2026 (pedido do Tony às 10:47 UTC). Branch `claude/project-thread-coaas9`, sobre a ponta do PR #24 (`9bc73b4`), que contém o PR #22 e o PR #23. Nada foi para a `main` e nenhuma release foi publicada.

Este documento é também a especificação (SDD) da opção experimental `sdqe ciclo --sem-analise-semantica`. Os requisitos NS-01 a NS-09 estão no fim, e cada um tem teste em `tests/integration/test_sem_analise_semantica.py`.

## 1. Onde a análise semântica roda hoje

Tudo acontece na etapa `analysis` do `run_cycle` (`src/sdqe/pipeline.py`):

| Peça | Código | Chamada de IA | O que produz |
| --- | --- | --- | --- |
| Análise semântica | `spec_analyzer._semantic` | `analise_semantica` (1 por ciclo) | achados (ambiguidade, termo indefinido, contradição, detalhe em aberto) e a `SemanticReview` por critério |
| Decomposição semântica | `spec_analyzer._decompositions` → `semantica.motor.decide` | nenhuma (usa a `SemanticReview`) | obrigações explícitas por critério, partes não resolvidas, conflitos |
| Revisão semântica | `agents/revisor.review_sensitive` | `revisao_semantica:<CA>` (até 20 por ciclo) | segunda leitura dos critérios sensíveis |
| Comparação semântica spec × PRD | `spec_analyzer._prd_semantic` | `comparar_prd` (1 por ciclo, só com PRD) | alertas de divergência com o PRD |

As quatro peças só rodam quando a etapa recebe um `llm`. A opção nova passa `None` só para essa etapa. A IA continua disponível para a geração de testes.

A comparação semântica com o PRD entrou no escopo desligado porque roda dentro da mesma etapa e é análise semântica por IA. Ficaram ligadas a análise do PRD (`sdqe prd`, `analise_prd`, que levanta perguntas antes da spec) e as checagens estruturais spec × PRD (`_prd_structural`). Essa é uma escolha de implementação; se o Tony quiser a comparação ligada no cenário B, a troca é de uma linha.

## 2. O que já degradava bem (achado principal)

O motor já sabia funcionar sem a revisão semântica. Com `semantic_ran=False`, o `decide` cria **uma obrigação implícita por critério**, com o texto inteiro do critério, decisão `liberado` e testabilidade `indeterminada`. Com isso:

- a geração recebe todos os critérios estruturalmente válidos, sem as restrições "testar somente / não testar";
- a cobertura por obrigação vira cobertura por critério, que é exatamente "critério de aceitação como unidade de validação e rastreabilidade";
- o gate continua bloqueando o que a validação **estrutural** acusa como Critical (requisito sem critério, por exemplo).

Por isso a mudança no núcleo foi pequena (cerca de 30 linhas em `pipeline.py` e `cli.py`, mais o módulo `dimensoes.py`). Nenhum contrato existente mudou: `analysis.json` continua 1.3 com `semantic_review: "nao_executada"`, o manifest continua 1.1, e o `QualityGate` não ganhou campo novo.

## 3. Componente por componente

| Componente | Depende da semântica? | No cenário B |
| --- | --- | --- |
| Validação estrutural (parser, IDs, requisito sem critério, N/A, instruções embutidas, perda de conversão) | Não | Igual ao A |
| Análise do PRD (`analise_prd`, perguntas antes da spec) | Não | Igual ao A |
| Checagem estrutural spec × PRD | Não | Igual ao A |
| Comparação semântica spec × PRD | Sim | Não avaliada |
| Achados semânticos (Warning/Critical por ambiguidade, termo indefinido, contradição) | Sim | Não avaliados. Critério ambíguo **não é bloqueado** e recebe teste |
| Decomposição em obrigações | Sim | Uma obrigação implícita por critério |
| Liberação parcial (`liberado_parcialmente`, `obrigacao_retida` no gate) | Sim | Não acontece |
| Revisor de critérios sensíveis | Sim | Não roda |
| Perguntas e grupos de causa (`questions`, `cause_groups`) | Parcial | Só as de origem estrutural |
| Histórico de decisões (`historico-decisoes.jsonl`, `sdqe divergencias`) | Sim | Não é gravado: só grava com revisão semântica executada |
| Reuso de decisão humana e Human Override | Parcial | Funciona, mas exceções gravadas para obrigações semânticas não casam com a obrigação implícita |
| Reclassificação de severidade (P2) | Parcial | Só há alertas estruturais para reclassificar |
| Geração de testes por IA | Não (só usa as restrições quando existem) | Roda em todos os critérios liberados pela estrutura |
| Test Specification (P1) | Não | Igual ao A |
| Execução de testes | Não | Igual ao A |
| Specification Compliance (cobertura por critério) | Fraca | Medida por critério, nunca "parcial por obrigação" |
| Rastreabilidade critério → teste | Não (pelo ID no nome do teste) | Igual ao A |
| Code Mutation Testing | Não | Igual ao A (depende da suíte gerada) |
| Specification Mutation Testing | Não (não lê `analysis.json`) | Igual ao A (depende da suíte gerada) |
| Change Impact Analysis | Não (diff estrutural da spec) | Igual ao A |
| Gate por risco (P2) | Parcial (lê exceções humanas) | Funciona |
| Indicador Specification Quality | Sim | Fica `atencao` com o motivo `somente_estrutural`, nunca `adequado` |
| Demais indicadores e dashboard | Não | Iguais |

## 4. O que a opção acrescenta (e só no modo experimental)

1. **`dimensoes.json`** (artefato novo, `schema_version 0.1-experimental`): lista cada dimensão com o estado `avaliada`, `nao_avaliada`, `nao_aplicavel`, `nao_solicitada` ou `falhou`, lido das etapas. As três dimensões semânticas aparecem sempre como `nao_avaliada`, com o motivo "desativada por --sem-analise-semantica".
2. **Motivo novo no Quality Gate**: `dimensao_nao_avaliada`, com os itens `analise_semantica`, `decomposicao_semantica` e `revisao_semantica` (mais `comparacao_semantica_prd` quando há PRD).
3. **Resumo**: "Modo experimental: análise semântica desativada", "Dimensões não avaliadas: …" e "Dimensões avaliadas: …".

### Decisão em aberto para o Tony (D-NS-01)

Como o contrato do gate só tem quatro status, o motivo `dimensao_nao_avaliada` foi tratado como a exceção humana:

- no perfil **oficial** (`--exigir-oficial`), ele **reprova**;
- no perfil **padrão**, ele sozinho não reprova, mas o status deixa de ser `aprovado` e vira `aprovado_com_excecoes`.

O problema é que o dashboard descreve `aprovado_com_excecoes` como "o único motivo é exceção humana autorizada". As alternativas são: (a) manter assim e ajustar o texto do dashboard; (b) criar um status próprio, `aprovado_escopo_parcial`, o que muda o contrato `indicators.v1` e o frontend; (c) reprovar sempre. Recomendo (b) se o modo virar opção oficial, e (a) enquanto for experimental. No piloto, nenhum projeto chega perto de aprovar, então isso não afeta os números.

## 5. Requisitos da opção (SDD) e testes (TDD)

| ID | Requisito | Teste |
| --- | --- | --- |
| NS-01 | Com a opção, nenhuma chamada `analise_semantica`, `revisao_semantica:*` ou `comparar_prd` é feita; a geração por IA continua; a execução completa | `test_ns01_…` |
| NS-02 | Cada critério vira uma obrigação implícita (unidade = critério de aceitação); `analysis.json` continua 1.3 | `test_ns01_…` |
| NS-03 | O gate lista as dimensões não avaliadas (`dimensao_nao_avaliada`) e nunca dá `aprovado` | `test_ns03_…` |
| NS-04 | `dimensoes.json` registra o estado de cada dimensão, sem simular resultado | `test_ns04_…` |
| NS-05 | O resumo diz que o modo é experimental e lista as dimensões | `test_ns05_…` |
| NS-06 | No perfil oficial, a dimensão não avaliada reprova | `test_ns06_…` |
| NS-07 | Sem a opção, nada muda (nem artefato, nem motivo, nem resumo) | `test_ns07_…` |
| NS-08 | `--sem-analise-semantica` e `--sem-ia` são mutuamente exclusivas; a opção liga o modo pela CLI | `test_ns08_…` (2) |
| NS-09 | Os indicadores não aprovam a qualidade semântica: Specification Quality nunca fica `adequado` e o gate do indicador mostra o motivo | `test_ns09_…` |

Verificação completa (`scripts/verificar.sh`): ruff, mypy strict, 1517 testes passaram, 2 pulados, 1 xfail, cobertura de 94,06%.
