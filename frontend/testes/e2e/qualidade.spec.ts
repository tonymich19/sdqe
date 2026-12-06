// M4.1 Quality Report no navegador: navegação, painel lateral, acessibilidade, offline, CSP, XSS,
// texto longo, volume (CA-078), referências visuais (CA-075) e roteiro @compat (CA-076).
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { abrir, axe, divergencias, tema, url } from "./apoio";
import { VOLUME } from "./preparar";

const Q = "#/qualidade";
const SAIDA = join(process.cwd(), ".tmp", "visual");

async function graficosQualidade(page: Page): Promise<number> {
  return page.evaluate(() => {
    const C = (window as unknown as { Chart: { getChart(c: HTMLCanvasElement): unknown } }).Chart;
    return Array.from(document.querySelectorAll<HTMLCanvasElement>("canvas[data-grafico-relatorio]")).filter((c) => C.getChart(c) && c.width > 0).length;
  });
}

async function pronto(page: Page) {
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(200);
}

test("CA-065 a CA-068 e CA-070: do Overview ao Quality Report e de volta", async ({ page }) => {
  const r = await abrir(page, "demo-python-1.1");
  await page.locator('[data-atalho="specification_quality"] .small-box-footer').click();
  await expect(page).toHaveURL(/#\/qualidade\?indicador=specification_quality&tipo=alerta$/);
  await expect(page.locator("[data-secao]")).toHaveCount(1);
  await expect(page.locator('#navigation a[data-rota="qualidade"]')).toHaveAttribute("aria-current", "page");
  await expect(page).toHaveTitle("Quality Report · SDQE");
  await page.goBack();
  await page.locator('[data-atalho="code_mutation_score"] .small-box-footer').click();
  await expect(page.locator("#tabela-mutantes tbody tr")).toHaveCount(2);
  await page.goBack();
  await page.locator('[data-indicador="specification_compliance"] a:has-text("Abrir relatório")').click();
  await expect(page.locator("[data-secao]")).toHaveAttribute("data-secao", "specification_compliance");
  expect(await divergencias(page)).toEqual([]);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
});

test("CA-056 e CA-062: filtro por seleção, painel com Esc e foco de volta", async ({ page }) => {
  const r = await abrir(page, "simulado", Q);
  await page.selectOption("#filtro-estado-sc", "falha_em_investigacao");
  await expect(page).toHaveURL(/estado=falha_em_investigacao/);
  await expect(page.locator("#tabela-criterios tbody tr")).toHaveCount(1);
  const botao = page.locator('#tabela-criterios tr[data-item="CA-004"] [data-painel-de]');
  await botao.click();
  await expect(page.locator("#painel-lateral")).toBeVisible();
  await expect(page.locator("#painel-fechar")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.locator("#painel-lateral :focus")).toHaveCount(1);
  await page.keyboard.press("Escape");
  await expect(page.locator("#painel-lateral")).toHaveCount(0);
  await expect(botao).toBeFocused();
  await botao.click();
  await page.locator("#painel-fundo").click({ position: { x: 10, y: 10 } });
  await expect(page.locator("#painel-lateral")).toHaveCount(0);
  expect(r.erros).toEqual([]);
});

test("CA-063: item no hash abre o painel", async ({ page }) => {
  await abrir(page, "demo-python-1.1", `${Q}?indicador=specification_compliance&item=CA-004`);
  await expect(page.locator("#painel-titulo")).toHaveText("Detalhe de CA-004");
});

test("CA-072: sem rede, o relatório abre com os gráficos e nada sai de file://", async ({ browser }) => {
  const contexto = await browser.newContext({ offline: true });
  const externas: string[] = [];
  await contexto.route("**/*", (rota) => {
    const u = rota.request().url();
    if (u.startsWith("file://") || u.startsWith("data:")) return rota.continue();
    externas.push(u);
    return rota.abort();
  });
  const page = await contexto.newPage();
  await page.goto(url("demo-python-1.1", Q));
  await expect(page.locator("[data-secao]")).toHaveCount(3);
  await expect.poll(() => graficosQualidade(page)).toBe(2);
  expect(externas).toEqual([]);
  await contexto.close();
});

test("CA-073 e CA-074: XSS literal, sem erro de console nem violação de CSP", async ({ page }) => {
  const r = await abrir(page, "q-xss", Q);
  await page.locator('tr[data-item="CA-001"] [data-painel-de]').click();
  await expect(page.locator("#painel-lateral pre").first()).toHaveText("<img src=x onerror=alert(1)>");
  await expect(page.locator('tr[data-item="AL-001"] [data-coluna="mensagem"]')).toHaveText("<img src=x onerror=alert(1)>");
  expect(await page.locator("#conteudo img, #painel-lateral img").count()).toBe(0);
  const r2 = await abrir(page, "xss", Q);
  for (const x of [r, r2]) {
    expect(x.erros).toEqual([]);
    expect(x.csp).toEqual([]);
    expect(x.externas).toEqual([]);
  }
  expect(await page.evaluate(() => (window as unknown as { __xss?: number }).__xss)).toBeUndefined();
});

test("CA-077: mensagem de 2.000 caracteres não alarga a página", async ({ page }) => {
  await abrir(page, "q-mensagem-longa", `${Q}?indicador=specification_quality`);
  const larguras = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, janela: window.innerWidth }));
  expect(larguras.doc).toBeLessThanOrEqual(larguras.janela);
});

test("CA-078: documento de volume (escala 1) abre a seção pedida e registra o tempo", async ({ page }) => {
  test.skip(!existsSync(VOLUME), "rode scripts/volume_indicadores.py --saida frontend/.tmp/volume/indicators-escala-1.json");
  test.setTimeout(120_000);
  for (const ind of ["specification_quality", "specification_compliance", "code_mutation_score"]) {
    const t0 = Date.now();
    const r = await abrir(page, "volume", `${Q}?indicador=${ind}`);
    await page.locator(`[data-secao="${ind}"] table`).first().waitFor();
    const ms = Date.now() - t0;
    const linhas = await page.locator(`[data-secao="${ind}"] tbody tr`).count();
    console.log(`VOLUME ${ind}: ${ms} ms até a primeira tabela, ${linhas} linhas`);
    expect(r.erros).toEqual([]);
  }
});

test.describe("acessibilidade do Quality Report (CA-071)", () => {
  test.use({ bypassCSP: true }); // só para injetar o axe-core
  for (const nome of ["simulado", "demo-python-1.1", "revisao-m1-1.1"]) {
    for (const t of ["light", "dark"] as const) {
      test(`${nome} (${t}) com e sem painel`, async ({ page }) => {
        await abrir(page, nome, Q);
        if (t === "dark") await tema(page, "dark");
        expect(await axe(page)).toEqual([]);
        await page.locator("[data-painel-de]").first().click();
        await expect(page.locator("#painel-lateral")).toBeVisible();
        expect(await axe(page)).toEqual([]);
      });
    }
  }
});

for (const nome of ["demo-python-1.1", "revisao-m1-1.1"]) {
  for (const t of ["light", "dark"] as const) {
    test(`CA-075: Quality Report ${nome} batem com a referência (${t})`, async ({ page }) => {
      await abrir(page, nome, Q);
      if (t === "dark") await tema(page, "dark");
      await page.mouse.move(0, 0);
      await pronto(page);
      for (const s of ["specification_quality", "specification_compliance", "code_mutation_score"]) {
        await expect(page.locator(`[data-secao="${s}"]`)).toHaveScreenshot(`qualidade-${nome}-${s}-${t}.png`);
      }
    });
  }
}

test("capturas do Quality Report para a entrega", async ({ browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  for (const [nome, hash] of [
    ["demo-python-1.1", Q],
    ["revisao-m1-1.1", Q],
    ["simulado", Q],
    ["demo-python-1.1", `${Q}?indicador=specification_compliance&item=CA-001`],
  ] as const) {
    for (const t of ["light", "dark"] as const) {
      const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, colorScheme: t });
      const page = await ctx.newPage();
      await abrir(page, nome, hash);
      await pronto(page);
      const sufixo = hash.includes("item=") ? "-painel" : "";
      await page.screenshot({ path: join(SAIDA, `qualidade-${nome}${sufixo}-${t === "light" ? "claro" : "escuro"}.png`), fullPage: !sufixo });
      await ctx.close();
    }
  }
  writeFileSync(join(SAIDA, "qualidade-ok.txt"), "ok\n");
});
