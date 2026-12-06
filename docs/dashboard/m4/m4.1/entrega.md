# M4.1 — Quality Report: entrega

Implementação da proposta v2 aprovada pelo Tony em 06/12/2026 21:50 UTC ("Aprovar e implementar"),
sobre o contrato indicators 1.1 do M4.0, mantendo a leitura de documentos 1.0. Branch
`claude/project-thread-4kxgn7`, PR #22 (rascunho; a main segue congelada). Sem merge, tag ou release.

## O que foi feito

| Parte | Arquivos |
|---|---|
| Rota `#/qualidade` e filtros no hash (RF-005) | `frontend/src/rotas.ts` (chaves livres `codigo`, `canal`, `operador`, `busca`, `item`; listas fechadas de indicador, tipo, severidade, estado e ordem), `frontend/src/app.ts` (`ROTAS_PRONTAS`) |
| Seções Specification Quality, Specification Compliance e Code Mutation (RF-000 a RF-004) | `frontend/src/telas/qualidade.ts` |
| Painel lateral do item e das evidências (RF-006) | `frontend/src/painel-lateral.ts` (offcanvas sem o JS do Bootstrap: `role="dialog"`, foco preso, Esc, clique fora, foco devolvido) |
| Referências de evidência dentro de `detail` contam para a integridade | `frontend/src/evidencias.ts` (`referenciasDetalhe`) |
| Gráficos de barras por estado (CA-030, CA-038) | `frontend/src/graficos.ts` (`desenharGraficosQualidade`, usa `counts` como estão) |
| Estilos do relatório (sem mudar o tema) | `frontend/estilos/painel.scss` |
| Catálogo: grupo "Tabelas, filtros e painel lateral" (RF-009) | `design-system/ferramentas/scripts/gerar-catalogo.py`, `design-system.html` regenerado |
| Documento de volume gravável (CA-078) | `scripts/volume_indicadores.py --saida` |

Navegação a partir do Overview (RF-007): os atalhos e os botões "Abrir relatório" do M3 já
apontavam para `#/qualidade` com os filtros da spec; agora a rota tem tela. As outras rotas do M4
continuam com a página provisória do M3 (CA-069).

O painel não calcula nada: todo número exibido é campo do documento (`data-campo` conferido em
todos os testes de unidade e no navegador), os textos fixos com dígitos ficam marcados com
`data-fixo`, e ausente, `null` e lista vazia têm textos diferentes ("não disponibilizado pela
fonte", "N/A", "lista vazia na fonte").

## Testes

| Suíte | Resultado |
|---|---|
| Vitest (`npm run test:cobertura`) | 276 testes, 10 arquivos, todos passaram. Cobertura 98,69% linhas, 88,09% ramos, 97,69% funções (limites 90/85/90) |
| Playwright Chromium (`npm run e2e`) | 85 testes, todos passaram (inclui as referências visuais locais do M3 e do M4.1) |
| `npm run verificar` (gerar:conferir, tipos, cobertura, build, e2e) | passou |
| Núcleo | só `scripts/volume_indicadores.py` mudou (opção `--saida`); ruff e `pytest -k volume` passaram |

Critérios e onde cada um é verificado:

| Critérios | Teste |
|---|---|
| CA-001 | `testes/unit/qualidade-geral.test.ts` (todos os documentos reais e variantes) e `qualidade.test.ts` (variantes do M4.1) |
| CA-002 | `testes/unit/contrato.test.ts` (varre `frontend/src`, inclui os arquivos novos) |
| CA-003, CA-005 a CA-064, CA-073 (unidade) | `testes/unit/qualidade.test.ts` |
| CA-004 | `testes/e2e/visual.spec.ts` (regiões do Overview contra as referências do M3, sem mudança) |
| CA-065 a CA-068 | `testes/unit/qualidade-navegacao.test.ts` e `testes/e2e/qualidade.spec.ts` |
| CA-069, CA-070 | `testes/unit/qualidade.test.ts` |
| CA-071 (axe, claro e escuro, com painel aberto), CA-072 (offline), CA-073/CA-074 (XSS, console, CSP), CA-077 (texto longo), CA-078 (volume) | `testes/e2e/qualidade.spec.ts` |
| CA-075 | `testes/e2e/qualidade.spec.ts` contra `testes/e2e/referencias/qualidade-*.png` (12 capturas: 2 documentos × 3 seções × 2 temas). As referências do job visual do CI (`referencias-ci/`) são gravadas na primeira execução do job, como no M3 |
| CA-076 | `testes/e2e/compat.spec.ts` (`@compat`; Firefox e WebKit rodam no job `painel` do CI) |
| CA-079, CA-080 | `testes/unit/catalogo.test.ts` |

Variantes novas (em `frontend/testes/variantes-qualidade.ts`, todas válidas no schema 1.1):
código de motivo sem glossário, detalhe com campo indisponível + termo `null` + lista vazia,
reclassificação humana do AL-004, item de problema do motor, revisões de falha usada e de
histórico, exceção humana, evidência inexistente em `detail.sources` e no item, Code Mutation
desatualizado com `latest_attempt`, XSS em `detail.message`, `detail.original` e `excerpt`, e
mensagem de 2.000 caracteres.

## Volume (CA-078)

Documento gerado por `python scripts/volume_indicadores.py --saida frontend/.tmp/volume/indicators-escala-1.json`:
12.251.391 bytes, 12.820 itens, 11.170 evidências, gerado em 0,93 s e verificado em 0,47 s
(`--verificar` sem violação). Aberto por `file://` no Chromium do container de desenvolvimento
(Intel Xeon 2,30 GHz), com o tempo medido de `page.goto` até a primeira tabela da seção pedida:

| Seção pedida no hash | Linhas na seção | Tempo até a primeira tabela |
|---|---|---|
| `indicador=specification_quality` | 320 | 525 ms |
| `indicador=specification_compliance` | 2.006 | 717 ms |
| `indicador=code_mutation_score` | 3.008 | 914 ms |

Sem erro no console. O teste é pulado quando o arquivo não existe (o job do CI não tem o núcleo
Python instalado); roda no ambiente de desenvolvimento.

## Decisões tomadas na implementação (reversíveis)

- Um campo que está em `sources[].fields` e também em `unavailable_fields` aparece na fonte com
  "não disponibilizado pela fonte"; a lista separada de indisponíveis só mostra os que nenhuma
  fonte cita. Assim o painel não mostra `N/A` para um campo que a fonte não trouxe.
- O painel lateral ocupa até 50% da janela (no máximo 760 px; tela cheia abaixo de 768 px), por
  classe CSS, sem `style` inline.
- Colunas de identificador e de texto têm largura mínima; a tabela rola dentro do card em vez
  de quebrar identificadores letra a letra. O texto do critério e a mensagem do alerta continuam
  inteiros, com quebra de linha.
- Filtro ignorado aparece em `#filtros-ignorados` com `data-ignorado="chave=valor"`.

## Pendências

- Referências visuais do job do CI (`referencias-ci/qualidade-*.png`): gravadas a partir do log
  da primeira execução do job visual, como no M3.
- Revisão do glossário pelo Tony (`docs/dashboard/m4/m4.0/glossario-revisao.md`) continua aberta.
- Revisão da spec do M4.1 com IA não foi rodada (só a estrutural, 0/0/0).
