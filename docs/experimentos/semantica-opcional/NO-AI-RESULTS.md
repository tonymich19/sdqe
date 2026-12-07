# Resultados do cenário C (sem IA)

Rodado em 07/12/2026, entre 11:01 e 11:06 UTC, no container, com o SDQE no commit `896799de9feb`. Foram 3 repetições por projeto, sem nenhuma chamada de IA. Os dados estão em `benchmark/semantica_opcional/resultados/2026-12-07-cenario-C/` (`resultados.json`, `resultados.csv` e `agregado.json`). A folha de adjudicação por teste ficou fora do repositório, porque traz nomes de testes do Invoice.

Comando de cada execução: `sdqe ciclo --sem-ia --mutacao`, depois `qualificar --repeticoes 3`, `mutar-spec --sem-ia` e `indicadores`.

## Números (média de 3 repetições; as 3 foram idênticas)

| Projeto | Critérios | Testes executados / aprovados | Critérios com teste | Mutation Score (código) | Mutação de spec | Gate | Tempo total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Demo Python (suíte de referência, D-01) | 6 | 5 / 5 | 5 (83,3%) | 75,0% (6 mortos, 2 sobreviventes) | N/A (9 mutantes sem implementação) | reprovado | 5,3 s |
| Demo TypeScript (idem) | 6 | 5 / 5 | 5 (83,3%) | 77,8% (7 mortos, 2 sobreviventes) | N/A (9 sem implementação) | reprovado | 4,8 s |
| Invoice (suíte do projeto) | 18 | 10 / 10 | 0 (0%) | 22,2% (4 mortos, 14 sobreviventes, 2 inválidos) | N/A | reprovado | 39,0 s |
| SpecDD (suíte do projeto) | 39 | 44 / 44 | 0 (0%) | 85,7% (6 mortos, 1 sobrevivente) | N/A | reprovado | 22,1 s |

Custo: US$ 0. Chamadas de IA: 0. Tokens: 0.

Motivos do gate: `criterio_sem_teste` nos quatro projetos e `classificacao_pendente` nos três que têm bloco de aprovação. Nenhum motivo `dimensao_nao_avaliada`, porque o `--sem-ia` não foi alterado (ver "lacuna" abaixo).

## Estabilidade

Totalmente estável: Jaccard 1,0 entre as repetições nos critérios com teste aprovado e nos bloqueados, mesmo gate nas três e desvio padrão zero em todas as métricas, menos o tempo (até ±2 s no Invoice).

## O que o C mostra

1. **Sem IA, o SDQE não produz testes.** Nas demos, a cobertura de 83% vem da suíte gerada antes pelo SDQE (desvio D-01). Sem ela, a cobertura seria 0.
2. **Testes existentes sem o ID do critério no nome não são rastreados.** No Invoice (10 testes) e no SpecDD (44 testes), todos passam, mas a cobertura dos critérios é 0 e os testes aparecem como "sem critério". O SDQE mede a suíte, mas não a liga à spec.
3. **Mutation Score funciona sem IA** e diz algo real: a suíte própria do Invoice mata só 22% dos mutantes da amostra, e a do SpecDD mata 86%.
4. **A mutação de spec não funciona sem IA.** Os mutantes determinísticos ficam "sem implementação" (é a IA que escreve o teste do mutante), e o score fica N/A.
5. **A validação estrutural roda**, mas não acha nada nestes projetos: 0 Critical, 0 Warning. Os achados que a avaliação anterior registrou no Invoice (fórmula de arredondamento no CA-007, campos não listados no CA-010, CA-012 e CA-018) são todos semânticos.
6. **O fluxo do PRD roda** no Invoice com as perguntas e decisões já gravadas (17 regras liberadas, 3 perguntas Warning abertas), sem chamada nova.

## Lacuna encontrada

O `ciclo --sem-ia` também deixa a dimensão semântica sem avaliação, mas o gate não diz isso. Só o indicador Specification Quality marca `somente_estrutural`. Por isso o C pode dar a impressão de um gate "completo". A correção é emitir `dimensoes.json` e o motivo `dimensao_nao_avaliada` também no `--sem-ia`. Isso não foi feito agora, para não mudar o comportamento de um modo existente sem decisão do Tony (está no GO-NO-GO como recomendação).
