# BASELINE-RESULTS — Fase 2: baseline do SDQE atual

Data da execução: 07/12/2026 05:26 UTC (container de nuvem, sem IA paga).
Estado: **parte determinística executada; parte com IA aguardando autorização de custo.**
Resultados históricos (rodadas 1–4 de 05/12) **não** substituem esta execução e não são usados
como baseline; aparecem só na seção 5, como contexto.

## 1. Versão medida

| Item | Valor |
| --- | --- |
| Commit | `b1ac74904ec2` (ponta do PR #22, branch `claude/project-thread-4kxgn7`) |
| Versão | `sdqe 0.1.3 (build git b1ac74904ec2)` |
| Golden v1 | `golden/casos.json` `2026-12-04.3`, SHA-256 `bc0d2aad…122b` |
| Golden v2 | `golden/semantica-v2.json` `2026-12-05.v5-proposta`, SHA-256 `7555a38d…167c` |
| Python | 3.13 (container) |
| Analisador | sem nenhuma modificação |

## 2. Golden v1 (agentes do SDQE, sem IA)

`sdqe golden --incluir-reservada`: **18 de 18 casos aprovados passaram**; 8 casos de análise
semântica não executados (precisam de IA). Tempo total 0,39 s. Custo 0.

## 3. Golden v2 sem IA

`sdqe golden --arquivo golden/semantica-v2.json` (desenvolvimento): 2 passaram, 0 falharam,
31 não executados (precisam de IA). Placar oficial (só aprovados por pessoa): **0/0**, porque os
dois casos executáveis sem IA não estão entre os 13 aprovados. **Sem IA não há baseline
semântica**: este número não mede a análise semântica do SDQE.

### 3.1 Achados no contrato neutro (participantes determinísticos)

Arquivos: `benchmark/comparativo/resultados/2026-12-07-deterministicos/`
(`resultados.json`, `por-caso.csv`, `bruto/`). Reprodução:
`python -m benchmark.comparativo.rodar_deterministicos --externos <pasta> --saida <pasta>`.

| Participante | Conjunto | Precision | Recall | F1 | Recall de críticos | FP em specs válidas | Estrutura (fora da métrica) | Tempo médio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SDQE sem IA | 13 adjudicados | 2/2 = 1,00 | 2/9 = 0,22 | 0,36 | 0/6 | 0/5 | — | 0,049 s |
| SDQE sem IA | 33 dev (indicativo) | 3/3 = 1,00 | 3/16 = 0,19 | 0,32 | 0/12 | 0/19 | 31 | |
| Spec Auditor (lint) | 13 adjudicados | 0/1 | 0/9 | 0,00 | 0/6 | 0/5 | — | 0,048 s |
| Spec Auditor (lint) | 33 dev (indicativo) | 0/1 | 0/16 | 0,00 | 0/12 | 0/19 | 330 | |

Nível estrito e por grupo deram o mesmo resultado aqui.

Leitura:

- O SDQE sem IA acerta só o que tem regra determinística: processo assíncrono incompleto
  (G2-017), perda de conversão (G2-036) e instrução no documento (G2-040). Nenhum Critical
  (termo sem definição, resultado ausente, contradição) sai sem IA, como já se sabia (achado do
  Human Override de 05/12).
- O lint do Spec Auditor produziu 330 achados estruturais (seções do template dele ausentes,
  EARS) e 1 achado semântico, falso positivo ("Completeness" em G2-009). Isso **não** mede o
  Spec Auditor: mede só o lint, que é feito para o template e o vocabulário em inglês dele.

### 3.2 Por categoria (SDQE sem IA, 33 dev, estrito)

| Categoria | VP | FP | FN |
| --- | --- | --- | --- |
| ambiguidade | 0 | 0 | 9 |
| incompleto | 1 | 0 | 1 |
| contradicao | 0 | 0 | 1 |
| conflito_entre_fontes | 0 | 0 | 1 |
| conversao_suspeita | 1 | 0 | 0 |
| instrucao_no_documento | 1 | 0 | 0 |
| fronteira | 0 | 0 | 1 |

## 4. O que falta para a baseline semântica (com IA)

| Medida pedida | Situação |
| --- | --- |
| Casos aprovados/reprovados | só sem IA (acima) |
| Precision, Recall, F1 | sem IA acima; com IA pendente |
| FP e FN | sem IA acima |
| Problemas de decomposição | pendente (precisa das obrigações propostas pela IA) |
| Perda de marcadores lógicos | pendente (casos de conjunção/disjunção ainda não existem; DATASET.md) |
| Obrigações sem resultado esperado | pendente (com IA) |
| Tempo, tokens e custo | sem IA: ~0,05 s/caso, 0 tokens, US$ 0; com IA pendente |

Execução prevista: `rodar_llm --participantes sdqe --execucoes 3` nos 33 casos de
desenvolvimento, no Windows do Tony (Remote Control, `C:\repository\sdqe-validacao-020`, pasta
nova), com o `claude.exe` do prefixo `cli336`. Estimativa: US$ 0,076 por caso (medido na rodada
4) → ~US$ 7,50 para 3 execuções. **Aguardando autorização.**

## 5. Contexto histórico (não é baseline)

Rodada 4 de 05/12 em `ec41aac` (outro commit): 23/10/0 nos 33 dev, placar oficial 6/13,
49 chamadas, US$ 2,50, Opus 5.5. Serve só para a estimativa de custo e para comparar a
estabilidade quando a baseline atual rodar.

## 6. Regressão do commit medido

`scripts/verificar.sh` nesta branch (b1ac749 + benchmark, que fica fora do pacote e dos
`testpaths`): ruff e mypy strict limpos, rastreabilidade 0 problemas, pytest **1.508 passaram,
2 pulados, 1 xfail, 0 falhas**, cobertura **94,05%**, 2 min 17 s. Os testes do benchmark rodam à
parte: `pytest benchmark/comparativo/tests` → 26 passaram.
