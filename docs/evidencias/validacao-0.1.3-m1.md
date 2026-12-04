# Validação da 0.1.3 (M1 do dashboard): resultados reais

Data: 04/12/2026. Todas as execuções abaixo rodaram sem IA, exceto a revisão da spec.

## Verificações do próprio SDQE

`bash scripts/verificar.sh`: ruff e ruff format limpos, mypy sem erros em 52 arquivos,
879 testes passaram e 1 foi pulado, cobertura total 93,32% (mínimo 90%).

## Spec dos indicadores

`docs/requisitos-indicadores.md` (CA-001 a CA-098) passou por `sdqe analisar` estrutural e com
revisão semântica por IA até não restar Critical nem Warning. Custo estimado da IA nessa
revisão: US$ 4,04 a preço de lista. Nenhuma outra etapa usou IA.

## Demos e Golden (sem IA)

| Execução | Resultado |
|---|---|
| Demo Python: ciclo, mutar, qualificar, indicadores | Mutation Score 75,0% (6 Killed, 2 Survived); Quality Gate reprovado por `classificacao_pendente` e `criterio_sem_teste` (CA-005 sem teste, como esperado na demo); `--verificar` sem violações |
| Demo TS: ciclo, mutar, indicadores | Mutation Score 77,8% (7 Killed, 2 Survived); Quality Gate reprovado; `--verificar` sem violações |
| Golden sem IA | 10 de 10 casos aprovados passaram; GD-018 e GD-019 não executados (precisam de IA) |

## A camada de indicadores validada pelo próprio SDQE

Projeto montado com o código de `sdqe.indicadores` e `sdqe.contracts.indicators` como fonte,
a spec `docs/requisitos-indicadores.md` e os testes unitários e de integração.

| Comando | Resultado |
|---|---|
| `sdqe ciclo --sem-ia` | 9 requisitos, 98 critérios, 0 alertas; 632/632 testes passaram; 98 de 98 critérios cobertos por testes experimentais |
| `sdqe qualificar` (3 repetições) | 608 testes qualificados e 24 que só passaram |
| `sdqe mutar` (40 mutantes, amostra) | Mutation Score 51,4%: 18 Killed, 17 Survived, 5 Invalid, 0 sem classificação; originais intactos |
| `sdqe indicadores` | Quality Gate aprovado; snapshot consistente, sem Critical; Spec Mutation ausente |
| `sdqe indicadores --verificar` | sem violações |

O ciclo achou o CA-072 sem teste vinculado: o teste cobria CA-058 e CA-072, mas o nome só
ligava o primeiro. O teste foi renomeado (`test_ca_058_ca_072_instavel_complementar`).

Os 17 sobreviventes estão listados em `saida-mutar.txt` da validação. Vários mudam constantes
de formato (tamanho do prefixo do hash da evidência, partes da versão) ou trocam `and`/`or` em
condições. Eles ficam registrados como dívida de teste; não há Mutation Score mínimo.
