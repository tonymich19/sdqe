// M4.5 Change Impact Report no navegador: painel de evidência, acessibilidade, offline, CSP, XSS,
// texto longo e referências visuais (CA-030). O @compat está em compat.spec.ts.
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { abrir, axe, divergencias, pronto, tema, url } from "./apoio";

const R = "#/impacto";
const SAIDA = join(process.cwd(), ".tmp", "visual");
const XSS = "<img src=x onerror=alert(1)>";

test("CA-010 e CA-024: barra lateral, filtro por seleção e evidência com Esc", async ({ page }) => {
  const r = await abrir(page, "i-mudancas", R);
  await expect(page.locator('#navigation a[data-rota="impacto"]')).toHaveAttribute("aria-current", "page");
  await expect(page.locator("#tabela-criterios-impacto tbody tr[data-item]")).toHaveCount(3);
  await page.selectOption("#filtro-mudanca-ci", "removido");
  await expect(page).toHaveURL(/mudanca=removido/);
  await expect(page.locator("#tabela-criterios-impacto tbody tr[data-item]")).toHaveCount(1);
  const botao = page.locator('[data-bloco="resumo-impacto"] [data-painel-de]');
  await botao.click();
  await expect(page.locator("#painel-fechar")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator("#painel-lateral")).toHaveCount(0);
  await expect(botao).toBeFocused();
  expect(await divergencias(page)).toEqual([]);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
});

test("CA-027: sem rede, nada sai de file://", async ({ browser }) => {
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
  await expect(page.locator("#tabela-criterios-impacto")).toBeVisible();
  expect(externas).toEqual([]);
  await contexto.close();
});

test("CA-028: XSS literal, sem erro de console nem violação de CSP", async ({ page }) => {
  const r = await abrir(page, "i-xss", R);
  await expect(page.locator('#tabela-criterios-impacto [data-coluna="depois"]').first()).toHaveText(XSS);
  expect(await page.locator("#conteudo img").count()).toBe(0);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
  expect(r.externas).toEqual([]);
});

test("CA-029: texto de 2.000 caracteres não alarga a página", async ({ page }) => {
  await abrir(page, "i-texto-longo", R);
  const l = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, janela: window.innerWidth }));
  expect(l.doc).toBeLessThanOrEqual(l.janela);
});

test.describe("acessibilidade do relatório (CA-026)", () => {
  test.use({ bypassCSP: true }); // só para injetar o axe-core
  for (const nome of ["simulado", "demo-python-1.1", "revisao-m1-1.1", "i-mudancas"]) {
    for (const t of ["light", "dark"] as const) {
      test(`${nome} (${t}) com e sem painel`, async ({ page }) => {
        await abrir(page, nome, R);
        if (t === "dark") await tema(page, "dark");
        expect(await axe(page)).toEqual([]);
        const b = page.locator('[data-bloco="resumo-impacto"] [data-painel-de]');
        if (await b.count()) {
          await b.click();
          await expect(page.locator("#painel-lateral")).toBeVisible();
          expect(await axe(page)).toEqual([]);
        }
      });
    }
  }
});

for (const nome of ["demo-python-1.1", "i-mudancas"]) {
  for (const t of ["light", "dark"] as const) {
    test(`CA-030: impacto ${nome} batem com a referência (${t})`, async ({ page }) => {
      await abrir(page, nome, R);
      if (t === "dark") await tema(page, "dark");
      await page.mouse.move(0, 0);
      await pronto(page);
      await expect(page.locator('[data-secao="change_impact"]')).toHaveScreenshot(`impacto-${nome}-${t}.png`);
    });
  }
}

test("capturas do impacto para a entrega", async ({ browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  for (const [nome, arq] of [
    ["demo-python-1.1", "impacto-demo-python"],
    ["i-mudancas", "impacto-mudancas"],
  ] as const) {
    for (const t of ["light", "dark"] as const) {
      const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, colorScheme: t });
      const page = await ctx.newPage();
      await abrir(page, nome, R);
      await pronto(page);
      await page.screenshot({ path: join(SAIDA, `${arq}-${t === "light" ? "claro" : "escuro"}.png`), fullPage: true });
      await ctx.close();
    }
  }
});
