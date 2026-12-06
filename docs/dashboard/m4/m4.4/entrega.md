# M4.4 — Specification Mutation Report: entrega

Implementação da spec [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-041), sob a
autorização do Tony de 06/12/2026 22:37 UTC para seguir M4.2 → M6. Branch
`claude/project-thread-4kxgn7`, PR #22 (rascunho; main congelada). Sem merge, tag ou release.

## O que foi feito

| Parte | Arquivos |
|---|---|
| Rota `#/mutacao-spec` | `frontend/src/telas/mutacao-spec.ts`, `frontend/src/app.ts`, `frontend/src/rotas.ts` |
| Correção do achado do M3: filtro `estado` com os estados reais (`Não medido`, `sem_classificacao`); `NaoMedido` vira ignorado | `rotas.ts` (D-44-01) |
| Explicação "Mutação de código × mutação de especificação" e dos sete estados | `mutacao-spec.ts` (texto de `docs/decisoes-de-implementacao.md`, D-44-04) |
| Estados por operador como bloco comum (Code Mutation e Specification Mutation) | `porOperador` e `MUTACAO` saíram de `qualidade.ts` para `relatorio.ts` (D-44-02) |
| Survived com alegação da IA continua Survived, com aviso; lacuna nos testes sinalizada | `mutacao-spec.ts` (D-44-03) |
| Filtros por estado, operador, requisito, critério, busca nos textos, ordem e item | `mutacao-spec.ts` |

Nenhum campo novo no contrato (seção 1 da [proposta](proposta.md)).

## Testes

| Suíte | Resultado |
|---|---|
| Vitest | 434 testes em 13 arquivos, todos passaram; cobertura 99,12% linhas, 89,31% ramos |
| Playwright Chromium (`npm run verificar`) | 143 testes, todos passaram (referências do M3, M4.1, M4.2 e M4.3 sem mudança) |
| Revisão estrutural da spec (`sdqe analisar --sem-ia`) | 41 critérios, 0/0/0, 0 pendentes |

| Critérios | Teste |
|---|---|
| CA-001 a CA-033, CA-036 (unidade) | `frontend/testes/unit/mutacao-spec.test.ts` (variantes em `frontend/testes/variantes-mutacao-spec.ts`) |
| CA-031, CA-032, CA-034 a CA-038, CA-040 | `frontend/testes/e2e/mutacao-spec.spec.ts` |
| CA-039 | `frontend/testes/e2e/compat.spec.ts` (`@compat`) |
| CA-041 | `visual.spec.ts` e `qualidade.spec.ts` (referências existentes, sem mudança) |

Os testes que usavam `#/mutacao-spec` como exemplo de página provisória passaram a usar
`#/impacto` (D-44-06).

## Volume (CA-040)

Documento de `scripts/volume_indicadores.py --saida` (escala 1): o relatório com os 500 mutantes da
spec ficou pronto em 607 ms (de `page.goto` até a tabela), no Chromium do container, sem erro no
console. Performance de filtros e painel com volume: pendência PV-01 do M6.

## Limitações conhecidas

- Os documentos reais disponíveis só têm mutantes Invalid e "Não medido"; os outros estados foram
  validados com a variante `estados-mutacao`, cujas contagens e métrica seguem a regra do núcleo.

## Pendências

- PV-01 a PV-05 do plano do M6 valem também para o M4.4.
