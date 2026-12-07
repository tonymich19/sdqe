# M4.3 — Test Execution Report: entrega

Implementação da spec [requisitos.md](requisitos.md) (RF-000 a RF-007, CA-001 a CA-045), sob a
autorização do Tony de 06/12/2026 22:37 UTC para seguir M4.2 → M6. Branch
`claude/project-thread-4kxgn7`, PR #22 (rascunho; main congelada). Sem merge, tag ou release.

## O que foi feito

| Parte | Arquivos |
|---|---|
| Rota `#/execucao` | `frontend/src/telas/execucao.ts`, `frontend/src/app.ts`, `frontend/src/rotas.ts` |
| Resumo, contagens, gráfico por resultado, motivos e limitações | blocos comuns de `frontend/src/telas/relatorio.ts` (`PARTES_GRAFICO.test_pass_rate` novo) |
| Tabela de testes (nome, arquivo, resultado, duração, mensagem, critérios com link para a matriz, qualidade) | `execucao.ts` |
| Origem da falha: confirmada só por revisão humana usada no estado; provável sempre marcada como inferida; sem categoria de ambiente | `execucao.ts` (D-43-01, D-43-02) |
| Painel do teste com conformidade, origem e revisões de falha de cada critério | `abrirItem(..., extra)` + `entradas("failure_reviews")` |
| Histórico de testes críticos (`critical_history`) | `execucao.ts` |
| Selo de conformidade compartilhado com a matriz | `itemConformidade` e `seloConformidade` saíram de `rastreabilidade.ts` para `relatorio.ts` |
| Acessibilidade | toda tabela dos relatórios ganhou região rolável focável (`tabindex="0"`, `role="region"`), achada pelo axe no histórico |
| Itens longos nos motivos quebram linha | badge dos itens com `text-wrap text-break` (antes vazavam do card) |

Nenhum campo novo no contrato (seção 1 da [proposta](proposta.md)).

## Testes

| Suíte | Resultado |
|---|---|
| Vitest | 390 testes em 12 arquivos, todos passaram; cobertura 99,07% linhas, 89,03% ramos |
| Playwright Chromium (`npm run verificar`) | 124 testes, todos passaram (inclui as referências do M3, M4.1 e M4.2, sem mudança) |
| Revisão estrutural da spec (`sdqe analisar --sem-ia`) | 45 critérios, 0/0/0, 0 pendentes |

| Critérios | Teste |
|---|---|
| CA-001 a CA-037, CA-040 (unidade) | `frontend/testes/unit/execucao.test.ts` (variantes em `frontend/testes/variantes-execucao.ts`) |
| CA-016, CA-017, CA-035, CA-036, CA-038 a CA-042, CA-044 | `frontend/testes/e2e/execucao.spec.ts` |
| CA-043 | `frontend/testes/e2e/compat.spec.ts` (`@compat`, Firefox e WebKit no CI) |
| CA-045 | `frontend/testes/e2e/visual.spec.ts` (Overview contra as referências do M3) |

Testes dos marcos anteriores que usavam `#/execucao` como exemplo de página provisória passaram a
usar `#/mutacao-spec` (D-43-07).

## Volume (CA-044)

Documento de `scripts/volume_indicadores.py --saida` (escala 1): o relatório com os 5.000 testes
ficou pronto em 1.741 ms (de `page.goto` até a tabela), no Chromium do container, sem erro no
console. Na mesma rodada a matriz do M4.2 levou 1.410 ms. A performance dos filtros e do painel
com volume é a pendência PV-01 do M6.

## Limitações conhecidas

- O documento 1.0 não liga teste e critério; ali a origem da falha mostra o texto do 1.0 (D-43-03).
- A origem provável é por critério (o núcleo grava uma por critério), não por teste.
- Falha de ambiente não é classificada pelo núcleo; o relatório diz isso na legenda.

## Pendências

- PV-01 a PV-05 do plano do M6 valem também para o M4.3.
