# Compatibilidade dos artefatos (0.1.3)

A 0.1.3 muda dois contratos gravados em `.sdqe/runs/<run_id>/`. Esta página diz, sem
exagero, quem consegue ler o quê.

## O que mudou

| Artefato | schema_version | Campos novos |
|---|---|---|
| `manifest.json` (`kind: run`) | `1.1` | `quality_gate` (código, status, perfil e motivos), `data_origin`, hashes novos em `inputs` (configuração, aprovações, testes aprovados, suíte oficial, resultados manuais, revisões de falha, equivalências, equivalências da spec, rastreabilidade, implementações mutantes da spec e decisões do PRD), `inputs.test_files` e `artifact_sha256` (RF-009) |
| `mutation.json` (`kind: mutation`) | `1.1` | `suite`, `tests_sha256`, `source_sha256` |
| `registros_humanos.json` (`kind: human_records`) | `1.0` | artefato novo do ciclo; entradas de rastreabilidade com `valid` e `invalid_reasons` |
| `.sdqe/rastreabilidade.json` (arquivo do projeto) | `1.1` quando gravado por `sdqe rastrear` | `test_file`, `test_sha256`, `criteria_sha256` em cada entrada |
| `.sdqe/indicadores/indicators.v1.json` | `1.0` | documento novo (`sdqe indicadores`) |

Os outros artefatos continuam em `1.0`, sem mudança de campos.

## Leitores 1.1 (SDQE 0.1.3)

A 0.1.3 lê os artefatos `1.0` gravados pelas versões 0.1.0 a 0.1.2. Campos que não existiam
ficam com o valor que diz "não registrado": `quality_gate` ausente, `data_origin`
`nao_declarada`, hashes novos `null`, `test_files` `null` e `artifact_sha256` vazio. Sem
esses dois campos, nenhuma evidência da execução pode ser conferida por hash: ela nunca
sustenta "conforme" nem fonte complementar (RF-009). A camada de indicadores trata esses casos como dado
ausente ou desatualizado, nunca como aprovado.

## Leitores 1.0

O SDQE 0.1.2 rejeita artefatos 1.1. Os contratos da 0.1.2 fixam `schema_version` em `1.0` e
recusam campos desconhecidos (`extra="forbid"` no Pydantic e `additionalProperties: false`
nos schemas publicados). Qualquer outro leitor que valide com os schemas da 0.1.2 também
rejeita um `manifest.json` ou `mutation.json` gravado pela 0.1.3. Um arquivo de
rastreabilidade gravado por `sdqe rastrear` (schema_version `1.1`) também é rejeitado pela
0.1.2; arquivos escritos à mão em `1.0` continuam válidos nas duas versões.

A compatibilidade é só para frente: a 0.1.3 lê o que a 0.1.2 gravou, e a 0.1.2 não lê o que a
0.1.3 grava. Para voltar à 0.1.2, use uma pasta `.sdqe/runs/` gravada por ela, ou apague as
execuções gravadas pela 0.1.3. O teste `tests/unit/test_contratos_013.py` valida um manifest
e um mutation.json da 0.1.3 contra os schemas congelados da 0.1.2
(`tests/fixtures/schemas-0.1.2/`) e confere essa rejeição.

## 0.2.0 (em desenvolvimento, branch da iniciativa)

- Só `analysis.json` e `coverage.json` sobem para `schema_version` `1.2`. Os campos novos são
  aditivos: obrigações, decisões por critério, perguntas, grupos de causa, revisões,
  `intake`, cobertura por obrigação (`obligations`, `obligation_totals`, `not_applicable`,
  `extent`, `maturity`). `manifest`, `mutation` e os demais continuam em `1.0`/`1.1`.
- A 0.2.0 lê os artefatos `1.0` e `1.1` das versões anteriores com a mesma interpretação
  (`tests/unit/test_compat_020.py`). Como nas versões anteriores, a compatibilidade é só para
  frente: a 0.1.3 rejeita um `analysis.json` ou `coverage.json` `1.2`.
- `indicators.v1` não mudou na 0.2.0 (hash do schema 1.0 conferido em teste, sobre a cópia
  congelada em `tests/fixtures/schemas-indicators-1.0/`); critério marcado como não aplicável
  sai do denominador dos indicadores.
- `sdqe.json` aceita `document_type` e `sources[]` (opcionais). Decisões de pessoa ficam em
  `.sdqe/decisoes-humanas.jsonl` (nova; gravada por `sdqe decidir`).

## Indicadores 1.1 (M4.0 do dashboard)

- `sdqe indicadores` grava `.sdqe/indicadores/indicators.v1.json` com `schema_version` `1.1`.
  `kind` (`indicators`) e `indicators_version` (`indicators.v1`) não mudam. Decisão D-M40-04,
  aprovada pelo Tony em 06/12/2026.
- Os campos novos são aditivos e opcionais: `items[].detail` (cópia dos artefatos com a fonte de
  cada campo, tabela em `docs/indicadores-detalhe.md`), itens dos critérios bloqueados em
  `specification_quality`, `counts.critical`, `warning`, `info` e `critical_problems`,
  `breakdown.by_operator` dos dois Mutation Scores, `gate_context` do Quality Gate,
  `runs[].quality_gate_status`, `glossary`, `change_impact` e `evidence[].excerpt` preenchido.
- Nenhuma fórmula, classificação, regra de seleção ou regra do Quality Gate muda: a projeção 1.0
  de um documento 1.1 (`sdqe.indicadores.compat.projetar_1_0`) é igual ao documento que a 1.0
  calcula para as mesmas execuções (`tests/unit/test_indicadores_equivalencia.py`).
- O schema publicado aceita `schema_version` `1.0` e `1.1`: a 1.1 lê documentos 1.0, e o
  `--verificar` não exige deles as regras novas. Leitores do schema 1.0 rejeitam documentos 1.1
  (`additionalProperties` falso e `schema_version` fixo); a cópia do schema 1.0 fica em
  `tests/fixtures/schemas-indicators-1.0/` e o teste confere essa rejeição. Como nas versões
  anteriores, a compatibilidade é só para frente.
- O painel (M3) aceita os dois: o validador gerado vem do schema publicado.
