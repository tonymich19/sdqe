# Hardening do M1 (0.1.3): evidências

Data: 04/12/2026. Sem IA, exceto a revisão da spec.

## Correções

| Pedido | O que mudou | Testes negativos |
|---|---|---|
| Verificação efetiva de `file_sha256` | O manifest grava `inputs.test_files`; o `tests_sha256` se recalcula a partir dele. O complemento de `qualificar` só entra se o `file_sha256` de cada teste usado é igual ao do arquivo em `test_files` da fonte primária | hash incorreto (CA-101), fonte complementar não verificável (CA-102), `test_files` inconsistente (CA-103), hash não hexadecimal |
| Hash da rastreabilidade | `sdqe rastrear` grava `test_file`, `test_sha256` e `criteria_sha256`; o ciclo confere cada entrada em `registros_humanos.json` (`sem_hash`, `teste_inexistente`, `teste_alterado`, `criterio_alterado`) | CA-104, CA-105 (teste e critério alterados, entrada sem hash, teste apagado) |
| Evidência adulterada, incompatível ou não verificável não sustenta conformidade | O manifest grava `artifact_sha256`; artefato alterado fica inválido (`artefato_adulterado`). `conforme` exige artefatos com hash, entrada com hash, entrada válida e compatível com a execução | arquivo adulterado após a execução (CA-100, unitário e na demo real), rastreabilidade desatualizada (CA-106), sem hash (CA-107), incompatível (CA-108), evidência inexistente (CA-109: `registros_humanos.json` apagado ou adulterado, manifest sem hashes) |

## Mutantes sobreviventes da validação anterior (17)

Execução analisada: `20261204T195808Z-8bb806` (40 mutantes, 18 Killed, 17 Survived, 5 Invalid).
Cada mutante foi reaplicado à mão no código atual e os testes da camada rodaram de novo
(`tests/unit/test_indicadores*.py`, `test_contratos_013.py`, `test_schemas.py`).

| # | Mutante | Área | Classificação | Evidência | Depois |
|---|---|---|---|---|---|
| 1 | `contracts/indicators.py:59` `inferred=False -> True` | Quality Gate | Lacuna real | A métrica do Quality Gate usa o default; nenhum teste conferia `inferred` | Killed por `test_metricas_nao_sao_inferidas_sem_motivo` |
| 2 | `indicadores/__init__.py:74` `== -> !=` | Seleção (referência) | Lacuna real | Sem acesso ao projeto, a base passaria a ser uma execução que não é ciclo; nenhum teste tinha execução posterior de outro comando | Killed por `test_referencia_execucao_base_ignora_execucao_posterior_que_nao_e_ciclo` |
| 3 | `indicadores/__init__.py:74` `or -> and` | Seleção (referência) | Lacuna real | Mesmo efeito: a base vira a última execução de qualquer comando | Killed pelo mesmo teste |
| 4 | `indicadores/documento.py:36` `12 -> 13` | Evidências | Limitação do operador | O literal é o tamanho do id `ev-<hash>`; a spec exige id único e determinístico, não um tamanho. Com 13 ou 11 caracteres o documento continua válido e idêntico entre execuções | Survived (não se escreveu teste para fixar um valor que a spec não fixa) |
| 5 | `indicadores/documento.py:36` `12 -> 11` | Evidências | Limitação do operador | Idem | Survived |
| 6 | `indicadores/integridade.py:16` `frozen=True -> False` | Integridade | Possível equivalente | `Violation` só é criada e lida (`line()`); nunca é alterada nem usada como chave (`grep Violation src/`) | Survived |
| 7 | `indicadores/leitura.py:48` `(0,1,2) -> (1,1,2)` | Formato (CA-052) | Lacuna real | Os testes só cobriam versões abaixo do limite; um `coverage.json` 0.1.2 sem `measured` passava | Killed por `test_coverage_da_0_1_2_sem_measured_e_invalido` |
| 8 | `indicadores/leitura.py:48` `(0,1,2) -> (0,2,2)` | Formato | Lacuna real | Idem | Killed pelo mesmo teste |
| 9 | `indicadores/leitura.py:48` `(0,1,2) -> (0,1,3)` | Formato | Lacuna real | Idem (o limite exato) | Killed pelo mesmo teste |
| 10 | `indicadores/selecao.py:75` `or -> and` | Seleção | Possível equivalente | A etapa `analysis` só existe em `run_cycle` (`pipeline.py`, `ctx.step("analysis", ...)`), usado por `ciclo` e `analisar`, e `ctx.step` sempre grava o nome da etapa. Em manifests do SDQE os dois lados valem o mesmo; só diferem num manifest escrito à mão | Survived |
| 11 | `indicadores/selecao.py:77` `and -> or` | Seleção | Lacuna real | Uma execução de `mutar` passaria a produzir cobertura e o ciclo com etapa `pulado` também | Killed por `test_ca_026_sem_resultados[pulado]` (código do motivo) e coberto por `test_mutar_nao_e_tentativa_de_cobertura` |
| 12 | `indicadores/calculos.py:68` `inferred=False -> True` | Fórmulas | Lacuna real | Toda métrica sairia inferida | Killed por `test_metricas_nao_sao_inferidas_sem_motivo` |
| 13 | `indicadores/calculos.py:71` `and -> or` | Fórmulas | Possível equivalente | Todas as chamadas de `metric()` passam numerador e denominador juntos: os dois `None` (`empty_metric`) ou os dois inteiros. Com `or` o resultado é o mesmo | Survived |
| 14 | `indicadores/documento.py:60` `ensure_ascii False -> True` | Determinismo | Possível equivalente | O JSON lido é o mesmo (só muda o escape de acentos) e continua idêntico entre execuções (CA-049) | Survived |
| 15 | `contracts/indicators.py:257` `cl == "adequado" -> !=` | Regras do contrato | Lacuna real | Nenhum teste tinha `incompleto` com classificação diferente de `adequado` | Killed por `test_regra_incompleto_so_rejeita_adequado` |
| 16 | `indicadores/documento.py:60` `indent 2 -> 3` | Determinismo | Limitação do operador | Indentação do JSON canônico; a spec exige bytes idênticos entre execuções, não um recuo | Survived |
| 17 | `indicadores/integridade.py:40` `and -> or` | Integridade | Lacuna real | Ponteiro com segmento não numérico numa lista, ou chave numérica ausente num objeto, levantava exceção em vez de `ponteiro_invalido` | Killed por `test_ponteiro_que_nao_resolve` |

Resumo: 10 lacunas reais (todas cobertas por testes novos ou por asserções que a spec passou a
exigir), 4 possíveis equivalentes, 3 limitações do operador, nenhuma pendente de investigação.
Nenhum teste foi escrito só para matar um mutante que a spec não observa.

Specification Mutation da camada: não executada. Fica como validação pendente do M6.

## Mutação repetida com o próprio SDQE

Mesma configuração da validação anterior (`source_paths` da camada, 40 mutantes, timeout
120 s), código do commit 7a93227, com os testes novos. Execução `20261204T204211Z-56138c`:

| | Antes | Depois |
|---|---|---|
| Killed | 18 | 31 |
| Survived | 17 | 7 |
| Invalid | 5 | 2 |
| Mutation Score | 51,4% | 81,6% |

Os 7 sobreviventes são exatamente os classificados acima como possível equivalente ou
limitação do operador (#4, #5, #6, #10, #13, #14 e #16). Não há Mutation Score mínimo; o
número subiu porque as lacunas reais ganharam testes, não para atingir um valor.

## Validação

| Verificação | Resultado |
|---|---|
| `scripts/verificar.sh` | ruff e mypy limpos; 925 passaram, 1 pulado; cobertura 93,53% |
| CI do PR 4 | `verificar` passou |
| Demo Python (ciclo, mutar, qualificar, indicadores) | Mutation Score 75,0%; complemento de qualificar usado com `file_sha256` conferido; `--verificar` sem violações |
| Demo TS (idem) | Mutation Score 77,8%; complemento conferido; `--verificar` sem violações |
| Golden sem IA | 10 de 10 aprovados passaram; GD-018 e GD-019 precisam de IA |
| Camada validada pelo SDQE | 109 critérios, 678/678 testes, 109 de 109 cobertos; qualificar 640 qualificados e 38 que só passaram; Quality Gate aprovado; `--verificar` sem violações |

## Revisão da spec com o SDQE

`sdqe analisar` estrutural: 0 alertas nas três rodadas. Com IA:

| Rodada | Resultado | Custo estimado |
|---|---|---|
| 16 | 0 Critical, 9 Warning, 3 Info (3 nos critérios novos, corrigidos) | US$ 0,59 |
| 17 | 3 Critical, 9 Warning, 1 Info, todos em critérios anteriores ao hardening (corrigidos) | US$ 0,63 |
| 18 | 0 Critical, 5 Warning, 3 Info; nenhum Warning nos critérios novos (CA-099 a CA-109) | US$ 0,58 |
| Total | | US$ 1,81 (preço de tabela) |

Os 5 Warnings da rodada 18 (CA-002, CA-087, CA-037, CA-042, CA-090) pedem detalhes de
critérios do M1 que as rodadas anteriores não apontaram; ficam registrados como pendência de
redação da spec, sem efeito no código.
