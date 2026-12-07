// M4.4 Specification Mutation Report no navegador: navegação, painel, acessibilidade, offline, CSP, XSS,
// texto longo, volume (CA-040) e referências visuais (CA-038). O @compat está em compat.spec.ts.
import { existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { abrir, axe, divergencias, graficosRelatorio, pronto, tema, url } from "./apoio";
import { VOLUME } from "./preparar";

const R = "#/mutacao-spec";
const SAIDA = join(process.cwd(), ".tmp", "visual");
const XSS = "<img src=x onerror=alert(1)>";
const linhas = "#tabela-mutantes-spec tbody tr[data-item]";

test("CA-031 e CA-032: do Overview ao relatório, filtro por seleção e painel com Esc", async ({ page }) => {
  const r = await abrir(page, "demo-python-1.1");
  await page.locator('[data-atalho="specification_mutation_score"] .small-box-footer').click();
  await expect(page).toHaveURL(/#\/mutacao-spec\?estado=Survived$/);
  await expect(page.locator('[data-bloco="mutantes"] [data-texto-vazio]')).toHaveText("Nenhum item corresponde aos filtros.");
  await expect(page.locator('#navigation a[data-rota="mutacao-spec"]')).toHaveAttribute("aria-current", "page");
  await page.locator("#relatorio-mutacao-spec a[data-limpar]").first().click();
  await expect(page.locator(linhas)).toHaveCount(10);
  await page.selectOption("#filtro-estado-sm", "Não medido");
  await expect(page.locator(linhas)).toHaveCount(1);
  const botao = page.locator("#tabela-mutantes-spec [data-painel-de]").first();
  await botao.click();
  await expect(page.locator("#painel-fechar")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator("#painel-lateral")).toHaveCount(0);
  await expect(botao).toBeFocused();
  expect(await divergencias(page)).toEqual([]);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
});

test("CA-035: sem rede, o relatório abre com o gráfico e nada sai de file://", async ({ browser }) => {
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
  await expect(page.locator("#tabela-mutantes-spec")).toBeVisible();
  await expect.poll(() => graficosRelatorio(page)).toBe(1);
  expect(externas).toEqual([]);
  await contexto.close();
});

test("CA-036: XSS literal, sem erro de console nem violação de CSP", async ({ page }) => {
  const r = await abrir(page, "m-xss", R);
  await expect(page.locator(`${linhas} [data-coluna="alteracao"]`).first()).toContainText(XSS);
  await page.locator("#tabela-mutantes-spec [data-painel-de]").first().click();
  await expect(page.locator("#painel-lateral")).toBeVisible();
  expect(await page.locator("#conteudo img, #painel-lateral img").count()).toBe(0);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
  expect(r.externas).toEqual([]);
});

test("CA-037: texto mutado de 2.000 caracteres não alarga a página", async ({ page }) => {
  await abrir(page, "m-texto-longo", R);
  const l = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, janela: window.innerWidth }));
  expect(l.doc).toBeLessThanOrEqual(l.janela);
});

test("CA-040: documento de volume (escala 1) e tempo até a primeira tabela", async ({ page }) => {
  test.skip(!existsSync(VOLUME), "rode scripts/volume_indicadores.py --saida frontend/.tmp/volume/indicators-escala-1.json");
  test.setTimeout(120_000);
  const t0 = Date.now();
  const r = await abrir(page, "volume", R);
  await page.locator("#tabela-mutantes-spec").waitFor();
  const ms = Date.now() - t0;
  const n = await page.locator(linhas).count();
  console.log(`VOLUME mutacao-spec: ${ms} ms até a primeira tabela, ${n} mutantes`);
  expect(r.erros).toEqual([]);
});

test.describe("acessibilidade do relatório (CA-034)", () => {
  test.use({ bypassCSP: true }); // só para injetar o axe-core
  for (const nome of ["simulado", "demo-python-1.1", "revisao-m1-1.1", "m-estados-mutacao"]) {
    for (const t of ["light", "dark"] as const) {
      test(`${nome} (${t}) com e sem painel`, async ({ page }) => {
        await abrir(page, nome, R);
        if (t === "dark") await tema(page, "dark");
        expect(await axe(page)).toEqual([]);
        const b = page.locator("#tabela-mutantes-spec [data-painel-de]").first();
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
    test(`CA-038: mutação da spec ${nome} batem com a referência (${t})`, async ({ page }) => {
      await abrir(page, nome, R);
      if (t === "dark") await tema(page, "dark");
      await page.mouse.move(0, 0);
      await pronto(page);
      await expect(page.locator('[data-secao="specification_mutation_score"]')).toHaveScreenshot(`mutacao-spec-${nome}-${t}.png`);
    });
  }
}

test("capturas da mutação da spec para a entrega", async ({ browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  for (const [nome, hash, arq] of [
    ["demo-python-1.1", R, "mutacao-spec-demo-python"],
    ["m-estados-mutacao", R, "mutacao-spec-estados"],
  ] as const) {
    for (const t of ["light", "dark"] as const) {
      const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, colorScheme: t });
      const page = await ctx.newPage();
      await abrir(page, nome, hash);
      await pronto(page);
      await page.screenshot({ path: join(SAIDA, `${arq}-${t === "light" ? "claro" : "escuro"}.png`), fullPage: true });
      await ctx.close();
    }
  }
});
