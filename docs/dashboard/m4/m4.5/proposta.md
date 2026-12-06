# M4.5 — Change Impact Report: proposta, decisões e plano de testes

Spec: [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-031). Autorização: a do Tony
de 06/12/2026 22:37 UTC para seguir M4.2 → M6 sem aprovações intermediárias para decisões
técnicas reversíveis. O M4.4 foi entregue antes ([entrega do M4.4](../m4.4/entrega.md)).

## 1. Fontes no documento (nenhuma mudança no contrato)

| Informação do relatório | Campo do documento (1.1) | No 1.0 |
|---|---|---|
| Disponibilidade, atualidade, execução | `change_impact.availability`, `availability_reason`, `freshness`, `mismatched_inputs`, `run_id` | não existe |
| Versões comparadas | `change_impact.detail.previous`, `current` | não existe |
| Requisitos e critérios afetados, testes a revisar, lacunas, revalidação, regras do PRD | `change_impact.detail.requirements`, `criteria`, `tests_to_review`, `criteria_to_revalidate`, `prd_rules_changed`, `unchanged` | não existe |
| Estado atual do critério a revalidar | `specification_compliance.items[id].state` | — |

## 2. Decisões tomadas sem consulta (reversíveis)

| # | Decisão | Motivo |
|---|---|---|
| D-45-01 | Testes de `tests_to_review` aparecem como "potencialmente impactados", com o aviso de associação inferida | O núcleo liga teste a critério pelo id do critério no texto do arquivo (`coverage_impact.tests_by_criterion`); o roadmap pede que relação inferida não pareça dependência comprovada |
| D-45-02 | Nenhuma contagem nem total no relatório | `change_impact` não traz contagens; contar listas seria cálculo no painel |
| D-45-03 | "Versões comparadas" mostra os dois valores sem marcar diferença | O núcleo já diz o que mudou (requisitos e critérios); comparar hashes no painel seria derivação |
| D-45-04 | `conferirReferencias` passa a conferir também as evidências de `change_impact.detail` | Integridade referencial do bloco novo, mesma regra dos indicadores; não muda nenhum valor |
| D-45-05 | Critério removido sem link para a matriz | O critério não existe mais em requirement_coverage |
| D-45-06 | Exemplo de página provisória nos testes antigos passa de `#/impacto` para `#/quality-gate` | Mesma regra dos marcos anteriores |
| D-45-07 | Proposta visual = capturas da implementação (referências do CA-030) | Como no M4.2 a M4.4 |

## 3. Plano de testes

| Critérios | Onde |
|---|---|
| CA-001 a CA-025, CA-028 (unidade) | `frontend/testes/unit/impacto.test.ts`, variantes em `frontend/testes/variantes-impacto.ts` |
| CA-010, CA-024, CA-026 a CA-030 | `frontend/testes/e2e/impacto.spec.ts` |
| CA-031 | `frontend/testes/e2e/compat.spec.ts` (`@compat`) |

## 4. Revisões da spec

| Revisão | Versão | Critérios | Critical | Warning | Info | Pendentes |
|---|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, build `095df37`) | v1 | 31 | 0 | 0 | 0 | 0 |

Revisão semântica com IA: pendência PV-04 do M6.
