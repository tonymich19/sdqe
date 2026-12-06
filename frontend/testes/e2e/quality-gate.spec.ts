// M4.6 Quality Gate Report no navegador: navegação a partir do Overview, filtro, painel de
// evidência, acessibilidade, offline, CSP, XSS, texto longo e referências visuais (CA-037).
// O @compat (CA-038) está em compat.spec.ts.
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { abrir, axe, divergencias, pronto, tema, url } from "./apoio";

const R = "#/quality-gate";
const SAIDA = join(process.cwd(), ".tmp", "visual");
const XSS = "<img src=x onerror=alert(1)>";

test("CA-032, CA-010, CA-017: do Overview ao gate, filtro por motivo e evidência com Esc", async ({ page }) => {
  const r = await abrir(page, "demo-python-1.1");
  await page.locator('#gate a[href="#/quality-gate"]').click();
  await expect(page).toHaveURL(/#\/quality-gate$/);
  await expect(page.locator("#titulo-pagina")).toHaveText("Quality Gate Report");
  await expect(page.locator("#navigation a.active")).toHaveAttribute("data-rota", "quality-gate");
  await expect(page.locator("#tabela-motivos-gate tbody tr[data-motivo]")).toHaveCount(2);
  await page.selectOption("#filtro-motivo-qg", "criterio_sem_teste");
  await expect(page).toHaveURL(/motivo=criterio_sem_teste/);
  await expect(page.locator("#tabela-motivos-gate tbody tr[data-motivo]")).toHaveCount(1);
  const botao = page.locator('[data-resumo="quality_gate"] [data-painel-de]');
  await botao.click();
  await expect(page.locator("#painel-fechar")).toBeFocused();
  await expect(page.locator("#painel-lateral")).toContainText("/quality_gate");
  await page.keyboard.press("Escape");
  await expect(page.locator("#painel-lateral")).toHaveCount(0);
  await expect(botao).toBeFocused();
  await page.locator('#tabela-motivos-gate [data-painel-de]').first().click();
  await expect(page.locator("#painel-lateral")).toContainText("/quality_gate/reasons/1");
  expect(await divergencias(page)).toEqual([]);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
});

test("CA-034: sem rede, nada sai de file://", async ({ browser }) => {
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
  await expect(page.locator("#tabela-motivos-gate")).toBeVisible();
  expect(externas).toEqual([]);
  await contexto.close();
});

test("CA-035: XSS literal no item, na nota do risco e na busca, sem erro nem violação de CSP", async ({ page }) => {
  const r = await abrir(page, "g-xss", `${R}?busca=${encodeURIComponent(XSS)}`);
  await expect(page.locator("[data-nota-risco]")).toHaveText(XSS);
  await expect(page.locator('#tabela-motivos-gate [data-coluna="itens"]').first()).toContainText(XSS);
  await expect(page.locator('[data-filtro="busca"]')).toHaveValue(XSS);
  expect(await page.locator("#conteudo img").count()).toBe(0);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
  expect(r.externas).toEqual([]);
});

test("CA-036: item de 2.000 caracteres não alarga a página", async ({ page }) => {
  await abrir(page, "g-texto-longo", R);
  const l = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, janela: window.innerWidth }));
  expect(l.doc).toBeLessThanOrEqual(l.janela);
});

test.describe("acessibilidade do relatório (CA-033)", () => {
  test.use({ bypassCSP: true }); // só para injetar o axe-core
  for (const nome of ["simulado", "demo-python-1.1", "revisao-m1-1.1", "g-excecoes", "g-risco"]) {
    for (const t of ["light", "dark"] as const) {
      test(`${nome} (${t}) com e sem painel`, async ({ page }) => {
        await abrir(page, nome, R);
        if (t === "dark") await tema(page, "dark");
        expect(await axe(page)).toEqual([]);
        const b = page.locator('[data-resumo="quality_gate"] [data-painel-de]');
        if (await b.count()) {
          await b.click();
          await expect(page.locator("#painel-lateral")).toBeVisible();
          expect(await axe(page)).toEqual([]);
        }
      });
    }
  }
});

for (const nome of ["demo-python-1.1", "g-risco"]) {
  for (const t of ["light", "dark"] as const) {
    test(`CA-037: quality gate ${nome} batem com a referência (${t})`, async ({ page }) => {
      await abrir(page, nome, R);
      if (t === "dark") await tema(page, "dark");
      await page.mouse.move(0, 0);
      await pronto(page);
      await expect(page.locator('[data-secao="quality_gate"]')).toHaveScreenshot(`quality-gate-${nome}-${t}.png`);
    });
  }
}

test("capturas do quality gate para a entrega", async ({ browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  for (const [nome, arq] of [
    ["demo-python-1.1", "quality-gate-demo-python"],
    ["g-risco", "quality-gate-risco"],
    ["g-excecoes", "quality-gate-excecoes"],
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
