// M4.2 Traceability Matrix no navegador: navegação, painel, acessibilidade, offline, CSP, XSS,
// texto longo, volume (CA-046) e referências visuais (CA-044). O @compat está em compat.spec.ts.
import { existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { abrir, axe, divergencias, graficosRelatorio, pronto, tema, url } from "./apoio";
import { VOLUME } from "./preparar";

const R = "#/rastreabilidade";
const SAIDA = join(process.cwd(), ".tmp", "visual");
const XSS = "<img src=x onerror=alert(1)>";

test("CA-037 e CA-038: do Overview à matriz, filtro por seleção e painel com Esc", async ({ page }) => {
  const r = await abrir(page, "simulado");
  await page.locator('[data-atalho="requirement_coverage"] .small-box-footer').click();
  await expect(page).toHaveURL(/#\/rastreabilidade\?estado=sem_teste$/);
  await expect(page.locator("#tabela-matriz tbody tr[data-item]")).toHaveCount(1);
  await expect(page.locator('#navigation a[data-rota="rastreabilidade"]')).toHaveAttribute("aria-current", "page");
  await page.locator("#relatorio-rastreabilidade a[data-limpar]").first().click();
  await expect(page.locator("#tabela-matriz tbody tr[data-item]")).toHaveCount(6);
  await page.selectOption("#filtro-relacao-rc", "confirmada");
  await expect(page).toHaveURL(/relacao=confirmada/);
  await expect(page.locator("#tabela-matriz tbody tr[data-item]")).toHaveCount(2);
  const botao = page.locator('#tabela-matriz tr[data-item="CA-001"] [data-painel-de]');
  await botao.click();
  await expect(page.locator("#painel-fechar")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator("#painel-lateral")).toHaveCount(0);
  await expect(botao).toBeFocused();
  expect(await divergencias(page)).toEqual([]);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
});

test("CA-041: sem rede, a matriz abre com o gráfico e nada sai de file://", async ({ browser }) => {
  const contexto = await browser.newContext({ offline: true });
  const externas: string[] = [];
  await contexto.route("**/*", (rota) => {
    const u = rota.request().url();
    if (u.startsWith("file://") || u.startsWith("data:")) return rota.continue();
    externas.push(u);
    return rota.abort();
  });
  const page = await contexto.newPage();
  await page.goto(url("demo-python-1.1", R));
  await expect(page.locator("#tabela-matriz")).toBeVisible();
  await expect.poll(() => graficosRelatorio(page)).toBe(1);
  expect(externas).toEqual([]);
  await contexto.close();
});

test("CA-042: XSS literal, sem erro de console nem violação de CSP", async ({ page }) => {
  const r = await abrir(page, "r-xss", R);
  await expect(page.locator('#tabela-matriz tr[data-item="CA-001"] [data-coluna="texto"]')).toHaveText(XSS);
  await page.locator('#tabela-matriz tr[data-item="CA-001"] [data-painel-de]').click();
  await expect(page.locator("#painel-lateral")).toBeVisible();
  expect(await page.locator("#conteudo img, #painel-lateral img").count()).toBe(0);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
  expect(r.externas).toEqual([]);
});

test("CA-043: texto de 2.000 caracteres não alarga a página", async ({ page }) => {
  await abrir(page, "r-texto-longo", R);
  const l = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, janela: window.innerWidth }));
  expect(l.doc).toBeLessThanOrEqual(l.janela);
});

test("CA-046: documento de volume (escala 1) e tempo até a primeira tabela", async ({ page }) => {
  test.skip(!existsSync(VOLUME), "rode scripts/volume_indicadores.py --saida frontend/.tmp/volume/indicators-escala-1.json");
  test.setTimeout(120_000);
  const t0 = Date.now();
  const r = await abrir(page, "volume", R);
  await page.locator("#tabela-matriz").waitFor();
  const ms = Date.now() - t0;
  const n = await page.locator("#tabela-matriz tbody tr[data-item]").count();
  console.log(`VOLUME rastreabilidade: ${ms} ms até a primeira tabela, ${n} critérios`);
  expect(r.erros).toEqual([]);
});

test.describe("acessibilidade da matriz (CA-040)", () => {
  test.use({ bypassCSP: true }); // só para injetar o axe-core
  for (const nome of ["simulado", "demo-python-1.1", "revisao-m1-1.1", "r-rastreabilidade-humana"]) {
    for (const t of ["light", "dark"] as const) {
      test(`${nome} (${t}) com e sem painel`, async ({ page }) => {
        await abrir(page, nome, R);
        if (t === "dark") await tema(page, "dark");
        expect(await axe(page)).toEqual([]);
        const b = page.locator("#tabela-matriz [data-painel-de]").first();
        if (await b.count()) {
          await b.click();
          await expect(page.locator("#painel-lateral")).toBeVisible();
          expect(await axe(page)).toEqual([]);
        }
      });
    }
  }
});

for (const nome of ["demo-python-1.1", "simulado"]) {
  for (const t of ["light", "dark"] as const) {
    test(`CA-044: matriz ${nome} batem com a referência (${t})`, async ({ page }) => {
      await abrir(page, nome, R);
      if (t === "dark") await tema(page, "dark");
      await page.mouse.move(0, 0);
      await pronto(page);
      await expect(page.locator('[data-secao="requirement_coverage"]')).toHaveScreenshot(`rastreabilidade-${nome}-${t}.png`);
    });
  }
}

test("capturas da matriz para a entrega", async ({ browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  for (const [nome, hash, arq] of [
    ["demo-python-1.1", R, "rastreabilidade-demo-python-1.1"],
    ["simulado", R, "rastreabilidade-simulado"],
    ["r-rastreabilidade-humana", `${R}?item=CA-002`, "rastreabilidade-painel"],
  ] as const) {
    for (const t of ["light", "dark"] as const) {
      const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, colorScheme: t });
      const page = await ctx.newPage();
      await abrir(page, nome, hash);
      await pronto(page);
      await page.screenshot({ path: join(SAIDA, `${arq}-${t === "light" ? "claro" : "escuro"}.png`), fullPage: !hash.includes("item=") });
      await ctx.close();
    }
  }
});
