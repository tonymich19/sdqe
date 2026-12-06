# M4.5 — Change Impact Report: entrega

Implementação da spec [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-031), sob a
autorização do Tony de 06/12/2026 22:37 UTC para seguir M4.2 → M6. Branch
`claude/project-thread-4kxgn7`, PR #22 (rascunho; main congelada). Sem merge, tag ou release.

## O que foi feito

| Parte | Arquivos |
|---|---|
| Rota `#/impacto` | `frontend/src/telas/impacto.ts`, `frontend/src/app.ts`, `frontend/src/rotas.ts` |
| Resumo do impacto (disponibilidade, atualidade, evidência, alerta de integridade do bloco) | `impacto.ts` |
| Versões comparadas (valores anterior e atual, sem marcar diferença) | `impacto.ts` (D-45-03) |
| Requisitos e critérios afetados, com texto anterior e atual, testes potencialmente impactados (associação inferida), lacuna e revalidação | `impacto.ts` (D-45-01, D-45-05) |
| Testes impactados, critérios a revalidar e regras do PRD alteradas | `impacto.ts` |
| Filtros por mudança, requisito, busca e ordem (por id ou pelo tipo de mudança) | `impacto.ts`, `rotas.ts` |
| Conferência das evidências de `change_impact.detail` e `availability_reason` | `frontend/src/evidencias.ts` (D-45-04) |
| Documento 1.0: o relatório diz que o contrato não traz o bloco e ignora os filtros | `impacto.ts` |

Nenhum campo novo no contrato e nenhuma contagem ou total calculado no painel (D-45-02).

## Testes

| Suíte | Resultado |
|---|---|
| Vitest | 476 testes em 14 arquivos, todos passaram; cobertura 99,11% linhas, 88,93% ramos |
| Playwright Chromium (`npm run verificar`) | 161 testes, todos passaram (referências anteriores sem mudança) |
| Revisão estrutural da spec (`sdqe analisar --sem-ia`) | 31 critérios, 0/0/0, 0 pendentes |

| Critérios | Teste |
|---|---|
| CA-001 a CA-025, CA-028 (unidade) | `frontend/testes/unit/impacto.test.ts` (variantes em `frontend/testes/variantes-impacto.ts`) |
| CA-010, CA-024, CA-026 a CA-030 | `frontend/testes/e2e/impacto.spec.ts` |
| CA-031 | `frontend/testes/e2e/compat.spec.ts` (`@compat`) |

As referências locais do CA-030 são `frontend/testes/e2e/referencias/impacto-*.png`. As do CI
(`referencias-ci/impacto-*.png`) são tiradas do log do job visual depois do push, como nos marcos
anteriores. Os testes que usavam `#/impacto` como exemplo de página provisória passaram a usar
`#/quality-gate` (D-45-06).

## Limitações conhecidas

- O `change_impact` lista testes "a revisar" por citação do id do critério no arquivo de teste;
  o relatório mostra isso como associação inferida, não como dependência comprovada.
- Não há medição de volume específica para este relatório: o bloco tem uma entrada por requisito e
  por critério alterado, bem menor que as listas dos relatórios anteriores. Performance com volume
  segue na pendência PV-01 do M6.

## Pendências

- PV-01 a PV-05 do plano do M6 valem também para o M4.5.
