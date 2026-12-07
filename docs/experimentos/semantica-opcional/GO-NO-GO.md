# GO / NO-GO: análise semântica opcional

**Situação em 07/12/2026: parecer preliminar.** O parecer final depende do piloto pago de A e B e da adjudicação. Este texto separa o que já tem evidência do que ainda é hipótese.

## O que já está decidido pela evidência

| Pergunta | Resposta | Evidência |
| --- | --- | --- |
| 9. Dá para tornar a semântica opcional sem comprometer a arquitetura? | **Sim.** O motor já degradava para "uma obrigação por critério". A opção custou cerca de 30 linhas no núcleo e um módulo novo, sem mudar nenhum contrato existente. | DEPENDENCY-ANALYSIS.md; 1517 testes verdes, incluindo NS-01 a NS-09 |
| 7. Quais funcionalidades deixam de funcionar? | Seis da família semântica (achados semânticos, bloqueio de ambiguidade, decomposição, liberação parcial, revisor, histórico de decisões) mais a comparação semântica com o PRD. As de Quality Engineering continuam. | CAPABILITY-MATRIX.md |
| O C serve como modo de operação? | **Não, só como referência.** Sem IA o SDQE não gera testes, não rastreia suíte sem ID de critério e não mede mutação de spec. | NO-AI-RESULTS.md |

## O que ainda é hipótese (o piloto responde)

| Pergunta | Hipótese | Como o piloto decide |
| --- | --- | --- |
| 1 e 2. Custo | A semântica responde por 35% a 55% do custo de IA | custo por etapa no A; A − B |
| 3. Qualidade dos testes | Cai nos critérios ambíguos (o B testa uma interpretação que o A bloquearia) e fica igual nos claros | adjudicação dos testes desses critérios |
| 4. Mutation Score | Igual ou maior no B (mais critérios testados) | score de código |
| 5. Cobertura | Maior no B em números, porque o A bloqueia critérios | critérios com teste; integral × parcial |
| 6. Defeitos reais | O B perde os achados de spec (ex.: os quatro do Invoice), mas não os defeitos de código que os testes acham | adjudicação; achados do A sem equivalente no B |
| 8. Gate confiável no escopo | Sim, desde que o gate declare a dimensão não avaliada (já declara) | gate × adjudicação |

## Recomendação preliminar

**Opção 4: análise semântica seletiva**, com a opção 2 como passo intermediário seguro:

- manter o modo completo como padrão por enquanto (o B não deve virar padrão antes do piloto);
- oferecer `--sem-analise-semantica` como opção experimental, para CI rápido e projetos com specs já revisadas;
- depois do piloto, se as hipóteses se confirmarem, acionar a semântica só onde ela muda o resultado: critérios com sinais de risco (termo vago, número sem unidade, condição sem fronteira, PRD presente, nível de risco alto no bloco `risk` do P2).

Essa recomendação pode mudar com os dados. Se o custo da semântica for pequeno (menos de 20% do total), a opção 3 (opcional e ligada por padrão) passa a ser a mais simples.

## Ações recomendadas, independentes do resultado

1. **Gate do `--sem-ia`**: emitir `dimensoes.json` e `dimensao_nao_avaliada` também nesse modo (lacuna do NO-AI-RESULTS.md). Muda um modo existente, então precisa da decisão do Tony.
2. **D-NS-01** (status do gate quando a semântica não foi avaliada): decidir entre ajustar o texto do dashboard e criar um status próprio (DEPENDENCY-ANALYSIS.md, seção 4).
3. **Rastreabilidade de suíte existente**: o C mostrou 54 testes reais (Invoice e SpecDD) sem ligação com a spec. Um mapeamento declarado (arquivo de rastreabilidade, que a mutação de spec já lê) daria cobertura sem IA.
