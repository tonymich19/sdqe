# M4.2 — Traceability Matrix: entrega

Implementação da spec [requisitos.md](requisitos.md) (RF-000 a RF-008, CA-001 a CA-047), sob a
autorização do Tony de 06/12/2026 22:37 UTC para seguir M4.2 → M6. Branch
`claude/project-thread-4kxgn7`, PR #22 (rascunho; main congelada). Sem merge, tag ou release.

## O que foi feito

| Parte | Arquivos |
|---|---|
| Blocos comuns dos relatórios (reuso pedido pelo Tony, D-42-01) | `frontend/src/telas/relatorio.ts` (saiu de `qualidade.ts`; o M4.1 importa de lá) |
| Rota `#/rastreabilidade` | `frontend/src/telas/rastreabilidade.ts`, `frontend/src/app.ts`, `frontend/src/rotas.ts` |
| Filtros estado (estados reais do núcleo), requisito, relação, busca, ordem e item | `rotas.ts` (`ESTADOS_COBERTURA`; `bloqueado` e `manual` do M3 viram ignorados, D-42-02) |
| Gráfico de cobertura por estado | `PARTES_GRAFICO.requirement_coverage` em `relatorio.ts`, desenhado por `graficos.ts` |
| Painel do critério com a rastreabilidade humana | `abrirItem(..., extra)` em `relatorio.ts` + bloco `entradas("traceability")` do item de specification_compliance |
| Acessibilidade do painel lateral | `.offcanvas-body` com `tabindex="0"` e `role="region"` (regra scrollable-region-focusable do axe, que apareceu com o painel da matriz) |

Nenhum campo novo no contrato: tudo vem do M4.0 (ver a seção 1 da [proposta](proposta.md)).

## Testes

| Suíte | Resultado |
|---|---|
| Vitest | 332 testes em 11 arquivos, todos passaram; cobertura 98,91% linhas, 88,4% ramos |
| Playwright Chromium (`npm run verificar`) | 104 testes, todos passaram |
| Revisão estrutural da spec (`sdqe analisar --sem-ia`) | 47 critérios, 0/0/0, 0 pendentes |

| Critérios | Teste |
|---|---|
| CA-001 a CA-039, CA-042 (unidade) | `frontend/testes/unit/rastreabilidade.test.ts` (variantes em `frontend/testes/variantes-rastreabilidade.ts`) |
| CA-037, CA-038, CA-040 a CA-044, CA-046 | `frontend/testes/e2e/rastreabilidade.spec.ts` |
| CA-045 | `frontend/testes/e2e/compat.spec.ts` (`@compat`, Firefox e WebKit no CI) |
| CA-047 | `frontend/testes/e2e/visual.spec.ts` (Overview contra as referências do M3) |

Testes do M3 e do M4.1 que usavam `#/rastreabilidade` como exemplo de página provisória passaram a
usar `#/execucao` (CA-052 do M3, critério 069 do M4.1); o atalho do Overview agora abre a matriz.

## Volume (CA-046)

Documento de `scripts/volume_indicadores.py --saida` (escala 1, 12,25 MB): a matriz com os 2.000
critérios ficou pronta em 1.345 ms (de `page.goto` até a tabela), no Chromium do container de
desenvolvimento, sem erro no console. A primeira medida da sessão deu 2.235 ms (máquina
compartilhada com outros testes); o valor varia com a carga. A performance dos filtros e da
abertura do painel com volume é a pendência PV-01 do M6.

## Pendências

- PV-01 a PV-05 do plano do M6 valem também para o M4.2 (revisão semântica da spec com IA incluída).
