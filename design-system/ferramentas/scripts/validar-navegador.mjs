// Abre o catálogo e o Overview SDQE no Chromium por file://, sem servidor, e confere:
//  1. nenhum erro de console nem violação de CSP;
//  2. o Overview SDQE não faz nenhuma requisição fora de file:// (sem CDN);
//  3. todo data-campo mostra exatamente o valor do JSON Pointer no documento simulado e todo
//     data-estado bate com o campo indicado em data-estado-de (nada inventado, nada recalculado);
//  4. axe-core sem violações WCAG 2.1 A/AA, nos temas claro e escuro;
//  5. screenshots nos temas claro e escuro.
//
// O catálogo do AdminLTE usa o CDN como o original. Quando a rede bloqueia o cdn.jsdelivr.net
// (caso do ambiente de nuvem), passe CDN_LOCAL=<pasta> com os pacotes do npm nas mesmas versões
// (<pacote>@<versão>/package/...) e as requisições ao CDN são respondidas com esses arquivos.
//
// Uso: node scripts/validar-navegador.mjs <pasta-de-screenshots>
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const here = dirname(fileURLToPath(import.meta.url));
const ds = join(here, "..", "..", "adminlte-design-system");
const shots = process.argv[2] ?? join(here, "..", "capturas");
mkdirSync(shots, { recursive: true });
const doc = JSON.parse(readFileSync(join(ds, "assets", "sdqe", "dados", "indicators.v1.simulado.json"), "utf8"));
const axeSource = readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
const cdnLocal = process.env.CDN_LOCAL;
const falhas = [];
const relatorio = [];

const pointer = (obj, ptr) =>
  ptr.split("/").slice(1).reduce((o, k) => (o == null ? undefined : o[k.replace(/~1/g, "/").replace(/~0/g, "~")]), obj);

async function rotearCdn(context) {
  if (!cdnLocal) return;
  await context.route("https://cdn.jsdelivr.net/npm/**", (route) => {
    const u = route.request().url().replace("https://cdn.jsdelivr.net/npm/", "").split("?")[0];
    const m = u.match(/^((?:@[^/]+\/)?[^/@]+@[^/]+)\/(.*)$/);
    const file = m && join(cdnLocal, m[1], "package", m[2]);
    if (file && existsSync(file)) return route.fulfill({ path: file });
    return route.fulfill({ status: 404, body: "" });
  });
}

async function abrir(browser, alvo, tema, { csp = true, viewport = { width: 1440, height: 900 } } = {}) {
  const context = await browser.newContext({ viewport, deviceScaleFactor: 2, colorScheme: tema, bypassCSP: !csp });
  await rotearCdn(context);
  const page = await context.newPage();
  const erros = [];
  const externas = [];
  page.on("console", (m) => (m.type() === "error" || m.type() === "warning") && erros.push(`${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => erros.push(`pageerror: ${e.message}`));
  page.on("request", (r) => !r.url().startsWith("file://") && !r.url().startsWith("data:") && externas.push(r.url()));
  await page.goto(pathToFileURL(join(ds, alvo.arquivo)).href + (alvo.hash ?? ""), { waitUntil: "load" });
  await page.waitForTimeout(600);
  return { context, page, erros, externas };
}

async function conferirCampos(page) {
  const lidos = await page.$$eval("[data-campo], [data-estado-de]", (els) =>
    els.map((e) => ({ campo: e.dataset.campo, texto: e.textContent.trim(), estadoDe: e.dataset.estadoDe, estado: e.dataset.estado })),
  );
  let campos = 0;
  for (const l of lidos) {
    if (l.campo) {
      campos++;
      const v = pointer(doc, l.campo);
      if (v === undefined) falhas.push(`campo inexistente no documento: ${l.campo}`);
      else if (String(v) !== l.texto) falhas.push(`${l.campo}: página mostra "${l.texto}", documento tem "${v}"`);
    }
    if (l.estadoDe) {
      const v = pointer(doc, l.estadoDe);
      if (v === undefined) falhas.push(`estado inexistente no documento: ${l.estadoDe}`);
      else if (String(v) !== l.estado) falhas.push(`${l.estadoDe}: página usa "${l.estado}", documento tem "${v}"`);
    }
  }
  return { campos, estados: lidos.filter((l) => l.estadoDe).length };
}

async function axe(page, nome) {
  await page.addScriptTag({ content: axeSource });
  const r = await page.evaluate(async () =>
    window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] } }),
  );
  for (const v of r.violations)
    falhas.push(`axe ${nome}: ${v.id} (${v.impact}) em ${v.nodes.length} nó(s): ${v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join(" | ")}`);
  return r.violations.length;
}

const browser = await chromium.launch();
for (const tema of ["light", "dark"]) {
  // Overview SDQE: CSP ativa, sem rede, campos conferidos, axe
  const sdqe = await abrir(browser, { arquivo: "assets/sdqe/index.html" }, tema);
  const tamanhos = await conferirCampos(sdqe.page);
  const temaAplicado = await sdqe.page.evaluate(() => document.documentElement.dataset.bsTheme);
  const graficos = await sdqe.page.$$eval("canvas", (cs) => cs.filter((c) => c.width > 0).length);
  await sdqe.page.screenshot({ path: join(shots, `overview-sdqe-${tema}.png`), fullPage: true });
  if (sdqe.erros.length) falhas.push(...sdqe.erros.map((e) => `overview SDQE (${tema}) ${e}`));
  if (sdqe.externas.length) falhas.push(`overview SDQE (${tema}) fez requisições externas: ${sdqe.externas.join(", ")}`);
  if (temaAplicado !== tema) falhas.push(`overview SDQE: tema esperado ${tema}, aplicado ${temaAplicado}`);
  await sdqe.context.close();
  const semCsp = await abrir(browser, { arquivo: "assets/sdqe/index.html" }, tema, { csp: false });
  const axeOverview = await axe(semCsp.page, `overview SDQE (${tema})`);
  await semCsp.context.close();
  // Página de estados: CSP ativa, sem rede, axe
  const est = await abrir(browser, { arquivo: "assets/sdqe/estados.html" }, tema);
  await est.page.screenshot({ path: join(shots, `estados-sdqe-${tema}.png`), fullPage: true });
  if (est.erros.length) falhas.push(...est.erros.map((e) => `estados SDQE (${tema}) ${e}`));
  if (est.externas.length) falhas.push(`estados SDQE (${tema}) fez requisições externas: ${est.externas.join(", ")}`);
  await est.context.close();
  const est2 = await abrir(browser, { arquivo: "assets/sdqe/estados.html" }, tema, { csp: false });
  const axeEstados = await axe(est2.page, `estados SDQE (${tema})`);
  await est2.context.close();
  relatorio.push(`estados SDQE ${tema}: axe ${axeEstados} violação(ões), requisições externas ${est.externas.length}`);
  // Celular, só screenshot
  const cel = await abrir(browser, { arquivo: "assets/sdqe/index.html" }, tema, { viewport: { width: 390, height: 844 } });
  await cel.page.screenshot({ path: join(shots, `overview-sdqe-celular-${tema}.png`), fullPage: true });
  await cel.context.close();
  relatorio.push(`overview SDQE ${tema}: ${tamanhos.campos} campos e ${tamanhos.estados} estados conferidos, ${graficos} gráficos, axe ${axeOverview} violação(ões), requisições externas ${sdqe.externas.length}`);

  // Catálogo: cada aba
  for (const aba of ["overview", "components", "sdqe", "estados"]) {
    const cat = await abrir(browser, { arquivo: "design-system.html", hash: `#${aba}` }, tema);
    const ativa = await cat.page.evaluate(() => document.querySelector(".ds-view.active")?.id);
    await cat.page.screenshot({ path: join(shots, `catalogo-${aba}-${tema}.png`) });
    if (ativa !== `view-${aba}`) falhas.push(`catálogo: aba ${aba} não abriu (ativa: ${ativa})`);
    const erros = cat.erros.filter((e) => !/Failed to load resource/.test(e) || !cdnLocal);
    if (erros.length) falhas.push(...erros.map((e) => `catálogo #${aba} (${tema}) ${e}`));
    relatorio.push(`catálogo #${aba} ${tema}: aba ativa ${ativa}, ${cat.erros.length} mensagem(ns) de console`);
    if (aba === "components") {
      // A aba rola por dentro; para a captura inteira, solta a rolagem interna
      await cat.page.addStyleTag({ content: "html,body{height:auto!important} #view-components.active{overflow:visible!important} .ds-main{overflow:visible!important} .ds-menu{align-self:flex-start}" });
      await cat.page.waitForTimeout(400);
      await cat.page.screenshot({ path: join(shots, `catalogo-components-inteiro-${tema}.png`), fullPage: true });
      const axeComp = await (async () => {
        await cat.context.close();
        const c2 = await abrir(browser, { arquivo: "design-system.html", hash: "#components" }, tema, { csp: false });
        const n = await axe(c2.page, `components (${tema})`);
        await c2.context.close();
        return n;
      })();
      relatorio.push(`components ${tema}: axe ${axeComp} violação(ões)`);
      continue;
    }
    await cat.context.close();
  }
  // Overview do AdminLTE (página copiada) inteira
  const lte = await abrir(browser, { arquivo: "assets/overview/index.html" }, tema);
  await lte.page.screenshot({ path: join(shots, `overview-adminlte-${tema}.png`), fullPage: true });
  relatorio.push(`overview AdminLTE ${tema}: ${lte.erros.length} mensagem(ns) de console`);
  await lte.context.close();
}
await browser.close();

const saida = [...relatorio, "", falhas.length ? `FALHAS (${falhas.length}):` : "sem falhas", ...falhas].join("\n");
writeFileSync(join(shots, "validacao-navegador.txt"), saida + "\n");
console.log(saida);
process.exit(falhas.length ? 1 : 0);
