# AdminLTE Design System (referência do Dashboard SDQE)

Extração feita com a skill `extract-ds`, no fluxo "copy-first": o projeto de referência foi
copiado inteiro e passou a ser o catálogo. O Overview do AdminLTE foi aprovado tecnicamente
em 04/12/2026 e a fase 2 (Components) foi feita a partir dele. A adaptação ao SDQE está em
[`docs/design-system/adaptacao-sdqe.md`](../../docs/design-system/adaptacao-sdqe.md) e aparece
no catálogo como proposta visual, com dados simulados.

## Como abrir

Abra `design-system/adminlte-design-system/design-system.html` direto no navegador
(`file://`), sem servidor. A barra do catálogo tem quatro abas e um botão de tema claro/escuro:

| Aba | Conteúdo | Rede |
|---|---|---|
| **Overview** | o painel do AdminLTE copiado | CDN, como o original |
| **Components** | catálogo extraído do Overview (abaixo) | CDN, como o original |
| **Overview SDQE** | proposta do Overview do SDQE (`assets/sdqe/index.html`) | nenhuma; tudo local |
| **Estados SDQE** | padrões de estado (`assets/sdqe/estados.html`) | nenhuma; tudo local |

As duas primeiras precisam de internet: o AdminLTE carrega Bootstrap, ícones, fonte e gráficos
de `cdn.jsdelivr.net`. As páginas do SDQE abrem offline e também podem ser abertas sozinhas.

## Components (fase 2)

Dez grupos, com menu lateral fixo. Cada espécime é a marcação do Overview do AdminLTE copiada
como está (trechos de `assets/overview/index.html`), com a classe ou o seletor de origem
embaixo:

| Grupo | O que mostra |
|---|---|
| Tipografia | sete estilos (título da página, valor do small-box, título de card, corpo, nome do chat, `.small`, badge), com família, peso e o `font-size` declarado no CSS |
| Cores | marca, superfícies, texto, bordas e semânticas nos temas claro e escuro; estados interativos da barra lateral e sobreposições |
| Fundos | fundo do corpo, da barra lateral e terciário |
| Superfícies | card com cabeçalho, corpo e rodapé |
| Ícones | os 39 ícones do Bootstrap Icons usados no Overview, cinco por linha |
| Navegação | cabeçalho (`app-header`), barra lateral com árvore de menus, breadcrumb, rodapé |
| Dados e visualização | os quatro small-box, card com gráfico de área (Chart.js), card com mapa (jsvectormap) |
| Cards e conteúdo | chat direto |
| Status | badges |
| Ações | botões |

O catálogo é gerado por `design-system/ferramentas/scripts/gerar-catalogo.py`; não edite
`design-system.html` à mão.

## Adaptado para o SDQE

Em `assets/sdqe/` (proposta visual do M2, não é o M3):

| Arquivo | O que é |
|---|---|
| `index.html` | Overview SDQE: Quality Gate em destaque, seis small-box sólidos de investigação, seis cards de indicador em `card-outline`, família Mutação com gráficos, situação dos dados |
| `estados.html` | classificação, disponibilidade (incompleto, inválido, ausente, não se aplica), atualidade, origem, inferência, tipos de problema e variantes do gate |
| `css/sdqe.min.css` | AdminLTE 4.10.4 compilado do Sass com o tema SDQE (`ferramentas/scss/sdqe.scss`) |
| `js/tema.js` | troca de tema do AdminLTE, em arquivo externo por causa da CSP |
| `js/chart-tema.js` | preset de tema do Chart.js copiado do Overview do AdminLTE |
| `js/overview.js` | desenha os dois gráficos de mutação a partir de `counts`, sem calcular |
| `dados/indicators.v1.simulado.json` | saída real do `sdqe indicadores` sobre um cenário simulado |
| `dados/dados.js` | o mesmo documento, validado e escapado, para abrir em `file://` |
| `img/logo-sdqe.svg` | cópia de `docs/assets/logo.svg` |
| `vendor/` | dependências locais, cada uma com a sua licença |

Componentes **extraídos** sem mudança: app-header, app-sidebar, breadcrumb, small-box, card,
card-outline, ribbon, callout, badge, footer, dropdown de tema. **Adaptados**: callout do
Quality Gate (borda e ícone maiores), cores da barra lateral e do tema escuro, `$primary`,
`$code-color`. **Novos**: `.sdqe-selo`, `.sdqe-marcador`, bordas de disponibilidade
(tracejada, hachura, pontilhada), `.sdqe-inferido`, `.sdqe-faixa-simulado`, `.sdqe-familia`,
`.sdqe-mono`. A lista completa e o porquê de cada um está na proposta de adaptação.

## Licenças

| Componente | Versão | Licença | Arquivo |
|---|---|---|---|
| AdminLTE | 4.10.4 | MIT | `assets/overview/LICENSE-AdminLTE.txt`, `assets/sdqe/vendor/admin-lte/LICENSE` |
| Bootstrap | 5.3.9 | MIT | `assets/sdqe/vendor/bootstrap/LICENSE` |
| Bootstrap Icons | 1.13.2 | MIT | `assets/sdqe/vendor/bootstrap-icons/LICENSE` |
| Chart.js | 4.6.2 | MIT | `assets/sdqe/vendor/chart.js/LICENSE.md` |
| Source Sans 3 (Fontsource) | 5.3.1 | SIL OFL 1.1 | `assets/sdqe/vendor/@fontsource-variable/source-sans-3/LICENSE` |

Os trechos de JavaScript copiados do Overview do AdminLTE (`js/tema.js`, `js/chart-tema.js`)
levam a mesma licença MIT do AdminLTE, citada no cabeçalho de cada arquivo.

## Como reconstruir e validar

Em `design-system/ferramentas/` (Node 20 ou mais novo; nada disso vai para o pacote Python):

```bash
npm ci
npm run build              # CSS do tema, vendor/ com licenças, dados.js validado
npm run validar:dados      # schema indicators.v1 com Ajv 2020 e contraprova
npm run validar:navegador  # Chromium por file://: console e CSP, rede, campos, axe, screenshots
python3 scripts/gerar-catalogo.py   # regenera design-system.html
```

`validar:navegador` usa o Playwright instalado na máquina (`npm i -g playwright` e
`npx playwright install chromium`). Se a rede bloquear `cdn.jsdelivr.net`, passe
`CDN_LOCAL=<pasta>` com os pacotes do npm nas mesmas versões (`<pacote>@<versão>/package/...`);
o script responde as requisições do catálogo do AdminLTE com esses arquivos. As páginas do SDQE
não fazem requisição nenhuma e o script reprova se fizerem.

### Como o documento simulado foi produzido

1. Cópia de `exemplos/demo-estoque-python` (cujo `project.data_origin` já é `simulado`).
2. Dois defeitos injetados no código da demo: reserva aceita só com `quantidade < estoque` e
   frete grátis com `valor >= 100`.
3. `sdqe` 0.1.3 sem mudança: execução dos testes, mutação de código e de especificação,
   rastreabilidade e revisões humanas de falha assinadas por "Revisora simulada".
4. `sdqe indicadores` gera o documento, copiado sem edição para `dados/`.

## Origem

| Item | Valor |
|---|---|
| Projeto | AdminLTE, ColorlibHQ |
| Repositório | https://github.com/ColorlibHQ/AdminLTE |
| Versão | 4.10.4 (`package.json`), commit `6b146dc` |
| Licença | MIT, cópia em `assets/overview/LICENSE-AdminLTE.txt` |
| O que foi copiado | `dist/` do repositório, sem `*.map` e sem `*.rtl.*` |
| Base técnica | Bootstrap 5.3.9, Popper 2.11.8, OverlayScrollbars 2.17.1, Bootstrap Icons 1.13.2, fonte Source Sans 3 Variable |
| Gráficos e extras (CDN) | Chart.js 4.6.2, jsvectormap 1.7.0, SortableJS 1.15.7 |
| Execução | scripts clássicos, sem módulos ES; funciona em `file://` (caminho rápido da skill) |

A licença MIT permite copiar, adaptar e distribuir junto com o SDQE, mantendo o aviso de
copyright.

## Artefatos gerados

| Caminho | Conteúdo |
|---|---|
| `design-system.html` | Catálogo: Overview, Components, Overview SDQE e Estados SDQE |
| `assets/overview/` | Cópia do AdminLTE 4.10.4 (157 arquivos, cerca de 11 MB) |
| `assets/overview/index.html` | Painel principal, com o texto editorial trocado (abaixo) |
| `assets/sdqe/` | Proposta visual do SDQE (seção "Adaptado para o SDQE") |
| `README.md` | Este documento: tokens, inventário e limitações |

Mudanças feitas na cópia, todas editoriais:

* Título do painel: "Dashboard" virou "AdminLTE Design System", com a frase "Painel claro,
  cards com cantos suaves, cores sólidas de status e barra lateral escura."
* Títulos de cards "Sales Value" (2 vezes) e "Direct Chat" viraram Lorem Ipsum.
* Menus, rótulos de navegação, dados dos gráficos, `aria-*` e controles ficaram como estavam.

## Tokens extraídos

Valores lidos de `assets/overview/css/adminlte.css` (variáveis `:root` e
`[data-bs-theme=dark]`) e de `src/scss/_variables.scss` do repositório. Nada nesta seção é
inventado; a coluna "origem" diz de onde veio cada valor.

### Cores (tema claro)

| Token | Valor | Origem |
|---|---|---|
| `--bs-primary` | `#0d6efd` | Bootstrap |
| `--bs-secondary` | `#6c757d` | Bootstrap |
| `--bs-success` | `#198754` | Bootstrap |
| `--bs-info` | `#0dcaf0` | Bootstrap |
| `--bs-warning` | `#ffc107` | Bootstrap |
| `--bs-danger` | `#dc3545` | Bootstrap |
| `--bs-light` / `--bs-dark` | `#f8f9fa` / `#212529` | Bootstrap |
| Cinzas 100 a 900 | `#f8f9fa` `#e9ecef` `#dee2e6` `#ced4da` `#adb5bd` `#6c757d` `#495057` `#343a40` `#212529` | Bootstrap |
| `--bs-body-color` / `--bs-body-bg` | `#212529` / `#fff` | Bootstrap |
| `--bs-secondary-bg` / `--bs-tertiary-bg` | `#e9ecef` / `#f8f9fa` | Bootstrap |
| `--bs-border-color` | `#dee2e6` | Bootstrap |

Cada cor de status tem ainda três variações: `-text-emphasis` (texto escuro, por exemplo
`#0a3622` para success), `-bg-subtle` (fundo claro) e `-border-subtle`. Essas variações são as
que passam em contraste para texto pequeno (success: 10,4:1 sobre o próprio fundo subtle).

Tema escuro (`data-bs-theme="dark"`): corpo `#212529`, texto `#dee2e6`, fundo secundário
`#343a40`. A barra lateral do painel usa `bg-body-secondary` com `data-bs-theme="dark"`, ou
seja, é escura mesmo com o painel claro.

### Tipografia

| Token | Valor |
|---|---|
| Família | `"Source Sans 3 Variable"`, com fallback para a pilha de sistema do Bootstrap |
| Tamanho base | `1rem`, peso 400, altura de linha 1,5 |
| Títulos h1 a h6 | peso 500, margem inferior `.5rem`, tamanhos fluidos do Bootstrap (h1 `calc(1.375rem + 1.5vw)`) |
| Título de card | `1.1rem`, peso normal (`$lte-card-title-font-size`) |
| Valor do small-box | `h3`, em negrito; no celular o parágrafo cai para 12px |

### Espaçamento, grid e layout

| Token | Valor |
|---|---|
| Escala de espaçamento | a do Bootstrap: 0, .25, .5, 1, 1,5 e 3 rem (`m-*`, `p-*`, `gap-*`) |
| Gutter do grid | `1.5rem` |
| Breakpoints | sm 576px, md 768px, lg 992px, xl 1200px, xxl 1400px |
| Barra lateral | largura 250px; recolhe abaixo de `lg`; padding `.5rem` |
| Conteúdo | padding horizontal `.5rem` |
| Rodapé | padding `1rem`, borda superior 1px |
| Busca do topo | 14rem, 18rem com foco |
| Transições | `.3s ease-in-out` |

### Bordas, raios e sombras

| Token | Valor |
|---|---|
| Borda | 1px, `#dee2e6` |
| Raio | padrão `.375rem`; sm `.25rem`; lg `.5rem`; xl `1rem`; pill `50rem` |
| Sombra de card, small-box e info-box | `0 0 1px rgba(body,.125), 0 1px 3px rgba(body,.2)` (`$lte-card-shadow`) |
| Sombras do Bootstrap | sm `0 .125rem .25rem rgba(0,0,0,.075)`; padrão `0 .5rem 1rem rgba(0,0,0,.15)`; lg `0 1rem 3rem rgba(0,0,0,.175)` |
| Callout | borda esquerda de `.25rem` na cor do estado, fundo `--bs-tertiary-bg` |
| Barra de progresso | raio 1px (`$lte-progress-bar-border-radius`) |

## Inventário de componentes

Páginas da cópia onde cada componente aparece (abra pela barra lateral do Overview).

| Componente | Onde ver | Uso provável no SDQE |
|---|---|---|
| Barra lateral com árvore de menus | todas as páginas | navegação entre os relatórios |
| Cabeçalho (`app-header`) com busca, notificações e troca de tema | todas | execução de referência, tema claro/escuro |
| Breadcrumb | todas | caminho Overview → relatório → item |
| Small-box (KPI com valor, ícone e link no rodapé) | `index.html`, `widgets/small-box.html` | card de indicador com acesso ao relatório |
| Info-box (ícone, número, barra de progresso fina) | `widgets/info-box.html` | contagens secundárias (cobertos, parciais, sem teste) |
| Cards (cabeçalho, ferramentas, recolher, outline colorido) | `widgets/cards.html` | painéis de cada relatório |
| Callouts (info, success, warning, danger) | `UI/general.html` | motivos, limitações e avisos de dados |
| Ribbons (faixa no canto do card) | `UI/ribbons.html` | marca de "Dados simulados" |
| Badges | várias | estado de item, nível de evidência |
| Barras de progresso (normal, fina, listrada) | `UI/general.html` | razão numerador/denominador |
| Tabelas simples e com DataTables | `tables/simple.html`, `tables/data.html` | matriz de rastreabilidade, testes, mutantes |
| Timeline | `UI/timeline.html` | histórico de execuções e de críticos |
| Gráficos Chart.js | `charts/chartjs.html` (`apexcharts.html` só redireciona para ela) | tendência entre execuções |
| Formulários e filtros | `forms/elements.html`, `forms/advanced.html` | filtros dos relatórios |
| Layouts (sidebar mini, fixa, top-nav) | `layout/*.html` | escolha do layout final |

O mapa-múndi (jsvectormap), o chat direto e o kanban não têm uso previsto no SDQE.

## O que foi extraído e o que é inferência

* **Extraído:** os valores das tabelas de tokens, os componentes do inventário e as páginas
  em que aparecem. Tudo pode ser conferido na cópia.
* **Inferido:** a coluna "uso provável no SDQE" do inventário. É a ponte para a proposta de
  adaptação e não foi testada.
* **Adaptado:** o tema e as páginas de `assets/sdqe/`, descritos em
  [`docs/design-system/adaptacao-sdqe.md`](../../docs/design-system/adaptacao-sdqe.md).

## Limitações

1. **CDN no catálogo do AdminLTE.** As abas Overview e Components carregam Bootstrap JS,
   Popper, OverlayScrollbars, ícones, fonte e gráficos de `cdn.jsdelivr.net`, como o original.
   Sem internet elas abrem sem ícones, sem fonte e sem gráficos. As páginas do SDQE não usam CDN.
2. **Duas barras no topo.** A barra do catálogo fica acima do cabeçalho do próprio AdminLTE,
   porque em `file://` o catálogo não alcança o conteúdo do iframe para fundi-las.
3. **Páginas do SDQE escritas à mão.** `index.html` e `estados.html` são HTML estático para
   aprovação visual. Os valores batem com o documento simulado (o validador confere cada um),
   mas a página não lê outro documento: isso é o M3.
4. **Gráficos de mutação dependem de JavaScript.** O resto da página é HTML puro.
5. **Demo online não consultada.** `adminlte.io` estava bloqueado pela rede do ambiente; a fonte
   foi o repositório oficial, cujo `dist/` é o mesmo conteúdo publicado na demo.
6. **Dados de exemplo do AdminLTE.** Os gráficos, tabelas e textos em inglês das abas Overview e
   Components são fictícios do próprio template e nunca vão para o dashboard do SDQE.
7. **Capturas de página inteira.** Nas screenshots de página inteira a barra lateral do AdminLTE
   termina na altura da janela (ela é fixa); no navegador ela acompanha a rolagem.
