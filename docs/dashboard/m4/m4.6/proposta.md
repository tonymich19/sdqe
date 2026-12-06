# M4.6 — Quality Gate Report: proposta, decisões e plano de testes

Spec: [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-038). Autorização: a do Tony
de 06/12/2026 22:37 UTC para seguir M4.2 → M6 sem aprovações intermediárias para decisões
técnicas reversíveis. O M4.5 foi entregue antes ([entrega do M4.5](../m4.5/entrega.md)).

## 1. Fontes no documento (nenhuma mudança no contrato)

| Informação do relatório | Campo do documento | No 1.0 |
|---|---|---|
| Status, perfil, código de saída, motivos | `indicators.quality_gate.gate` | igual |
| Mensagem e evidência de cada motivo | `indicators.quality_gate.reasons[i]` (mesmo índice e mesmo code) | igual |
| Classificação, disponibilidade, atualidade, origem, última tentativa, limitações | `indicators.quality_gate` (resumo comum) | igual |
| Exceções humanas (critérios) | `quality_gate.gate_context.exceptions` (de `coverage.exception_criteria`) | não existe |
| Gate por risco | `quality_gate.gate_context.risk_gate` (de `manifest.risk_gate`) | não existe |
| Críticos sem resolução, completude, tentativas mais novas que falharam | `snapshot.quality.unresolved_critical`, `snapshot.completeness`, `snapshot.newer_failed_attempts` | igual |
| Status do gate de cada execução | `runs[].quality_gate_status` | não existe |
| Histórico de motivos críticos | `quality_gate.critical_history` | igual |

Quem autorizou cada exceção, quando, a justificativa e a validade estão em `analysis.json`
(`obligations[].override`), não no documento de indicadores (linha 42 da matriz do M4.0, "Parcial").
O relatório diz isso com texto fixo em vez de inventar os campos (D-46-03).

## 2. Decisões tomadas sem consulta (reversíveis)

| # | Decisão | Motivo |
|---|---|---|
| D-46-01 | O bloco "Como o núcleo decide" é texto fixo tirado de `docs/guia.md` e de `models.py`/`pipeline.py`; o painel só marca o status e o perfil do documento | O roadmap pede explicar a decisão do núcleo sem um segundo mecanismo de decisão |
| D-46-02 | Mensagem e evidência do motivo vêm de `quality_gate.reasons[i]` só quando o code é igual ao de `gate.reasons[i]` | O núcleo grava as duas listas na mesma ordem; a conferência do code evita juntar motivos diferentes se a ordem mudar |
| D-46-03 | Exceções humanas sem quem, quando, justificativa e validade, com texto fixo apontando o `analysis.json` | Os campos não existem no documento; trazer exigiria mudar o contrato (fora do escopo, pede aprovação) |
| D-46-04 | Itens dos motivos com link só quando o id existe no documento (requirement_coverage ou test_pass_rate) | Link é busca de id, não classificação; id que não existe fica como texto |
| D-46-05 | Filtros `motivo` (texto livre, um ou mais códigos) e `busca` | Os códigos de motivo não são fechados no contrato |
| D-46-06 | A página provisória do M3 (`pendente()`) e seus textos saem do código; os testes antigos que a usavam passam a conferir o relatório do gate e "Filtros ignorados" | Nenhuma rota fica pendente; manter código morto não tem uso. Os testes de filtro ignorado e XSS na URL continuam, agora no relatório |
| D-46-07 | Proposta visual = capturas da implementação (referências do CA-037) | Como no M4.2 a M4.5 |

## 3. Plano de testes

| Critérios | Onde |
|---|---|
| CA-001 a CA-031, CA-035 (unidade) | `frontend/testes/unit/quality-gate.test.ts`, variantes em `frontend/testes/variantes-gate.ts` |
| CA-010, CA-017, CA-032 a CA-037 | `frontend/testes/e2e/quality-gate.spec.ts` |
| CA-038 | `frontend/testes/e2e/compat.spec.ts` (`@compat`) |

## 4. Revisões da spec

| Revisão | Versão | Critérios | Critical | Warning | Info | Pendentes |
|---|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, build `018acba`) | v1 | 38 | 0 | 0 | 0 | 0 |

Revisão semântica com IA: pendência PV-04 do M6.
