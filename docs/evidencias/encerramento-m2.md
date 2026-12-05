# Encerramento do M2 (Design System do dashboard): resultados e pendências

Aprovado por Tony em 04/12/2026 23:10 UTC. PR #6 mergeado na `main` em 04/12/2026 23:23 UTC
(squash `76f76b1`). Sem tag nem release. O M3 não começou e depende de autorização.

## Linha do tempo

| Quando (UTC) | O quê |
|---|---|
| 04/12 21:09 | M2 autorizado, com a skill `extract-ds` |
| 04/12 21:40 | Referência visual trocada do Vizora para o AdminLTE 4.10.4 (MIT) |
| 04/12 21:50 | M2.1 entregue: extração, proposta de adaptação e proposta de stack (`f5d80af`) |
| 04/12 21:57 | Overview do AdminLTE e stack aprovados, com nove ajustes obrigatórios |
| 04/12 22:30 | M2.2 entregue: Components, Overview SDQE, estados, tema e validação (`1af1e4f`) |
| 04/12 23:00 | Gráficos de cobertura, conformidade e testes nos cards, a pedido do Tony (`b99d289`) |
| 04/12 23:10 | Design System aprovado (`6137f37`) |
| 04/12 23:23 | PR #6 mergeado (`76f76b1`) |

## Entregue

- **Catálogo** `design-system/adminlte-design-system/design-system.html`, aberto em `file://`:
  abas Overview e Components do AdminLTE, Overview SDQE e Estados SDQE, com troca de tema.
- **Components:** dez grupos copiados do Overview do AdminLTE (tipografia, cores claro e
  escuro, fundos, superfícies, 39 ícones, navegação, dados e visualização, cards, status, ações).
- **Overview SDQE** (`assets/sdqe/index.html`): Quality Gate em destaque, seis small-box sólidos
  de investigação, seis cards `card-outline` neutros, família Mutação, cinco gráficos Chart.js
  só com chaves de `counts` que se excluem, quadro "Situação dos dados".
- **Estados SDQE** (`assets/sdqe/estados.html`): classificação, disponibilidade (incompleto,
  inválido, ausente, não se aplica), atualidade, origem, inferência, evidência, tipos de
  problema e variantes do gate.
- **Tema SDQE** em Sass sobre o AdminLTE 4.10.4 e assets locais com licenças em `vendor/`.
- **Ferramentas** em `design-system/ferramentas/`: `npm run build`, `validar:dados`,
  `validar:navegador` e `gerar-catalogo.py`.
- **Documentos:** `docs/design-system/adaptacao-sdqe.md` (aprovada), `docs/design-system/stack.md`
  (aprovada) e o README do Design System (componentes, licenças, como reconstruir).

## Nove ajustes obrigatórios

| # | Ajuste | Como ficou |
|---|---|---|
| 1 | Small-box original nos atalhos | fundo sólido na cor da classificação do indicador ligado; selo com ícone e texto |
| 2 | Cards percentuais neutros | `card-outline`, borda superior na cor da classificação |
| 3 | N/A com motivo | `metric.display` e `availability_reason.message` com o código; nunca "Nenhum" nem 0 |
| 4 | Confirmado, em investigação, sobrevivente | ícones e textos distintos; "falha de teste ainda não é defeito"; "lacuna nos testes, não defeito" |
| 5 | Identificadores do contrato | `kind = indicators`, `schema_version = 1.0`, `indicators_version = indicators.v1`, `$id = sdqe/indicators/1.0`; o `1.0.0` antigo foi corrigido |
| 6 | Validação em tempo de execução | Ajv 2020 contra o schema no build, com contraprova; no M3, validador standalone do Ajv no bundle (sem `eval`) |
| 7 | XSS | `dados.js` com escape de `<`, `>`, `&`, U+2028 e U+2029; só `textContent`; CSP sem script inline nem rede |
| 8 | Roteiro | M3 Overview, M4 relatórios, M5 `sdqe painel` |
| 9 | Só campos do contrato | todo valor tem `data-campo` com JSON Pointer; o validador confere contra o documento |

## Resultados da validação

Chromium por `file://`, temas claro e escuro (`docs/design-system/capturas/validacao-navegador.txt`):

| Verificação | Resultado |
|---|---|
| Campos e estados do Overview SDQE contra o documento | 95 campos e 29 estados iguais |
| Gráficos desenhados | 5 |
| Requisições externas nas páginas do SDQE | 0 |
| Erros de console e violações de CSP | 0 |
| axe-core WCAG 2.1 A e AA (Overview SDQE, Estados, Components) | 0 violações |
| Abas do catálogo | as quatro abrem |
| Documento simulado (`validar:dados`) | válido; documento quebrado de propósito recusado com 6 problemas |
| CI do PR #6 (`verificar`) | aprovado em todos os commits |

Dados simulados: saída real do `sdqe indicadores` 0.1.3 sobre uma cópia de
`exemplos/demo-estoque-python`, com dois defeitos injetados e revisões de uma "Revisora
simulada". Marcados com `data_origin = simulado` e faixa na página.

Capturas, ZIP e cópias dos documentos: `sdqe-dashboard-m2/m2.2/` nos arquivos do projeto.
Página publicada para revisão (privada): https://claude.ai/artifact/XU26KqZd2NN5uL5hhJUkwC.

## O que não mudou

Núcleo do SDQE, cálculos e o contrato `indicators.v1`.

## Pendências conhecidas

| Pendência | Destino |
|---|---|
| `sdqe rastrear` aceita o ID do teste em forma de caminho (`tests/x.py::t`), mas a conformidade compara com a forma pontuada (`tests.x::t`); uma revisão registrada pelo caminho nunca vira "conforme" | correção no núcleo, com autorização (pendência do M1) |
| Métrica secundária com valor nulo não aponta para o seu motivo no contrato | M3: tabela fixa no frontend; ou versão futura do contrato, com aprovação |
| Gráfico de tendência entre execuções: o documento é uma fotografia de uma execução | M4 (vários documentos) ou histórico no contrato, com aprovação |
| `nao_aplicavel` existe no contrato, mas o núcleo 0.1.3 não produz | forma visual pronta; sem ação |
| Contagem de alertas por severidade não está em `counts` | relatório do M4, a partir de `items` |
| As abas do AdminLTE usam o CDN como o original; sem internet abrem sem ícones e gráficos | limitação documentada; o painel do SDQE é local |
| `gerar-catalogo.py` lê trechos do Overview do AdminLTE por número de linha | rever se a cópia do AdminLTE mudar |
| No ambiente de nuvem o `cdn.jsdelivr.net` é bloqueado | validar com `CDN_LOCAL` (pacotes do npm) |
| Páginas do SDQE são HTML estático para aprovação; não leem outro documento | M3 |
