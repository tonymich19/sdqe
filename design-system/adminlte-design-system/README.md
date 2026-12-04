# AdminLTE Design System (referência do Dashboard SDQE)

Extração feita com a skill `extract-ds`, no fluxo "copy-first": o projeto de referência foi
copiado inteiro e passou a ser o catálogo. Nada foi redesenhado nesta etapa. A adaptação ao
SDQE é uma proposta separada, em [`docs/design-system/adaptacao-sdqe.md`](../../docs/design-system/adaptacao-sdqe.md),
e só entra no catálogo depois de aprovada.

## Como abrir

Abra `design-system/adminlte-design-system/design-system.html` direto no navegador
(`file://`), sem servidor. A aba **Overview** mostra o painel do AdminLTE copiado; a aba
**Components** fica desabilitada até a aprovação do Overview (regra da skill).

A página precisa de internet na primeira abertura: o AdminLTE carrega Bootstrap, ícones,
fonte e gráficos de `cdn.jsdelivr.net` (ver Limitações).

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
| `design-system.html` | Catálogo: barra com Overview e Components; Overview em iframe sem borda |
| `assets/overview/` | Cópia do AdminLTE 4.10.4 (157 arquivos, cerca de 11 MB) |
| `assets/overview/index.html` | Painel principal, com o texto editorial trocado (abaixo) |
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
* **Adaptado:** nada ainda. A adaptação ao SDQE está proposta em
  [`docs/design-system/adaptacao-sdqe.md`](../../docs/design-system/adaptacao-sdqe.md).

## Limitações

1. **Dependência de CDN.** Bootstrap JS, Popper, OverlayScrollbars, ícones, fonte e gráficos
   vêm de `cdn.jsdelivr.net`. Sem internet o catálogo abre sem ícones, sem fonte e sem
   gráficos. Para o dashboard final, a proposta de stack prevê empacotar esses arquivos
   localmente.
2. **Duas barras no topo.** A barra do catálogo fica acima do cabeçalho do próprio AdminLTE.
   Mantive as duas porque o cabeçalho original tem o botão da barra lateral e a troca de tema,
   e em `file://` o catálogo não consegue alcançar o conteúdo do iframe para fundi-las.
3. **Sem validação em navegador nesta etapa.** A skill pede só conferências estruturais
   (arquivos e caminhos existem); não tirei capturas de tela nem rodei testes visuais.
4. **Demo online não consultada.** `adminlte.io` estava bloqueado pela rede do ambiente. A
   fonte usada foi o repositório oficial, cujo `dist/` é o mesmo conteúdo publicado na demo.
5. **Textos em inglês e dados de exemplo.** Os dados dos gráficos e tabelas do AdminLTE são
   fictícios do próprio template. Eles ficam só no catálogo e nunca vão para o dashboard do
   SDQE.
6. **Components pendente.** A aba Components e os formatos de tokens da fase 2 da skill só
   começam depois da aprovação do Overview.
