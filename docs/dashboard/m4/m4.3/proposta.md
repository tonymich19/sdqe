# M4.3 — Test Execution Report: proposta, decisões e plano de testes

Spec: [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-045). Autorização: o Tony
aprovou o M4.1 em 06/12/2026 22:37 UTC e autorizou seguir M4.2 → M6 sem novas aprovações
intermediárias para decisões técnicas reversíveis, documentando e validando cada marco antes do
seguinte. O M4.2 foi entregue antes deste marco ([entrega do M4.2](../m4.2/entrega.md)).

## 1. Fontes no documento (nenhuma mudança no contrato)

| Informação do relatório | Campo do documento (1.1) | No 1.0 |
|---|---|---|
| Resumo, Test Pass Rate, Manual Pass Rate, contagens, motivos, limitações | `indicators.test_pass_rate` | igual |
| Histórico de testes críticos | `test_pass_rate.critical_history[]` | igual |
| Teste, resultado | `items[].id`, `items[].state` | igual |
| Nome, arquivo, duração, mensagem, critérios | `items[].detail.name`, `file`, `duration_s`, `message`, `criterion_ids` (fonte `resultado`) | não existe |
| Qualidade do teste (`sdqe qualificar`) | `items[].detail.quality` (fonte `qualidade`, complementar; quase sempre em `unavailable_fields`) | não existe |
| Origem provável | `specification_compliance.items[id].probable_origin` (+ `inferred_fields`) | existe, mas sem ligação teste→critério |
| Origem confirmada e revisões humanas | `specification_compliance.items[id].detail.failure_reviews[]` (`item` = id do teste, `used_for_state`) | não existe |

O M4.0 já publica tudo; o relatório não pede campo novo ao núcleo.

## 2. Decisões tomadas sem consulta (reversíveis)

| # | Decisão | Motivo |
|---|---|---|
| D-43-01 | Origem confirmada vem só da revisão humana com `used_for_state` true cujo `item` é o id do teste; a origem provável vem do critério e sempre leva o marcador "inferida pelo SDQE" | Roadmap: "causa inferida nunca aparece como confirmada"; é a mesma regra do núcleo (`calculos.py`, revisão usada no estado) |
| D-43-02 | Categorias: `codigo` = "Produto (código)", `teste` = "Teste", `spec` = "Especificação"; **sem categoria de ambiente** | O núcleo só registra esses três valores (`ConfirmedOrigin`, `FailureTriage.origin`). Mostrar "ambiente" seria inventar; a legenda diz isso |
| D-43-03 | Em 1.0 a coluna Origem mostra o texto do 1.0 em vez de ligar teste e critério pelo nome | O 1.0 não traz `criterion_ids`; deduzir o critério pelo nome do teste seria inferência do painel |
| D-43-04 | Duração copiada como está (`0.0123 s`), sem formatação nem soma | Formatar ou somar seria cálculo; o número fica idêntico ao campo (CA-001) |
| D-43-05 | Filtro `origem` usa o valor exibido na coluna (confirmado, senão provável); `sem_classificacao` para reprovado sem nenhum dos dois | Filtrar pela coluna que a pessoa vê; não cria classificação nova |
| D-43-06 | A rota do M3 já aceitava `estado` passou/falhou/nao_executou (os estados reais); chaves novas `criterio`, `origem`, `busca`, `ordem`, `item` | Sem mudança de link existente do Overview |
| D-43-07 | Exemplo de página provisória nos testes antigos passa de `#/execucao` para `#/mutacao-spec` | Regra do M4.2: a cada rota nova, a próxima pendente vira o exemplo |
| D-43-08 | Proposta visual = capturas da própria implementação (referências do CA-042) | Como no M4.2 (D-42-05): componentes do M4.1 já aprovados |

## 3. Plano de testes

| Critérios | Onde |
|---|---|
| CA-001, CA-003 a CA-034, CA-037 | `frontend/testes/unit/execucao.test.ts` (jsdom), com as variantes de `frontend/testes/variantes-execucao.ts` |
| CA-002 | teste de código-fonte em `execucao.test.ts` |
| CA-035, CA-036 | unidade (hrefs do Overview) e `testes/e2e/execucao.spec.ts` |
| CA-038 a CA-042, CA-044 | `testes/e2e/execucao.spec.ts` (axe, offline, XSS/CSP, texto longo, referências visuais, volume) |
| CA-043 | `testes/e2e/compat.spec.ts` (`@compat`) |
| CA-045 | `testes/e2e/visual.spec.ts` (regiões do Overview contra as referências do M3) |

## 4. Revisões da spec

| Revisão | Versão | Critérios | Critical | Warning | Info | Pendentes |
|---|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, build `d83f43d`) | v1 | 45 | 0 | 0 | 0 | 0 |

Revisão semântica com IA: pendência PV-04 do M6.
