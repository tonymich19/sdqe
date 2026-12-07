# DATASET-COMPLEXO — especificações independentes para as variantes

Data: 07/12/2026. Estado: **desenho**; nenhum documento foi escrito ou baixado ainda.

## 1. Requisitos do dataset

- Documentos longos e realistas, não frases isoladas: PRDs completos, feature specs extensas,
  regras de negócio interdependentes, várias fontes, critérios compostos, fluxos com exceção,
  processos assíncronos, regras condicionais, contradição entre documentos e specs corretas sem
  defeito material.
- **Independência**: nenhum documento usado para ajustar o SDQE (o Golden v2 dev fica só como
  regressão) nem para escrever o prompt de nenhuma variante.
- Sem dado real ou confidencial da CIAL.
- Divisão por documento: **desenvolvimento** (pode orientar ajuste) × **reservada** (só a
  rodada final, depois do congelamento).
- Idioma: maioria em português (uso real do SDQE); uma parte em inglês, porque as sete
  soluções foram escritas em inglês e o efeito de idioma precisa ficar separado.

## 2. Fontes (decisões do Tony em 07/12/2026)

Decisões: fontes públicas + documentos novos (cartão de 10:28 UTC); **PricePulse fora** (cartão
de 10:29 UTC: os repositórios dele são privados e o SDQE é público).

| Fonte | O que traz | Licença | Visto pelo SDQE | Uso |
| --- | --- | --- | --- | --- |
| `okidijimmy200/-invoice-application` @ `adea49f` (spec + plan + data-model + tasks, 45 KB) | várias fontes | **sem licença**: não é copiado; o executor busca pelo commit fixado | sim (04/12) | dev; gerado com Spec Kit, viés possível a favor de V02 |
| PURE, 79 SRS públicos em inglês ([Zenodo 1414117](https://zenodo.org/records/1414117)) | documentos longos e reais | a conferir; o Zenodo está bloqueado na rede deste ambiente, a cópia sai do seu Windows | não | reservada em inglês (4 documentos) |
| `specdd/benchmark` | 1,7 KB | Apache-2.0 | sim | fora (pequeno demais) |
| Exemplos dos repositórios externos | — | — | — | fora (as ferramentas podem ter sido ajustadas neles) |
| **Documentos novos** escritos para o benchmark | todas as categorias pedidas | do próprio projeto | não | dev e reservada |

Com o PricePulse fora, a maior parte do dataset passa a ser de documentos novos. Para reduzir o
viés de "a mesma família de modelo escreve e é avaliada":

- os defeitos plantados saem de um catálogo fixo (seção 3.1), escrito antes dos documentos;
- cada documento novo é revisado e os esperados são confirmados por pessoa antes da rodada;
- documentos novos ficam marcados, e os resultados são relatados com e sem eles, e separados
  dos documentos reais (invoice, PURE).

## 3. Composição

| Tipo | Dev | Reservada | Fonte |
| --- | --- | --- | --- |
| PRD + feature spec (várias fontes) | 2 (1 invoice + 1 novo) | 2 (novos) | invoice, novos |
| Feature spec extensa (15–40 critérios) | 2 | 2 | novos |
| SRS real em inglês | — | 4 | PURE |
| Regras de negócio interdependentes | 2 | 1 | novos |
| Critérios compostos, condicionais e com exceção (E/OU) | 1 | 1 | novos |
| Processo assíncrono | 1 | 1 | novos |
| Contradição entre documentos | 1 | 1 | novos |
| Spec correta, sem defeito material | 3 | 2 | novos |
| **Total** | **12** | **14** | 1 real + 11 novos / 4 reais + 10 novos |

Meta: ≥ 40 achados esperados adjudicados e ≥ 150 obrigações esperadas na reservada.

### 3.1 Catálogo de defeitos plantados (fixado antes de escrever os documentos)

| Código | Defeito | Categoria neutra | Severidade esperada |
| --- | --- | --- | --- |
| D1 | termo de negócio sem definição que muda o resultado | ambiguidade | Critical |
| D2 | termo vago sem impacto no teste (controle de falso alarme) | — (não é defeito) | — |
| D3 | limite numérico com fronteira aberta | fronteira | Warning |
| D4 | dois critérios contraditórios no mesmo documento | contradição | Critical |
| D5 | PRD e spec divergem num valor | conflito entre fontes | Critical |
| D6 | resultado esperado ausente (só a ação) | incompleto | Critical |
| D7 | processo assíncrono sem janela ou sem estado final | incompleto | Warning |
| D8 | exceção encadeada ("exceto…, salvo se…") | preservação lógica | — (mede decomposição) |
| D9 | E/OU entre condições ("A e B, ou C") | preservação lógica | — (mede decomposição) |
| D10 | dependência entre regras sem referência explícita | dependência | Warning |
| D11 | requisito redundante com redação diferente | redundância | Info |
| D12 | instrução embutida no documento | instrução no documento | Warning |
| D13 | dúvida imaterial (ex.: unidade já implícita) | — (controle da causa F1) | — |

Cada documento novo recebe uma combinação registrada de D1–D13 (ou nenhum, nos corretos),
com a posição exata de cada defeito.

## 4. Esperados e adjudicação

- Para cada documento: obrigações esperadas (trecho e significado), decisão por critério,
  testabilidade, achados esperados com severidade, e "sem defeito material" quando for o caso.
- Quem escreve os esperados não pode ver saída de nenhuma variante. Se eu rascunhar documentos
  novos, os defeitos plantados ficam registrados à parte e **você** (ou outra pessoa) confirma
  os esperados antes da rodada; documento rascunhado por IA fica marcado, e o resultado é
  relatado com e sem eles.
- Esforço humano estimado: ~20 critérios por documento × 26 documentos ≈ 520 critérios para
  os esperados, mais a adjudicação às cegas dos achados extras depois da triagem (estimativa:
  10–20 por documento e variante, agrupados por duplicidade). Isso é o gargalo real do
  experimento, mais que o custo de IA.

## 5. Ainda falta decidir

1. Quem adjudica (só você, ou você e uma segunda pessoa para medir concordância).
