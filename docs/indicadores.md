# Camada de indicadores (0.1.3, M1 do dashboard)

`sdqe indicadores` lê as execuções gravadas em `.sdqe/runs/` e grava
`.sdqe/indicadores/indicators.v1.json`. O documento segue o contrato `indicators.v1`
(`docs/schemas/indicators.v1.schema.json`). A spec, com os critérios CA-001 a CA-109, está em
`docs/requisitos-indicadores.md`. Esta camada não tem frontend; o dashboard (M2 em diante)
só lê este documento.

O pacote `sdqe.indicadores` importa apenas `sdqe.contracts`. A referência (os hashes atuais
do projeto) e os IDs da spec atual vêm do comando. Sem acesso ao projeto, a referência são
os inputs do último ciclo (`reference.source = "execucao_base"`).

## Os sete indicadores

| Indicador | Métrica principal | Secundárias |
|---|---|---|
| `specification_quality` | Validation Readiness = critérios liberados / critérios encontrados | |
| `requirement_coverage` | coberto / elegíveis (coberto, coberto_parcial, sem_teste) | Reviewed Coverage |
| `specification_compliance` | conformidade comprovada = critérios `conforme` / todos | |
| `test_pass_rate` | passou / testes automáticos | Manual Pass Rate |
| `code_mutation_score` | Killed / (Killed + Survived) | proporção classificada e pontuável |
| `specification_mutation_score` | Killed / (Killed + Survived) | proporção classificada e pontuável |
| `quality_gate` | cópia do bloco `quality_gate` do manifest | |

Os percentuais têm 1 casa decimal, com arredondamento meia unidade para cima, em aritmética
decimal. Sem denominador, o valor é `null` e aparece como N/A.

## Três campos, três perguntas

- `classification` (`adequado`, `atencao`, `critico` ou `null`) diz a qualidade medida.
- `availability` (`disponivel`, `ausente`, `incompleto`, `invalido`, `nao_aplicavel`) diz se há
  dado. `incompleto` nunca convive com `adequado`; `ausente` e `invalido` não têm classificação.
- `freshness` (`atual` ou `desatualizado`) diz se a medição confere com os hashes atuais
  exigidos pelo indicador (`required_inputs`). Uma medição desatualizada mantém a
  classificação medida e lista `mismatched_inputs`.

O `snapshot` repete essa separação para o documento inteiro: `temporal` (medições atuais ou
não), `completeness` (o que falta, está incompleto ou inválido) e `quality` (contagens por
classificação e Critical sem resolução). Um snapshot consistente pode estar incompleto, e
nenhum dos dois significa aprovado.

## Seleção da medição

Para cada indicador vale a execução mais recente cujo artefato é válido e cujos hashes
exigidos conferem com a referência, preferindo uma execução completa. Uma tentativa posterior
que falhou, ficou incompleta ou gravou artefato inválido não é usada, mas aparece em
`latest_attempt` e em `snapshot.newer_failed_attempts`.

## Histórico de Critical

Cada medição `critico` entra em `critical_history` com os itens que a causaram (critérios,
testes ou códigos de motivo). Um item só fica resolvido de dois modos:

- `revalidado`: uma medição posterior, disponível e atual, contém o item e não o conta como
  crítico;
- `especificacao_alterada`: um `impact.json` posterior lista o critério como `removido` e ele
  não está na spec atual.

Um item que só deixou de aparecer continua pendente.

## Conformidade conservadora

`conforme` exige teste que passou, evidência revisada (`aprovado_humano` ou `oficial`) e uma
entrada da rastreabilidade com origem `pessoa` e cobertura `completa` para o critério e o
teste. Essa entrada é a revisão humana de que as asserções verificam o critério. Sem ela, o
critério fica `indicio_conformidade` com o motivo `assercoes_nao_revisadas`.

A entrada é gravada por `sdqe rastrear TESTE --criterio ID --cobertura completa --por NOME`,
com o arquivo do teste, o sha256 dele e o hash de cada critério. Com ela, o critério só fica
`conforme` se tudo pode ser conferido (RF-009). A primeira condição que falha dá o motivo:

| Condição | Motivo |
|---|---|
| manifest com `artifact_sha256` de `coverage` e `registros_humanos`, e `registros_humanos.json` legível | `evidencia_nao_verificavel` |
| entrada com `test_sha256` e hash de cada critério | `rastreabilidade_nao_verificavel` |
| teste e critérios iguais aos revisados (o ciclo confere em `registros_humanos.json`) | `rastreabilidade_desatualizada` |
| `test_sha256` igual ao do arquivo em `inputs.test_files` da execução, e `traceability_sha256` de `registros_humanos.json` igual ao do manifest | `rastreabilidade_incompativel` |

Uma falha só vira `nao_conforme_confirmado` com revisão humana válida de origem `codigo`
(`sdqe revisar-falha`). Sem revisão válida, a falha fica `falha_em_investigacao`, que
continua impedindo `adequado`.

## Hashes verificáveis (RF-009)

Todo manifest grava `inputs.test_files` (path e sha256 de cada arquivo de teste, na ordem do
`tests_sha256`, que se recalcula a partir da lista) e `artifact_sha256` (sha256 de cada
artefato gravado). A camada confere os dois:

- um artefato com sha256 diferente do gravado é inválido (`artefato_adulterado`); o indicador
  usa uma execução anterior íntegra, se houver, e lista a adulterada em
  `newer_failed_attempts`;
- um `test_files` que não recalcula o `tests_sha256` gravado é tratado como ausente.

## Fontes e evidências

Cada indicador tem uma fonte primária (`source.run_id`), e todos os artefatos do cálculo vêm
dela. A única fonte complementar permitida é o `test_quality.json` de `sdqe qualificar` no
Test Pass Rate, usado só quando app, testes e configuração conferem com a fonte primária e
o `file_sha256` de cada teste usado é igual ao sha256 do mesmo arquivo em `inputs.test_files`
da fonte primária. Um `file_sha256` diferente dá `complemento_incompativel`, com os testes em
`items`; um que não pode ser conferido (sem `test_files`, `test_files` inconsistente, teste sem
arquivo ou sem `file_sha256`) dá `complemento_nao_verificavel`. Os hashes conferidos ficam em
`hashes_checked`.

As evidências citam um artefato (`<run_id>/<kind>`, com `sha256`) e um JSON Pointer.
`sdqe indicadores` verifica a integridade antes de gravar e não grava se houver violação.
`--verificar` faz a mesma verificação depois: `evidencia_inexistente`,
`artefato_inexistente`, `execucao_inexistente`, `hash_divergente`, `ponteiro_invalido` e
`id_inexistente`.

## Limitações conhecidas

- `artifact_sha256` detecta alteração de um artefato depois da execução, não de um manifest
  reescrito por inteiro: quem altera o manifest pode gravar hashes novos. O hash não é uma
  assinatura.
- Entradas de rastreabilidade escritas à mão, sem hashes, nunca sustentam `conforme`; é
  preciso registrá-las de novo com `sdqe rastrear`.
- Execuções anteriores ao hardening não têm `test_files` nem `artifact_sha256`: nenhuma
  evidência delas sustenta `conforme` ou fonte complementar.
- Execuções da 0.1.2 não têm os hashes novos nem `quality_gate`. Seus indicadores ficam
  desatualizados (`config_sha256` e outros) e o Quality Gate fica ausente.
- Validation Readiness desconta só os critérios de `blocked_criteria`. O `analysis.json` não
  liga critério a requisito, então um requisito bloqueado sem os critérios listados não é
  descontado.
- Classificação humana de mutantes (N-05) ficou fora do M1. O estado Indeterminado só aparece
  se vier do relatório.
- A Specification Mutation da própria camada de indicadores não foi executada: é validação
  pendente do M6.
