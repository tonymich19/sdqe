# CAUSAS-RAIZ — divergências da baseline do SDQE com IA

Data: 07/12/2026. Fonte: os 99 relatórios brutos da baseline (`benchmark/comparativo/resultados/
2026-12-07-ia-baseline-sdqe/bruto/sdqe/`, SDQE `b1ac749`, Opus 5.5, 33 casos dev × 3). Nenhuma
chamada nova de IA. Reprodução:

```
python -m benchmark.comparativo.golden_baseline      # campos divergentes por execução
python -m benchmark.comparativo.causas_raiz          # famílias de causa por execução
```

Saída: `pontuacao-v1.1/causas-raiz.json` (mesma pasta da baseline).

## 1. Escala do problema

- 28 das 99 execuções reprovaram no Golden v2 (18 delas em casos aprovados por pessoa).
- 101 campos obrigatórios divergiram: obrigações 38, decisão 24, testabilidade 17, extensão da
  cobertura 17, Critical inesperado 3, obrigação inventada 2.
- **Decisão, testabilidade e cobertura quase nunca divergem sozinhas.** Elas são calculadas
  pelo motor determinístico a partir das obrigações. Em todas as 28 execuções, a divergência
  de decisão vem de uma das famílias abaixo, e não de um erro isolado de decisão.

## 2. Famílias de causa

Cada execução pode ter mais de uma família. Contagens sobre as 28 execuções reprovadas
(entre parênteses, só as 18 de casos aprovados).

| Família | Execuções | Origem principal | Origem secundária |
| --- | --- | --- | --- |
| F1 "Falta de informação" rebaixa testabilidade total para parcial | 15 (9) | **Contrato** e **regra determinística** | Prompt |
| F2a Revisor diverge porque o recorte das obrigações mudou | 9 (6) | **Mecanismo de revisão** | Interpretação da IA (recorte instável) |
| F2b Revisor diverge na decisão ou testabilidade | 12 (9) | Propagação de F1 (8 de 12) | Decomposição instável e agregação com parte impossível (4) |
| F3 Marcador lógico detectado dentro de texto entre aspas | 3 (3) | **Regra determinística** (bug) | — |
| F4 Parte do critério sem obrigação (cláusula-resumo não coberta) | 6 (3) | **Decomposição semântica** | Regra determinística (cobertura estrita) |
| F5 Fronteira aberta não reduz a testabilidade de obrigação explícita | 2 (2) | **Regra determinística** | — |
| F6 Critical inesperado (termo vira "sem definição") | 3 (2) | **Interpretação da IA** (1 de 3 execuções) | Prompt |

Não houve execução reprovada sem sinal objetivo (família F0 = 0).

### F1 — informação ausente rebaixa "total" para "parcial"

Mecanismo: `semantica/motor.py`, fim de `_apply_proposal`. Se a IA declara a obrigação como
testabilidade `total` **e** lista qualquer item em `missing_info`, o motor rebaixa para
`parcial`, grava `classificacao_incoerente` e o critério vira `liberado_parcialmente` (ou
`pendente_revisao`, se o revisor discordar). Só escapam itens que a regex
`_IMPLEMENTATION_DETAIL` reconhece como detalhe de implementação (seletor, rota, tabela, texto
de erro).

O que a IA listou nos casos que o Golden considera totalmente testáveis:

| Caso | `missing_info` declarado |
| --- | --- |
| G2-014 (senha 8–64) | "em qual operação a senha é informada (cadastro, troca…)" |
| G2-042 (carrinho 1–10) | "se itens são unidades ou produtos distintos"; "se aceitar é adicionar ou concluir a compra" |
| G2-043 (temperatura 0–100) | "unidade da temperatura"; "se aceita decimais" |
| G2-011 (cancelamento) | "status da reserva após o cancelamento" |
| G2-016 (link 30 min) | "comportamento exatamente no instante dos 30 minutos" |
| G2-007, G2-019 | "quais campos compõem o registro"; "qual nome do usuário é mostrado" |

São dúvidas reais, mas **imateriais** para o teste do critério: o teste do limite 8–64 não
muda de resultado esperado se a operação for cadastro ou troca. O contrato
(`ObligationProposal.missing_info: list[str]`) não tem como a IA dizer "isto não muda o
resultado esperado". A IA tem o canal certo (achado `detalhe_em_aberto` da parte 2), mas usa
os dois. A regra determinística trata qualquer item como material.

Origem: **contrato** (sem materialidade) + **regra** (qualquer item rebaixa) + **prompt**
(não separa falta que muda o resultado de dúvida de detalhe). Não é "erro da IA": a mesma
dúvida, registrada como `detalhe_em_aberto`, não reprova nada.

Por que varia entre execuções: a IA às vezes põe a dúvida em `missing_info`, às vezes só em
`detalhe_em_aberto` (G2-014: execução 2 passou, 1 e 3 falharam com a mesma dúvida).

### F2 — divergência do revisor

Mecanismo: `agents/revisor.py`, `_compare`. Os critérios sensíveis são reavaliados por uma
segunda chamada; se a decisão do critério, o **conjunto de IDs** das obrigações ou a
decisão/testabilidade de alguma obrigação diferir, as obrigações em desacordo viram
`pendente_revisao`.

- **F2a (9 execuções)**: o ID da obrigação é derivado do trecho literal (`OB-CA-001-<hash>`).
  Se o revisor corta o mesmo comportamento em trechos um pouco diferentes ("deve expirar 30
  minutos após o envio" × "O link de redefinição de senha deve expirar 30 minutos após o
  envio"), os IDs não batem e conta como divergência, **mesmo quando o significado é o mesmo**.
  Origem: **mecanismo de revisão** (igualdade textual, sem equivalência semântica).
- **F2b (12 execuções)**: divergência real de decisão ou testabilidade. Em 8 delas, a
  diferença é exatamente a de F1 (uma avaliação pôs a dúvida em `missing_info`, a outra não).
  As outras 4: G2-008 r1/r2 ("O relatório deve ser gerado em tempo hábil": uma avaliação faz
  uma obrigação só, `indeterminada`; a outra separa "deve ser gerado" de "em tempo hábil" e
  chega a `parcial`) e G2-019 r1/r3 (uma parte `impossivel` no critério: uma avaliação conclui
  `bloqueado`, a outra `liberado_parcialmente`). Nesses 4, a origem é **decomposição** (grão
  instável) e a **regra de agregação** do critério com parte impossível. O revisor está
  fazendo o papel dele (expor instabilidade); a causa está a montante.

Leitura: o revisor transforma instabilidade em `pendente_revisao`, o que é conservador e
correto pelo desenho. Mas, com F1 e F2a, ele multiplica divergências que não mudariam o teste.

### F3 — marcador lógico dentro de aspas (bug determinístico)

G2-007 ("deve gravar o registro e exibir rapidamente a mensagem \"Salvo\""), 3 de 3
execuções: `texto._LOGICAL` reconhece **"Salvo"** (a mensagem) como o conectivo "salvo"
(= exceto). O motor exige que todo marcador lógico fique dentro de alguma obrigação, grava
`marcador_logico_perdido` e o critério não sai como o Golden espera. É falso positivo da
regra: o texto entre aspas é um literal, não lógica do critério. Origem: **regra
determinística**. Corrigível sem IA (ignorar marcadores dentro de literais entre aspas), com
teste.

### F4 — cláusula do critério sem obrigação

G2-012 ("O sistema não deve permitir duas reservas da mesma sala no mesmo horário; a segunda
deve ser recusada e não gravada"), 3 de 3: a IA propõe só as consequências ("a segunda deve
ser recusada", "não gravada") e trata a primeira oração como resumo. O motor exige que cada
âncora material (verbo de obrigação) tenha dona e grava `parte_material_sem_obrigacao` +
`marcador_logico_perdido` ("não"). Também em G2-007 ("exibir rapidamente a mensagem" sem
resultado próprio). Origem: **decomposição semântica** (a IA resume em vez de cobrir) com a
**regra** de cobertura estrita como amplificador. Discutível: a cláusula proibitiva é o mesmo
comportamento das consequências; a regra está certa em não deixar parte sem dono, mas a
equivalência entre "não deve permitir" e "deve ser recusada" não é reconhecida.

### F5 — fronteira aberta só reduz obrigação implícita

G2-046 ("O desconto deve valer para compras entre R$ 100 e R$ 500"), execuções 1 e 3: a IA
marca a fronteira como aberta (alerta `FRONTEIRA_ABERTA` correto), mas a obrigação explícita
fica `total`. `motor.py` só rebaixa para `parcial` quando a obrigação é **implícita**
(`ob.implicit`). O Golden espera `parcial`. Origem: **regra determinística** (assimetria entre
obrigação implícita e explícita).

### F6 — Critical inesperado

G2-029 r2 ("Then a reserva deve ser \<resultado\>" com tabela Examples), G2-046 r2 ("O
desconto" virou termo sem definição), G2-040 r2 (resultado ausente em critério com
instrução no documento). Sempre 1 de 3 execuções. Origem: **interpretação da IA**
(variância); o prompt não fixa quando um termo de domínio comum ("o desconto") precisa de
definição.

## 3. Por campo pedido

| Divergência pedida | Famílias | Origem dominante |
| --- | --- | --- |
| Decisão | F1, F2a, F2b, F3, F4, F6 | contrato + regra + revisão (não a IA isolada) |
| Testabilidade | F1, F5, F6 | contrato + regra |
| Extensão da cobertura | F1, F5, F6 (derivada da testabilidade) | idem |
| Classificação incoerente | F1 (19 ocorrências) | contrato + regra |
| Obrigações ausentes | F4, F3 | decomposição + regra |
| Obrigações inventadas (G2-016) | F2a: recorte diferente do esperado pelo Golden | normalização (comparação textual de obrigações no próprio Golden) |
| Marcadores lógicos perdidos | F3 (3, falso positivo), F4 (3) | regra + decomposição |
| Divergências do revisor | F2a, F2b | revisão + propagação |

## 4. Consequências para as variantes

1. **Metade das reprovações não é corrigível por nenhuma técnica externa de prompt**, porque
   nasce no contrato, nas regras ou no revisor (F1, F2a, F3, F5). Se essas causas ficarem,
   todas as variantes V01–V09 herdam as mesmas reprovações e a comparação fica achatada.
2. A técnica externa com relação direta a F1 é a **priorização por impacto × incerteza** do
   `clarify` do Spec Kit e a regra "só sinalize o que é esperado nessa profundidade" do
   Analyze Spec: ambas tratam materialidade. É hipótese a testar, não conclusão.
3. F2a e a métrica de decomposição do benchmark (D-03) têm a mesma raiz: **comparação de
   obrigações por texto, sem equivalência semântica**.
4. Para separar efeito de técnica de efeito de regra, toda variante deve rodar com o mesmo
   motor, e as correções determinísticas (F3, F5 e, se aprovada, a materialidade de F1) devem
   ser avaliadas como **ablação própria**, reaproveitando as respostas da IA já gravadas
   (ARQUITETURA-VARIANTES.md, seção 3).

## 5. Limites desta análise

- Os 33 casos dev foram usados no ajuste do SDQE (D-04): as famílias acima são as que
  sobraram depois desse ajuste, não uma amostra independente.
- O relatório bruto não guarda a resposta original da IA (`SemanticReview`), só o resultado
  depois do motor. A atribuição "IA × regra" foi feita pelos motivos (`reasons`) e problemas
  gravados pelo motor. Na próxima rodada, a resposta da IA será gravada (gravador de chamadas)
  para que ablações de regra rodem sem IA.
