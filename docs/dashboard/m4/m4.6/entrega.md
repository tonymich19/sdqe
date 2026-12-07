# M4.6 — Quality Gate Report: entrega

Implementação da spec [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-038), sob a
autorização do Tony de 06/12/2026 22:37 UTC para seguir M4.2 → M6. Branch
`claude/project-thread-4kxgn7`, PR #22 (rascunho; main congelada). Sem merge, tag ou release.

## O que foi feito

| Parte | Arquivos |
|---|---|
| Rota `#/quality-gate` | `frontend/src/telas/quality-gate.ts`, `frontend/src/app.ts`, `frontend/src/rotas.ts` |
| Decisão do núcleo (status, perfil, código de saída, execução) e resumo comum do indicador | `quality-gate.ts`; `resumo()` em `relatorio.ts` deixa de mostrar "motivo não disponibilizado" para o gate, que não tem valor numérico |
| "Como o núcleo decide": texto fixo dos quatro status, dois perfis e três códigos, com o status e o perfil do documento marcados | `quality-gate.ts` (D-46-01) |
| Motivos do gate com mensagem e evidência do motivo de mesmo índice e code, itens com link para a matriz ou o Test Execution | `quality-gate.ts` (D-46-02, D-46-04) |
| Filtros `motivo` e `busca` no hash | `rotas.ts` (D-46-05) |
| Exceções humanas (com o limite do documento dito em texto fixo), gate por risco, críticos sem resolução, completude, execuções com o status do gate, histórico de motivos críticos, limitações e links para alertas | `quality-gate.ts` (D-46-03) |
| Página provisória do M3 removida: todas as rotas têm relatório | `frontend/src/telas/estados.ts`, `app.ts` (D-46-06) |

Nenhum campo novo no contrato, nenhuma regra de gate no painel e nenhum cálculo: o relatório copia
campos e marca o status gravado.

## Testes

| Suíte | Resultado |
|---|---|
| Vitest | 529 testes em 15 arquivos, todos passaram; cobertura 99,11% linhas, 88,06% ramos |
| Playwright Chromium (`npm run verificar`) | 181 testes, todos passaram. As referências do Overview (CA-067 do M3) são as originais, sem mudança: elas foram apagadas por engano junto com as novas (`quality-gate-*.png`) e restauradas do commit anterior; a regressão visual passou contra elas |
| Revisão estrutural da spec (`sdqe analisar --sem-ia`) | 38 critérios, 0/0/0, 0 pendentes |

| Critérios | Teste |
|---|---|
| CA-001 a CA-031, CA-035 (unidade) | `frontend/testes/unit/quality-gate.test.ts` (variantes em `frontend/testes/variantes-gate.ts`) |
| CA-010, CA-017, CA-032 a CA-037 | `frontend/testes/e2e/quality-gate.spec.ts` |
| CA-038 | `frontend/testes/e2e/compat.spec.ts` (`@compat`) |

Os testes que usavam `#/quality-gate` como página provisória (app, relatórios do M4.1 ao M4.5,
interação, overview, compat e acessibilidade) passaram a conferir o relatório do gate e
"Filtros ignorados". As referências do CI (`referencias-ci/quality-gate-*.png`) são tiradas do log
do job visual depois do push, como nos marcos anteriores.

## Limitações conhecidas

- Quem autorizou cada exceção, quando, a justificativa e a validade não estão no documento de
  indicadores (ficam em `analysis.json`); o relatório diz isso em vez de mostrar os campos. Trazer
  esses campos exige mudar o contrato, o que pede aprovação.
- Nenhum documento real disponível tem `risk_gate` nem exceções; esses blocos foram validados com
  as variantes `risco` e `excecoes`, que seguem `evaluate_gate` e `risco.reasons` do núcleo.

## Pendências

- PV-01 a PV-05 do plano do M6 valem também para o M4.6.
