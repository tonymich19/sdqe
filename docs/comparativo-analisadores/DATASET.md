# DATASET — conjunto de avaliação do benchmark comparativo

Data: 07/12/2026. Estado: **Golden v2 atual medido; ampliação desenhada, ainda não escrita**.
Todos os casos são sintéticos. Nenhum dado real ou confidencial da CIAL entra aqui.

## 1. Ponto de partida: Golden v2 (`golden/semantica-v2.json`, versão `2026-12-05.v5-proposta`)

SHA-256 `7555a38d…167c`. 46 casos: 33 de desenvolvimento e 13 reservados.

| Divisão | Casos | Aprovados por pessoa | Casos sem defeito esperado | Achados esperados | Obrigações esperadas | Com fontes (cenário B) |
| --- | --- | --- | --- | --- | --- | --- |
| desenvolvimento | 33 | 13 (HUM-016) | 19 | 16 | 47 | 2 |
| reservada | 13 | 0 | 4 | 10 | 15 | 1 |

Dos 13 aprovados: **9 achados esperados** e 5 casos sem defeito. É pouco para estimar P/R com
alguma precisão (um acerto muda o recall em 11 pontos). A reservada só foi lida em metadados
(categoria, contagens); as expectativas dela não foram abertas nesta etapa.

Tipos de documento: functional_spec 41, process_checklist 1, manual_test_case 1, gherkin 1,
test_plan 1, hybrid 1. **Não há PRD.**

## 2. Cobertura das categorias pedidas

| Categoria pedida | Casos no Golden v2 | Situação |
| --- | --- | --- |
| Ambiguidades | termo_vago_irrelevante, termo_vago_impeditivo | coberto (2) |
| Contradições | contradicao (2), contexto_contraditorio (1) | coberto (3) |
| Redundâncias | — | **ausente** |
| Requisitos incompletos | criterio_parcialmente_testavel (3), parte de limite_numerico | coberto |
| Não testáveis | especificacao_totalmente_bloqueada (1) | fraco (1) |
| Dependências indefinidas | referencia_fabricada (2), criterios_dependentes (2), dependencia_nao_obrigatoria (1) | coberto |
| Condições de fronteira | limite_numerico (7), limite_temporal (1) | coberto, concentrado |
| Regras de negócio compostas | comportamentos_inseparaveis (1) | fraco |
| Conjunções e disjunções | — (só implícitas) | **ausente** |
| Negação | regra_negativa (1) | fraco |
| Exceções | excecao (1) | fraco |
| Quantificadores | quantificador (1, reservado) | fraco |
| Condições temporais | limite_temporal (1), processo_assincrono (2) | parcial |
| Decomposição de obrigações | obrigações esperadas em quase todos os casos | coberto (só para quem decompõe) |
| Preservação de significado | conversao_com_perda (1) | fraco |
| Specs válidas sem defeito | 23 casos sem achado esperado | coberto |
| PRD × Feature Spec × Test Spec | checklist, caso manual, gherkin, plano de teste, híbrido; sem PRD | **PRD ausente** |
| Idioma (efeito PT × EN) | só português | **ausente** (ver RESEARCH.md, seção 4) |

Viés conhecido: o Golden v2 foi escrito em torno dos conceitos do SDQE (obrigação,
liberado/bloqueado, Critical por termo sem definição). A comparação usa o contrato neutro, mas a
escolha do que é "defeito" ainda reflete esse olhar. A ampliação reduz isso com casos escritos a
partir das categorias da literatura de qualidade de requisitos (ambiguidade, completude,
consistência, verificabilidade, redundância), não a partir do motor do SDQE.

## 3. Ampliação proposta (Golden comparativo v1, `golden/comparativo-v1.json`)

Formato: os mesmos campos de entrada do Golden v2 e a expectativa **já no contrato neutro**
(`achados[]` com requisito, categoria, severidade, trecho literal; `obrigacoes[]` quando
aplicável; `relacoes[]` lógicas quando aplicável), mais `origem`, `aprovacao` e `divisao`.

Meta por categoria (desenvolvimento + reservada):

| Bloco | Casos novos | Observação |
| --- | --- | --- |
| Redundância (exata, parcial, entre seções) | 4 + 2 | inclui redundância benigna (repetição explicativa) como não defeito |
| Conjunção/disjunção ("e", "ou", "e/ou", "um dos", "ambos") | 4 + 2 | com obrigações e relação lógica esperadas |
| Negação e dupla negação | 2 + 2 | |
| Exceções ("exceto", "salvo", "a menos que") | 2 + 2 | |
| Quantificadores ("todos", "nenhum", "ao menos", "no máximo") | 2 + 2 | |
| Temporais (antes/depois, prazos, janelas, ordem) | 3 + 2 | |
| Regras compostas (condição + exceção + limite) | 3 + 2 | foco em decomposição |
| Preservação de significado (paráfrase correta × que muda o sentido) | 2 + 2 | mede quem reescreve/decompõe |
| Não testáveis (sem oráculo, subjetivos) | 2 + 2 | |
| Specs válidas sem defeito, mais longas | 3 + 3 | medem FP em documento realista |
| PRD, Feature Spec e Test Spec do mesmo recurso | 3 + 3 | mesmo defeito em três tipos de documento |
| Pares bilíngues (PT e EN do mesmo caso) | 4 + 4 | só para medir efeito de idioma; contados à parte |
| Cenário B (spec + plano + tarefas) | 4 + 3 | contradição spec×plano, tarefa sem requisito, requisito sem tarefa |

Total previsto: ~40 casos de desenvolvimento e ~31 reservados novos, somando aos 46 atuais.
Alvo para poder concluir algo: **≥ 60 achados esperados adjudicados na reservada** e ≥ 3 por
categoria avaliada (abaixo disso a categoria é relatada como inconclusiva).

## 4. Regras

1. Separação: casos de desenvolvimento podem orientar ajustes; reservados não são lidos por
   quem ajusta a PoC e só rodam uma vez, depois dos limites da Fase 8 (já fixados) e da
   adjudicação.
2. Respostas esperadas nunca entram nos prompts dos participantes.
3. **Adjudicação humana**: cada caso novo nasce `proposta_ia` e só entra no placar oficial com
   aprovação do Tony (ou de quem ele designar). Ambiguidades do próprio caso (quando a
   expectativa é discutível) vão para uma planilha de revisão, com a pergunta explícita.
4. Caso sem adjudicação = indicativo, relatado separado, nunca "verdade".
5. Hash SHA-256 do arquivo gravado em cada rodada; mudança de caso cria nova versão.

## 5. Próximo passo

Escrever os casos novos de desenvolvimento e a planilha de adjudicação; os reservados são
escritos depois e entregues ao Tony para revisão antes de qualquer execução.
