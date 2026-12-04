# Benchmark de estabilidade e Golden — 0.1.1 comparada com a 0.1.0 (04/12/2026)

## Condições

- Spec: `invoice-spec-v6` (sha256 `bb80cad5…`), 18 critérios, a mesma da medição da 0.1.0.
- Referência humana: a mesma já aprovada (Tony, decisões de 04/12/2026 14:03 e 14:37 UTC),
  sem alteração. A medição original da 0.1.0 (14:26) foi feita antes da decisão de 14:37 sobre
  CA-007 e por isso usava 17 critérios; abaixo os números da 0.1.0 foram **recalculados com a
  mesma referência de 18 critérios** a partir das 30 execuções gravadas (os valores originais,
  com 17, eram 99,8%, 0,2% e 88,6%).
- 30 execuções independentes, paralelo 6, `sdqe benchmark`, cada uma sozinha na máquina (sem
  Golden em paralelo). Sem votação, sem cache.
- Claude CLI 2.1.336, Linux. Custo é a estimativa do CLI a preço de tabela (com OAuth não é
  cobrança).

## Resultados

| Métrica | 0.1.0 (C, 14:26) | 0.1.1 A: padrão da conta (Sonnet) | 0.1.1 D: `llm.model` = Opus |
| --- | --- | --- | --- |
| Execuções concluídas | 30/30 | 30/30 | 30/30 |
| Modelo efetivo | não registrado (provavelmente Opus, ver abaixo) | claude-sonnet-5-5 | claude-opus-5-5 |
| Concordância de bloqueio com a referência | 99,8% | 98,9% | 99,6% |
| Matriz TP/TN/FP/FN | 0/539/1/0 | 0/534/6/0 | 0/538/2/0 |
| Taxa de bloqueio falso positivo | 0,2% (CA-018 1×) | 1,1% (CA-018 6×) | 0,4% (CA-018 1×, CA-007 1×) |
| Concordância de severidade | 89,3% | 68,3% | 86,5% |
| Critérios que oscilam | 16 de 18 | 15 de 18 | 15 de 18 |
| JSON válido | 100% | 100% | 100% |
| Alterações não autorizadas | 0 | 0 | 0 |
| Tempo médio por execução | 57,8 s | 31,7 s | 54,8 s |
| Custo estimado total / por execução | US$ 4,65 / 0,155 | US$ 2,09 / 0,070 | US$ 5,25 / 0,175 |
| Tokens (entrada + cache lido + cache criado / saída) | não medidos | 182 + 176.068 + 127.308 / 156.677 | 180 + 153.338 + 139.812 / 205.042 |
| Isolamento verificado | não | isolada 30/30 | isolada 30/30 |

Revocação de Critical: não medida (a referência não tem Critical confirmado).

## Por que a primeira medição da 0.1.1 piorou

A 0.1.0 repassava ao `claude` todo o ambiente do processo pai (P-03). Rodando dentro de uma
sessão do Claude Code, esse ambiente fazia o CLI usar o modelo da sessão: o comando da 0.1.0,
executado de novo neste ambiente em 04/12/2026, respondeu com `claude-opus-5-5`. A 0.1.1 usa o
ambiente mínimo, e o padrão da conta passou a ser `claude-sonnet-5-5`. A 0.1.0 não registrava o
modelo (P-05), então a atribuição da medição de 14:26 ao Opus é inferência, apoiada pelo custo e
pelo tempo por execução, que batem com a medição D.

Hipóteses testadas e descartadas, com as mesmas 30 execuções e referência:

| Variante (0.1.1, Sonnet) | Severidade | Falso positivo |
| --- | --- | --- |
| B: prompt de sistema padrão do Claude Code + regras do SDQE (`--append-system-prompt`) | 65,7% | 3,5% |
| C: `MAX_THINKING_TOKENS` e `CLAUDE_EFFORT` do host repassados | 68,1% | 1,1% |

Conclusão: com o mesmo modelo, a 0.1.1 isolada fica no mesmo patamar da 0.1.0 em bloqueio
(diferença de 1 bloqueio em 540) e 2,8 pontos abaixo em severidade, dentro da oscilação já
conhecida de Warnings (P-15). O modelo pesa muito mais que o isolamento.

## Golden Dataset

`sdqe golden --com-ia --incluir-reservada`, versão 2026-12-04.3: **26 de 26 casos aprovados
passaram**, com o modelo padrão da conta (Sonnet) e a IA isolada. A 0.1.0 também passou 26/26.

## Arquivos

Relatórios JSON completos (por execução) ficam fora do repositório, na pasta da entrega
(`sdqe-v011-entrega/benchmark/`), junto com as saídas de console.
