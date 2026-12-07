# BASELINE-RESULTS — Fase 2: baseline do SDQE atual

Datas: parte determinística 07/12/2026 05:26 UTC (container de nuvem, sem IA); parte com IA
07/12/2026 ~05:50–06:20 UTC (Windows do Tony, Remote Control, autorização na seção 12 do
protocolo).
Estado: **executada** (33 casos de desenvolvimento × 3 execuções com IA). Pontuação com a
normalização v1.1 (desvio D-02); os números da v1.0 ficam guardados ao lado.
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

## 4. Baseline com IA (semântica)

Execução: `python -m benchmark.comparativo.rodar_llm --participantes sdqe --execucoes 3
--executar --teto-usd 15` no Windows do Tony (`C:\repository\sdqe-validacao-020`, pasta nova,
`claude.exe` do prefixo `cli336`, CLI 2.1.336), perfil de isolamento do SDQE (sem ferramentas,
sem MCP, sem memória de projeto: `~/.claude/projects` tinha 39 entradas antes e depois).
Todas as 148 chamadas foram `claude-opus-5-5`. Arquivos em
`benchmark/comparativo/resultados/2026-12-07-ia-baseline-sdqe/` (`bruto/` com o relatório
completo de cada execução, `chamadas.jsonl`, `log-baseline.txt`, `pontuacao/` = v1.0,
`pontuacao-v1.1/` = v1.1 + `golden-v2.json`).

Reprodução da pontuação, sem IA:

```
python -m benchmark.comparativo.pontuar_llm --renormalizar \
  --entrada benchmark/comparativo/resultados/2026-12-07-ia-baseline-sdqe \
  --saida <pasta>
python -m benchmark.comparativo.golden_baseline --saida <arquivo.json>
```

> **Viés a favor do SDQE (desvio D-04).** Os 33 casos de desenvolvimento do Golden v2 foram
> usados para ajustar o prompt e as regras do SDQE nas rodadas 1–4 de 05/12 (HUM-016). Os
> números abaixo são, portanto, **dentro da amostra** e otimistas. Só a divisão reservada e
> casos novos escritos sem ajuste do SDQE servem para comparação justa.

### 4.1 Golden v2 (critério do próprio SDQE, todos os campos obrigatórios)

| Execução | 33 dev: passou / falhou | Placar oficial (13 aprovados por pessoa) |
| --- | --- | --- |
| 1 | 22 / 11 | 6 / 13 |
| 2 | 23 / 10 | 7 / 13 |
| 3 | 26 / 7 | 8 / 13 |

Por caso aprovado (P = passou, F = falhou, nas execuções 1–2–3): G2-007 FFF, G2-008 FFP,
G2-009 PPP, G2-014 FPF, G2-017 PPP, G2-019 FFF, G2-020 PPP, G2-040 PFP, G2-042 FPF,
G2-043 FFP, G2-044 PPP, G2-045 PPP, G2-046 FFF. Só 6 dos 13 deram o mesmo resultado nas 3.

Campos que mais divergem (soma das 3 execuções): `decision` 24, `testability` 17,
`coverage.extent` 17, obrigações esperadas não encontradas ou com outro recorte (cerca de 45,
espalhadas por 22 obrigações), `critical_inesperado` 3, `obrigacao_inventada` 2. Ou seja: o
SDQE **acha** os problemas, mas a **decisão e a classificação** que tira deles variam entre
execuções. Essa é a fraqueza principal medida aqui.

### 4.2 Achados no contrato neutro

| Conjunto (nível grupo; estrito deu igual) | Recall | Recall de críticos | Precision automática* |
| --- | --- | --- | --- |
| 13 adjudicados × 3 | 27/27 = 1,00 | 18/18 | 27/130 = 0,21 (v1.0: 27/207) |
| 33 dev × 3 (indicativo) | 48/48 = 1,00 | 36/36 | 48/301 = 0,16 (v1.0: 48/462) |

\* **Precision automática não é interpretável (desvio D-01).** Os achados esperados do Golden
listam só os defeitos que mudam a decisão; achados verdadeiros e úteis de menor peso (detalhe em
aberto, caso não coberto) contam como FP. Por categoria (adjudicados + não adjudicados, 3
execuções), os "FP" são 91 de cobertura (`caso_nao_coberto`), 106 de incompleto (quase todos
`detalhe_em_aberto`), 23 de fronteira, 21 de ambiguidade, 9 de conversão suspeita e 3 de
contradição. Para virar precision de verdade, cada achado não casado precisa de adjudicação
humana (planilha prevista no protocolo, seção 7).

Medida que dá para ler sem adjudicação: nas 5 specs válidas adjudicadas (G2-014, G2-042,
G2-043, G2-044, G2-045), as 15 execuções produziram 80 achados, **nenhum** com severidade alta
ou crítica (todos Warning ou Info).

### 4.3 Decomposição, marcadores lógicos e obrigações sem resultado

| Medida | Valor (33 dev × 3) |
| --- | --- |
| Obrigações esperadas encontradas (contenção de texto) | 136 / 141 (157 propostas) |
| `marcador_logico_perdido` (diagnóstico do motor) | 6 |
| `obrigacao_sem_resultado` | 3 |
| `parte_material_sem_obrigacao` | 6 |
| `classificacao_incoerente` | 19 |
| `divergencia_revisor` | 14 |
| `trecho_nao_conferido` | 1 |

Os diagnósticos acima são do próprio motor (a decomposição proposta pela IA não pôde ser usada
como veio). Na v1.0 eles entravam como achados da spec; na v1.1 ficam à parte (D-02). O Golden
v2 ainda não tem casos de conjunção/disjunção (DATASET.md), então "marcador lógico perdido" aqui
não mede a capacidade de preservar E/OU, só quantas vezes o motor recusou uma decomposição.

### 4.4 Estabilidade, tempo, tokens e custo

| Medida | Valor |
| --- | --- |
| Consistência (Jaccard médio de requisito+categoria entre as 3 execuções) | 0,854 (v1.0: 0,790) |
| Evidência literal (achados com trecho conferido no documento) | 80 / 108 |
| Chamadas | 148 (1 análise + revisor quando aplicável) |
| Tempo médio por caso | 17,3 s |
| Tokens médios por caso | entrada 9, saída 1.758, cache lido 15.421, cache criado 5.157 |
| Custo total (preço de API informado pelo CLI) | US$ 7,87 → US$ 0,080 por caso |

O custo é o equivalente em preço de API que o CLI informa; na assinatura Max do Tony não houve
cobrança à parte.

### 4.5 Medidas pedidas × situação

| Medida pedida | Situação |
| --- | --- |
| Casos aprovados/reprovados | 4.1 |
| Precision, Recall, F1 | recall e recall de críticos em 4.2; precision e F1 dependem da adjudicação (D-01) |
| FP e FN | FN = 0 nos 3 conjuntos; FP só após adjudicação |
| Problemas de decomposição | 4.3 |
| Perda de marcadores lógicos | 4.3 (sem casos de E/OU no dataset) |
| Obrigações sem resultado esperado | 4.3 |
| Tempo, tokens e custo | 4.4 |

## 5. Contexto histórico (não é baseline)

Rodada 4 de 05/12 em `ec41aac` (outro commit): 23/10/0 nos 33 dev, placar oficial 6/13,
49 chamadas, US$ 2,50, Opus 5.5. A baseline atual (22–26 passaram, oficial 6–8/13) está na
mesma faixa.

## 6. Regressão do commit medido

`scripts/verificar.sh` nesta branch (b1ac749 + benchmark, que fica fora do pacote e dos
`testpaths`): ruff e mypy strict limpos, rastreabilidade 0 problemas, pytest **1.508 passaram,
2 pulados, 1 xfail, 0 falhas**, cobertura **94,05%**, 2 min 17 s. Os testes do benchmark rodam à
parte: `pytest benchmark/comparativo/tests` → 60 passaram (26 da v1.0 + 34 da normalização v1.1).
