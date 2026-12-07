"""Gera design-system.html (catálogo) com Overview, Components, Overview SDQE e Estados SDQE.

Os espécimes de Components são trechos copiados do Overview aprovado (assets/overview/index.html),
com os caminhos relativos ajustados para a raiz do catálogo. Os trechos são lidos por número de
linha do index.html do AdminLTE 4.10.4; se a cópia mudar, os intervalos precisam ser revistos.
Uso: python3 scripts/gerar-catalogo.py
"""

from pathlib import Path

DS = Path(__file__).resolve().parents[2] / "adminlte-design-system"
SRC = (DS / "assets/overview/index.html").read_text().splitlines()


def lines(a: int, b: int) -> str:
    out = "\n".join(SRC[a - 1 : b])
    return out.replace('src="./', 'src="./assets/overview/').replace('href="./', 'href="./assets/overview/')


def meta(code: str, nota: str = "") -> str:
    n = f'<span class="ds-nota">{nota}</span>' if nota else ""
    return f'<div class="ds-meta"><code>{code}</code>{n}</div>'


def spec(nome: str, corpo: str, code: str, nota: str = "") -> str:
    return f'<div class="ds-spec"><h3 class="ds-spec-nome">{nome}</h3>{corpo}{meta(code, nota)}</div>'


def grupo(gid: str, titulo: str, corpo: str) -> str:
    return f'<section class="ds-grupo" id="g-{gid}" aria-labelledby="t-{gid}"><h2 class="ds-grupo-titulo" id="t-{gid}">{titulo}</h2>{corpo}</section>'


# ---------------------------------------------------------------- Tipografia
tipos = [
    ("Heading 1", "500", '<h1 class="mb-0 fs-3">AdminLTE Design System</h1>', "h1.fs-3", "1.75rem | calc(1.3rem + 0.6vw)"),
    ("Valor do small-box", "700", '<div class="small-box text-bg-primary ds-sem-moldura"><div class="inner"><h3>150</h3></div></div>', ".small-box h3", "2.2rem | calc(1.345rem + 1.14vw)"),
    ("Título de card", "400", '<div class="card ds-sem-moldura border-0 shadow-none bg-transparent"><h3 class="card-title">Lorem Ipsum</h3></div>', ".card-title", "1.1rem"),
    ("Text 1", "400", "<p class=\"mb-0\">New Orders</p>", "body (--bs-body-font-size)", "1rem"),
    ("Nome no chat", "600", '<div class="direct-chat"><span class="direct-chat-name">Alexander Pierce</span></div>', ".direct-chat-name", "1rem"),
    ("Meta", "400", '<span class="small">23 Jan 2:00 pm</span>', "small, .small", "0.875em"),
    ("Badge", "700", '<span class="badge text-bg-primary">3</span>', ".badge (--bs-badge-font-size)", "0.75em"),
]
tip = "".join(
    f'<div class="ds-tipo"><div class="ds-tipo-papel"><strong>{p}</strong><span>Source Sans 3 Variable · {w}</span></div>'
    f'<div class="ds-tipo-amostra">{html}</div><div class="ds-tipo-tamanho">{tam}</div>{meta(code)}</div>'
    for p, w, html, code, tam in tipos
)

# ---------------------------------------------------------------- Cores
cores = {
    "Marca e destaque": [
        ("Primária", "--bs-primary", "#0d6efd", "#0d6efd", "small-box primário, botão Send, links"),
    ],
    "Superfícies": [
        ("Fundo do corpo", "--bs-body-bg", "#fff", "#212529", "header, cards"),
        ("Fundo secundário", "--bs-secondary-bg", "#e9ecef", "#343a40", "barra lateral (bg-body-secondary)"),
        ("Fundo terciário", "--bs-tertiary-bg", "#f8f9fa", "rgb(43, 48, 53)", "fundo da aplicação (bg-body-tertiary)"),
    ],
    "Texto e ícones": [
        ("Texto principal", "--bs-body-color", "#212529", "#dee2e6", "texto do corpo"),
        ("Texto secundário", "--bs-secondary-color", "rgba(33, 37, 41, 0.75)", "rgba(222, 226, 230, 0.75)", "subtítulos, timestamps"),
        ("Texto de ênfase", "--bs-emphasis-color", "#000", "#fff", "títulos de tooltip"),
    ],
    "Bordas": [
        ("Borda", "--bs-border-color", "#dee2e6", "#495057", "header, cards, rodapé"),
    ],
    "Semânticas": [
        ("Sucesso", "--bs-success", "#198754", "#198754", "small-box de sucesso"),
        ("Aviso", "--bs-warning", "#ffc107", "#ffc107", "small-box de aviso, navbar-badge"),
        ("Perigo", "--bs-danger", "#dc3545", "#dc3545", "small-box de perigo, navbar-badge"),
        ("Informação", "--bs-info", "#0dcaf0", "#0dcaf0", "rótulo Informational na barra lateral"),
        ("Secundária", "--bs-secondary", "#6c757d", "#6c757d", "nav-badge da barra lateral"),
    ],
}


def swatch(var: str, tema: str, valor: str) -> str:
    return (
        f'<div class="ds-cor-modo" data-bs-theme="{tema}"><span class="ds-swatch" style="background:var({var})"></span>'
        f'<span class="ds-cor-valor">{"Claro" if tema == "light" else "Escuro"}: <code>{valor}</code></span></div>'
    )


cor_html = ""
for nome_grupo, itens in cores.items():
    cor_html += f'<h3 class="ds-subtitulo">{nome_grupo}</h3><div class="ds-cores">'
    for label, var, claro, escuro, uso in itens:
        cor_html += (
            f'<div class="ds-cor"><div class="ds-cor-label"><strong>{label}</strong> <code>{var}</code></div>'
            f"{swatch(var, 'light', claro)}{swatch(var, 'dark', escuro)}<div class=\"ds-nota\">{uso}</div></div>"
        )
    cor_html += "</div>"
estados_cor = [
    ("Item da barra lateral", "Default | Hover | Active", ".app-sidebar (tema escuro)", "transparent | rgba(255, 255, 255, 0.1) | rgba(255, 255, 255, 0.1)", "--lte-sidebar-hover-bg, --lte-sidebar-menu-active-bg"),
    ("Rodapé do small-box", "Default | Hover", ".small-box > .small-box-footer", "rgba(0, 0, 0, 0.07) | rgba(0, 0, 0, 0.1)", ""),
    ("Anel de foco", "Focus", "foco de controles", "rgba(13, 110, 253, 0.25)", "--bs-focus-ring-color"),
]
cor_html += '<h3 class="ds-subtitulo">Estados interativos</h3><div class="ds-cores">'
for label, estados, onde, valores, token in estados_cor:
    cor_html += (
        f'<div class="ds-cor"><div class="ds-cor-label"><strong>{label}</strong> {f"<code>{token}</code>" if token else ""}</div>'
        f'<div class="small">{estados}</div><div><code>{valores}</code></div><div class="ds-nota">{onde}</div></div>'
    )
cor_html += "</div>"
cor_html += (
    '<h3 class="ds-subtitulo">Sobreposições</h3><div class="ds-cores"><div class="ds-cor">'
    '<div class="ds-cor-label"><strong>Ícone do small-box</strong></div>'
    '<div class="small-box text-bg-success ds-amostra-ovl"><div class="inner"><h3>53%</h3></div>'
    '<i class="small-box-icon bi bi-graph-up" aria-hidden="true"></i></div><div><code>rgba(0, 0, 0, 0.15)</code></div>'
    '<div class="ds-nota">.small-box .small-box-icon sobre o fundo sólido</div></div></div>'
)

# ---------------------------------------------------------------- Fundos e superfícies
fundos = (
    spec("Fundo da aplicação", '<div class="bg-body-tertiary ds-fundo"></div>', "body.bg-body-tertiary", "fundo principal do Overview e desta aba")
    + spec("Fundo da barra lateral", '<div class="app-sidebar bg-body-secondary shadow ds-fundo" data-bs-theme="dark"></div>', 'aside.app-sidebar.bg-body-secondary[data-bs-theme="dark"]')
    + spec("Fundo do cabeçalho", '<div class="bg-body border-bottom ds-fundo"></div>', "nav.app-header.bg-body")
    + spec("Gradiente primário", '<div class="text-white bg-primary bg-gradient border-primary ds-fundo"></div>', ".bg-primary.bg-gradient", "card do mapa")
)
superficies = (
    spec("Card", '<div class="card"><div class="card-header"><h3 class="card-title">Lorem Ipsum</h3></div><div class="card-body">&nbsp;</div></div>', ".card", "sombra 0 0 1px rgba(body,.125), 0 1px 3px rgba(body,.2); raio .375rem")
)

# ---------------------------------------------------------------- Ícones
icones = "arrows-fullscreen bell-fill book box-arrow-in-right box-seam-fill chat-text chat-text-fill check-lg chevron-right circle circle-fill circle-half clipboard-fill clock-fill dash-lg envelope file-earmark file-earmark-fill file-earmark-text fullscreen-exit graph-up grid-1x2 link-45deg list moon-fill palette pencil-square people people-fill plus-lg record-circle-fill search speedometer star-fill sun-fill table translate tree-fill x-lg".split()
icones_html = '<div class="ds-icones">' + "".join(
    f'<div class="ds-icone"><i class="bi bi-{i}" aria-hidden="true"></i><code>bi-{i}</code></div>' for i in icones
) + "</div>" + meta("Bootstrap Icons 1.13.2 (CDN)", "ícones usados no Overview")

# ---------------------------------------------------------------- Componentes
cabecalho = spec("Cabeçalho", f'<div class="ds-recorte">{lines(121, 476)}</div>', "nav.app-header.navbar.navbar-expand.bg-body", "menus suspensos de mensagens, notificações, idioma, tema e usuário")
sidebar_html = (
    lines(479, 524) + "\n" + lines(525, 600) + "\n" + lines(601, 609) + "</li>\n" + lines(1101, 1119)
    + "\n</ul></nav></div></aside>"
)
barra = spec("Barra lateral", f'<div class="ds-sidebar">{sidebar_html}</div>', "aside.app-sidebar · ul.sidebar-menu[data-lte-toggle=treeview]", "treeview, nav-header, nav-badge, busca do menu")
breadcrumb = spec("Breadcrumb", lines(1151, 1156), "nav > ol.breadcrumb")
rodape = spec("Rodapé", f'<div class="ds-recorte">{lines(1638, 1649)}</div>', "footer.app-footer")
small_box = spec("Small-box", lines(1168, 1295), ".small-box.text-bg-{primary|success|warning|danger}", "variantes observadas: primary, success, warning, danger; ícone escala no hover")
grafico = spec("Card com gráfico de área", lines(1300, 1315), ".card · canvas#revenue-chart (Chart.js 4.6.2)", "tema do gráfico pelo preset do AdminLTE")
mapa = spec("Card gradiente com mapa e sparklines", lines(1584, 1626), ".card.bg-primary.bg-gradient · #world-map (jsvectormap 1.7.0)")
chat = spec("Card de chat direto", lines(1318, 1578), ".card.direct-chat.direct-chat-primary", "card-tools com badge, recolher e remover; input-group com botão")
badges = spec(
    "Badges",
    '<div class="d-flex gap-3 align-items-center flex-wrap"><span class="badge text-bg-primary">3</span>'
    '<span class="badge text-bg-danger">3</span><span class="badge text-bg-warning">15</span>'
    '<span class="badge text-bg-secondary">12</span></div>',
    ".badge.text-bg-{primary|danger|warning|secondary}",
    "no Overview: card-tools (primary), navbar-badge (danger, warning), nav-badge (secondary)",
)
botoes = spec(
    "Botões",
    '<div class="d-flex gap-3 align-items-center flex-wrap"><button type="button" class="btn btn-primary">Send</button>'
    '<button type="button" class="btn btn-tool" aria-label="Collapse card"><i class="bi bi-plus-lg"></i></button>'
    '<button type="button" class="btn btn-tool" aria-label="Remove card"><i class="bi bi-x-lg"></i></button>'
    '<span class="p-2 bg-body-secondary rounded" data-bs-theme="dark"><a href="#components" class="btn btn-sm btn-outline-light d-inline-flex align-items-center gap-2"><i class="bi bi-book" aria-hidden="true"></i> View documentation</a></span></div>',
    ".btn.btn-primary · .btn.btn-tool · .btn.btn-sm.btn-outline-light",
)

# ---------------------------------------------------------------- Tabelas, filtros e painel lateral (M4.1, D-04)
# Componentes do AdminLTE 4.10.4 copiado que o Quality Report usa e que não estavam nesta aba.
# Mesmas classes do original; só o conteúdo de exemplo é do SDQE. Nenhuma cor, fonte ou
# espaçamento novo (CA-079 e CA-080 do M4.1).
ORIGEM_TABELA = "assets/overview/tables/simple.html"
ORIGEM_FORM = "assets/overview/forms/elements.html"
ORIGEM_UI = "assets/overview/UI/general.html"
tabela = spec(
    "Tabela compacta com destaque de linha",
    '<div class="table-responsive"><table class="table table-sm table-hover align-middle mb-0"><caption class="visually-hidden">Exemplo</caption>'
    '<thead><tr><th scope="col" aria-sort="ascending">ID</th><th scope="col">Severidade</th><th scope="col">Código</th><th scope="col">Detalhe</th></tr></thead>'
    '<tbody><tr><td class="sdqe-mono">AL-001</td><td><span class="sdqe-selo text-danger-emphasis"><i class="bi bi-x-octagon-fill" aria-hidden="true"></i>Critical</span></td><td class="sdqe-mono">CONTRADICAO</td>'
    '<td><button type="button" class="btn btn-outline-secondary btn-sm py-0">Detalhe</button></td></tr>'
    '<tr><td class="sdqe-mono">AL-004</td><td><span class="sdqe-selo text-warning-emphasis"><i class="bi bi-exclamation-triangle-fill" aria-hidden="true"></i>Warning</span></td><td class="sdqe-mono">CASO_NAO_COBERTO</td>'
    '<td><button type="button" class="btn btn-outline-secondary btn-sm py-0">Detalhe</button></td></tr></tbody></table></div>',
    "table.table.table-sm.table-hover",
    f"origem: {ORIGEM_TABELA}",
)
busca = spec(
    "Busca",
    '<div class="input-group input-group-sm"><span class="input-group-text"><i class="bi bi-search" aria-hidden="true"></i></span>'
    '<input class="form-control" type="search" aria-label="Pesquisar" placeholder="ID, código, mensagem ou texto"></div>',
    ".input-group.input-group-sm > .input-group-text + .form-control",
    f"origem: {ORIGEM_FORM}",
)
selecao = spec(
    "Seleção",
    '<label class="form-label small mb-1" for="ds-sel-estado">Estado</label><select class="form-select form-select-sm" id="ds-sel-estado">'
    "<option>Todos</option><option>Survived</option><option>Killed</option></select>",
    "select.form-select.form-select-sm",
    f"origem: {ORIGEM_FORM}",
)
abas = spec(
    "Abas",
    '<nav class="nav nav-pills gap-1" aria-label="Exemplo de abas"><a class="nav-link active" aria-current="page" href="#g-tabelas">Specification Quality</a>'
    '<a class="nav-link" href="#g-tabelas">Specification Compliance</a><a class="nav-link" href="#g-tabelas">Code Mutation</a></nav>',
    ".nav.nav-pills > .nav-link",
    f"origem: {ORIGEM_UI}",
)
painel_lateral = spec(
    "Painel lateral",
    '<div class="offcanvas offcanvas-end show position-static w-100 border" tabindex="-1" role="dialog" aria-labelledby="ds-painel-titulo">'
    '<div class="offcanvas-header border-bottom"><h3 class="offcanvas-title fs-5" id="ds-painel-titulo">Detalhe de <span class="sdqe-mono">AL-001</span></h3>'
    '<button type="button" class="btn-close" aria-label="Fechar"></button></div>'
    '<div class="offcanvas-body small"><p class="text-body-secondary">Valores copiados do documento, agrupados pela fonte de cada campo.</p>'
    '<dl class="row mb-0"><dt class="col-4 sdqe-mono">code</dt><dd class="col-8">CONTRADICAO</dd><dt class="col-4 sdqe-mono">line</dt><dd class="col-8">125</dd></dl></div></div>',
    ".offcanvas.offcanvas-end",
    f"origem: {ORIGEM_UI} (no painel abre à direita sobre a página; aqui aparece no lugar)",
)

GRUPOS = [
    ("tipografia", "Tipografia", tip),
    ("cores", "Cores", cor_html),
    ("fundos", "Fundos", fundos),
    ("superficies", "Superfícies", superficies),
    ("icones", "Ícones", icones_html),
    ("navegacao", "Navegação", cabecalho + barra + breadcrumb + rodape),
    ("dados", "Dados e visualização", small_box + grafico + mapa),
    ("cards", "Cards e conteúdo", chat),
    ("status", "Status", badges),
    ("acoes", "Ações", botoes),
    ("tabelas", "Tabelas, filtros e painel lateral", tabela + busca + selecao + abas + painel_lateral),
]

menu = "".join(f'<li><a href="#g-{g}" data-grupo="{g}">{t}</a></li>' for g, t, _ in GRUPOS)
corpo = "".join(grupo(g, t, c) for g, t, c in GRUPOS)
scripts_graficos = "\n".join(SRC[1733:1894 + 1]) + "\n" + "\n".join(SRC[1895:2014])

head = """<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>AdminLTE Design System</title>
    <script src="./assets/sdqe/js/tema.js"></script>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource-variable/source-sans-3@5.3.1/index.css" crossorigin="anonymous" />
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.13.2/font/bootstrap-icons.min.css" crossorigin="anonymous" />
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/jsvectormap@1.7.0/dist/jsvectormap.min.css" crossorigin="anonymous" />
    <link rel="stylesheet" href="./assets/overview/css/adminlte.css" />
    <style>
      html, body { height: 100%; margin: 0; }
      body { display: flex; flex-direction: column; }
      .ds-nav .nav-link[aria-disabled="true"] { opacity: .45; pointer-events: none; }
      .ds-nav .nav-link.active { font-weight: 600; border-bottom: 2px solid var(--bs-primary); }
      .ds-view { flex: 1 1 auto; min-height: 0; display: none; }
      .ds-view.active { display: block; }
      .ds-view iframe { border: 0; width: 100%; height: 100%; display: block; }
      /* Components: fundo principal do Overview, menu lateral fixo, grupos empilhados */
      #view-components.active { display: flex; overflow: hidden; }
      .ds-menu { flex: 0 0 13rem; position: sticky; top: 0; overflow-y: auto; padding: 1.25rem 1rem; border-right: 1px solid var(--bs-border-color); }
      .ds-menu ul { list-style: none; padding: 0; margin: 0; }
      .ds-menu a { display: block; padding: .35rem .5rem; border-radius: var(--bs-border-radius); color: var(--bs-body-color); text-decoration: none; }
      .ds-menu a:hover, .ds-menu a.active { background: var(--bs-secondary-bg); }
      .ds-main { flex: 1 1 auto; overflow-y: auto; padding: 1.5rem 2rem 4rem; }
      .ds-grupo { margin-bottom: 3rem; scroll-margin-top: 1rem; }
      .ds-grupo-titulo { font-size: 1.5rem; font-weight: 600; margin-bottom: 1rem; padding-bottom: .5rem; border-bottom: 1px solid var(--bs-border-color); }
      .ds-subtitulo { font-size: 1rem; font-weight: 600; margin: 1.25rem 0 .5rem; }
      .ds-spec { margin-bottom: 2rem; }
      .ds-spec-nome { font-size: .95rem; font-weight: 600; margin-bottom: .5rem; }
      .ds-meta { margin-top: .5rem; font-size: .8rem; color: var(--bs-secondary-color); display: flex; gap: .75rem; flex-wrap: wrap; }
      [data-bs-theme=light] .ds-main code { color: #9d174d; }
      .ds-nota { font-size: .8rem; color: var(--bs-secondary-color); }
      .ds-tipo { display: grid; grid-template-columns: 14rem 1fr 14rem; grid-template-rows: auto auto; gap: 0 1.5rem; align-items: center; padding: 1rem 0; border-bottom: 1px solid var(--bs-border-color); }
      .ds-tipo-papel span { display: block; font-size: .8rem; color: var(--bs-secondary-color); }
      .ds-tipo-tamanho { text-align: right; font-family: var(--bs-font-monospace); font-size: .85rem; }
      .ds-tipo > .ds-meta { grid-column: 1 / -1; margin-top: .25rem; }
      .ds-sem-moldura { margin: 0; box-shadow: none; display: inline-block; min-width: 8rem; }
      .ds-cores { display: grid; grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr)); gap: 1rem; }
      .ds-cor { padding: .75rem; border: 1px solid var(--bs-border-color); border-radius: var(--bs-border-radius-lg); background: var(--bs-body-bg); }
      .ds-cor-modo { display: flex; align-items: center; gap: .5rem; padding: .35rem; margin-top: .35rem; background: var(--bs-body-bg); color: var(--bs-body-color); border-radius: var(--bs-border-radius); }
      .ds-swatch { width: 2.25rem; height: 2.25rem; border-radius: var(--bs-border-radius); border: 1px solid var(--bs-border-color); flex: none; }
      .ds-cor-valor { font-size: .8rem; }
      .ds-amostra-ovl { margin: .5rem 0; }
      .ds-fundo { height: 7rem; border-radius: var(--bs-border-radius-lg); min-width: 0; max-width: none; }
      .ds-icones { display: grid; grid-template-columns: repeat(5, 1fr); gap: 1.25rem .75rem; }
      .ds-icone { text-align: center; }
      .ds-icone i { font-size: 1.5rem; display: block; }
      .ds-icone code { font-size: .75rem; }
      .ds-recorte { border: 1px solid var(--bs-border-color); }
      .ds-recorte .app-header { position: static; }
      .ds-sidebar { height: 34rem; display: flex; }
      .ds-sidebar .app-sidebar { position: static; height: 100%; }
      .ds-sidebar .sidebar-wrapper { overflow-y: auto; }
      @media (max-width: 991.98px) { .ds-menu { display: none; } .ds-tipo { grid-template-columns: 1fr; } .ds-tipo-tamanho { text-align: left; } }
    </style>
  </head>"""

nav = """  <body class="bg-body-tertiary">
    <!-- Barra do catálogo: mesma marcação e classes do .app-header do AdminLTE -->
    <nav class="app-header navbar navbar-expand bg-body border-bottom ds-nav">
      <div class="container-fluid">
        <a href="#overview" class="navbar-brand d-flex align-items-center gap-2">
          <img src="./assets/overview/assets/img/AdminLTELogo.png" alt="AdminLTE Logo" class="opacity-75 shadow rounded-circle" style="height: 33px" />
          <span class="fw-light">AdminLTE Design System</span>
        </a>
        <ul class="navbar-nav ms-auto">
          <li class="nav-item"><a class="nav-link" href="#overview" data-view="overview">Overview</a></li>
          <li class="nav-item"><a class="nav-link" href="#components" data-view="components">Components</a></li>
          <li class="nav-item"><a class="nav-link" href="#sdqe" data-view="sdqe">Overview SDQE</a></li>
          <li class="nav-item"><a class="nav-link" href="#estados" data-view="estados">Estados SDQE</a></li>
          <li class="nav-item">
            <button type="button" class="btn btn-link nav-link" id="ds-tema" aria-label="Trocar tema claro ou escuro">
              <i class="bi bi-circle-half" aria-hidden="true"></i>
            </button>
          </li>
        </ul>
      </div>
    </nav>
    <main class="ds-view" id="view-overview">
      <iframe src="./assets/overview/index.html" title="Overview"></iframe>
    </main>
    <main class="ds-view" id="view-components">
      <nav class="ds-menu" aria-label="Grupos de componentes"><ul>""" + menu + """</ul></nav>
      <div class="ds-main">""" + corpo + """</div>
    </main>
    <main class="ds-view" id="view-sdqe">
      <iframe src="./assets/sdqe/index.html" title="Overview SDQE (proposta, dados simulados)"></iframe>
    </main>
    <main class="ds-view" id="view-estados">
      <iframe src="./assets/sdqe/estados.html" title="Estados SDQE (proposta, dados simulados)"></iframe>
    </main>
"""

roteador = """    <script>
      (() => {
        const views = { overview: 'view-overview', components: 'view-components', sdqe: 'view-sdqe', estados: 'view-estados' };
        const enabled = (name) =>
          !document.querySelector(`[data-view="${name}"]`).hasAttribute('aria-disabled');
        const show = () => {
          let name = location.hash.replace('#', '') || 'overview';
          if (name.startsWith('g-')) name = 'components';
          if (!views[name] || !enabled(name)) name = 'overview';
          for (const [key, id] of Object.entries(views)) {
            document.getElementById(id).classList.toggle('active', key === name);
            document.querySelector(`[data-view="${key}"]`).classList.toggle('active', key === name);
          }
        };
        window.addEventListener('hashchange', show);
        show();
        // Menu dos grupos: rola dentro da área principal sem trocar o hash da aba
        for (const a of document.querySelectorAll('.ds-menu a')) {
          a.addEventListener('click', (e) => {
            e.preventDefault();
            document.getElementById(`g-${a.dataset.grupo}`).scrollIntoView({ block: 'start' });
            document.querySelectorAll('.ds-menu a').forEach((x) => x.classList.toggle('active', x === a));
          });
        }
        // Tema: alterna claro/escuro, guarda como o AdminLTE (lte-theme) e recarrega as abas em iframe
        document.getElementById('ds-tema').addEventListener('click', () => {
          const root = document.documentElement;
          const novo = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
          try { localStorage.setItem('lte-theme', novo); } catch {}
          root.setAttribute('data-bs-theme', novo);
          document.querySelectorAll('.ds-view iframe').forEach((f) => f.contentWindow?.location.reload());
        });
      })();
    </script>
    <script src="https://cdn.jsdelivr.net/npm/@popperjs/core@2.11.8/dist/umd/popper.min.js" crossorigin="anonymous"></script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.9/dist/js/bootstrap.min.js" crossorigin="anonymous"></script>
    <script src="./assets/overview/js/adminlte.js"></script>
"""

fim = "\n  </body>\n</html>\n"
(DS / "design-system.html").write_text(head + "\n" + nav + roteador + scripts_graficos + fim)
print("ok", len(head + nav + roteador + scripts_graficos))
