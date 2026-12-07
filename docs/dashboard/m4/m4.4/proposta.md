# M4.4 — Specification Mutation Report: proposta, decisões e plano de testes

Spec: [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-041). Autorização: a do Tony
de 06/12/2026 22:37 UTC para seguir M4.2 → M6 sem aprovações intermediárias para decisões
técnicas reversíveis. O M4.3 foi entregue antes ([entrega do M4.3](../m4.3/entrega.md)).

## 1. Fontes no documento (nenhuma mudança no contrato)

| Informação do relatório | Campo do documento (1.1) | No 1.0 |
|---|---|---|
| Resumo, score, proporções classificada e pontuável, contagens, motivos | `indicators.specification_mutation_score` | igual |
| Estados por operador | `breakdown.by_operator` | não existe |
| Mutante, estado, alegação pendente da IA | `items[].id`, `state`, `equivalence_claim_pending` | igual |
| Requisito, critério, operador, textos original e mutado, justificativa, testes, revisão humana, equivalência | `items[].detail.*` (fonte `mutante`, tipo `mutante_spec`) | não existe |

## 2. Decisões tomadas sem consulta (reversíveis)

| # | Decisão | Motivo |
|---|---|---|
| D-44-01 | Filtro `estado` usa `ESTADOS_MUTANTE` (os do núcleo, com "Não medido"); `NaoMedido` vira ignorado | Correção do achado do M3 pedida no roadmap |
| D-44-02 | "Estados por operador" e a lista de estados de mutação saem de `qualidade.ts` para `relatorio.ts`; Code Mutation e Specification Mutation usam o mesmo bloco | Reuso pedido pelo Tony; o Quality Report fica igual (CA-013, CA-041) |
| D-44-03 | Survived com alegação da IA continua Survived, com aviso; Equivalent só aparece quando o núcleo gravou Equivalent | Regra do núcleo: "Equivalent só com entrada humana; a alegação da IA fica anotada e não decide" |
| D-44-04 | O bloco de explicação descreve os estados com o texto de `docs/decisoes-de-implementacao.md` (seções de mutação da spec e decisão humana de 04/12 14:43) | Transparência sem inventar regra |
| D-44-05 | Mutante citado na spec pela posição, não pelo id | O id do mutante contém o id do critério e o motor leria como dependência |
| D-44-06 | Exemplo de página provisória nos testes antigos passa de `#/mutacao-spec` para `#/impacto` | Mesma regra dos marcos anteriores |
| D-44-07 | Proposta visual = capturas da implementação (referências do CA-038) | Como no M4.2 e no M4.3 |

## 3. Plano de testes

| Critérios | Onde |
|---|---|
| CA-001 a CA-033, CA-036 (unidade) | `frontend/testes/unit/mutacao-spec.test.ts`, variantes em `frontend/testes/variantes-mutacao-spec.ts` |
| CA-013 | também `qualidade.test.ts` (tabela de operadores do Code Mutation) |
| CA-031, CA-032, CA-034 a CA-038, CA-040 | `frontend/testes/e2e/mutacao-spec.spec.ts` |
| CA-039 | `frontend/testes/e2e/compat.spec.ts` (`@compat`) |
| CA-041 | `visual.spec.ts` e `qualidade.spec.ts` (referências existentes) |

## 4. Revisões da spec

| Revisão | Versão | Critérios | Critical | Warning | Info | Pendentes |
|---|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, build `cadc0d4`) | v1 | 41 | 0 | 0 | 0 | 0 |

Revisão semântica com IA: pendência PV-04 do M6.
