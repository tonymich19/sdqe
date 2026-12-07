// M4.3 Test Execution Report no navegador: navegação, painel, acessibilidade, offline, CSP, XSS,
// texto longo, volume (CA-044) e referências visuais (CA-042). O @compat está em compat.spec.ts.
import { existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { abrir, axe, divergencias, graficosRelatorio, pronto, tema, url } from "./apoio";
import { VOLUME } from "./preparar";

const R = "#/execucao";
const SAIDA = join(process.cwd(), ".tmp", "visual");
const XSS = "<img src=x onerror=alert(1)>";
const linhas = "#tabela-testes tbody tr[data-item]";

test("CA-035 e CA-036: do Overview ao relatório, filtro por seleção e painel com Esc", async ({ page }) => {
  const r = await abrir(page, "simulado");
  await page.locator('[data-atalho="test_pass_rate"] .small-box-footer').click();
  await expect(page).toHaveURL(/#\/execucao\?estado=falhou$/);
  await expect(page.locator(linhas)).toHaveCount(2);
  await expect(page.locator('#navigation a[data-rota="execucao"]')).toHaveAttribute("aria-current", "page");
  await page.locator("#relatorio-execucao a[data-limpar]").first().click();
  await expect(page.locator(linhas)).toHaveCount(5);
  await page.selectOption("#filtro-estado-tp", "passou");
  await expect(page).toHaveURL(/estado=passou/);
  await expect(page.locator(linhas)).toHaveCount(3);
  const botao = page.locator("#tabela-testes [data-painel-de]").first();
  await botao.click();
  await expect(page.locator("#painel-fechar")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator("#painel-lateral")).toHaveCount(0);
  await expect(botao).toBeFocused();
  expect(await divergencias(page)).toEqual([]);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
});

test("CA-016 e CA-017 no navegador: origem confirmada e revisões no painel", async ({ page }) => {
  const r = await abrir(page, "e-falha-confirmada", `${R}?estado=falhou`);
  await expect(page.locator(linhas)).toHaveCount(1);
  await expect(page.locator('[data-coluna="origem"]')).toContainText("confirmada por pessoa");
  await page.locator("#tabela-testes [data-painel-de]").click();
  await expect(page.locator('#painel-lateral [data-bloco="falha-revisoes"] [data-bloco="usadas"] [data-entrada]')).toHaveCount(1);
  await expect(page.locator('#painel-lateral [data-bloco="falha-revisoes"] [data-bloco="historico"]')).toContainText("teste_alterado");
  expect(await divergencias(page)).toEqual([]);
  expect(r.erros).toEqual([]);
});

test("CA-039: sem rede, o relatório abre com o gráfico e nada sai de file://", async ({ browser }) => {
  const contexto = await browser.newContext({ offline: true });
  const externas: string[] = [];
  await contexto.route("**/*", (rota) => {
    const u = rota.request().url();
    if (u.startsWith("file://") || u.startsWith("data:")) return rota.continue();
    externas.push(u);
    return rota.abort();
  });
  const page = await contexto.newPage();
  await page.goto(url("simulado", R));
  await expect(page.locator("#tabela-testes")).toBeVisible();
  await expect.poll(() => graficosRelatorio(page)).toBe(1);
  expect(externas).toEqual([]);
  await contexto.close();
});

test("CA-040: XSS literal, sem erro de console nem violação de CSP", async ({ page }) => {
  const r = await abrir(page, "e-xss", R);
  await expect(page.locator(`${linhas} [data-coluna="mensagem"]`).first()).toHaveText(XSS);
  await page.locator("#tabela-testes [data-painel-de]").first().click();
  await expect(page.locator("#painel-lateral")).toBeVisible();
  expect(await page.locator("#conteudo img, #painel-lateral img").count()).toBe(0);
  expect(r.erros).toEqual([]);
  expect(r.csp).toEqual([]);
  expect(r.externas).toEqual([]);
});

test("CA-041: mensagem de 2.000 caracteres não alarga a página", async ({ page }) => {
  await abrir(page, "e-texto-longo", R);
  const l = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, janela: window.innerWidth }));
  expect(l.doc).toBeLessThanOrEqual(l.janela);
});

test("CA-044: documento de volume (escala 1) e tempo até a primeira tabela", async ({ page }) => {
  test.skip(!existsSync(VOLUME), "rode scripts/volume_indicadores.py --saida frontend/.tmp/volume/indicators-escala-1.json");
  test.setTimeout(120_000);
  const t0 = Date.now();
  const r = await abrir(page, "volume", R);
  await page.locator("#tabela-testes").waitFor();
  const ms = Date.now() - t0;
  const n = await page.locator(linhas).count();
  console.log(`VOLUME execucao: ${ms} ms até a primeira tabela, ${n} testes`);
  expect(r.erros).toEqual([]);
});

test.describe("acessibilidade do relatório (CA-038)", () => {
  test.use({ bypassCSP: true }); // só para injetar o axe-core
  for (const nome of ["simulado", "demo-python-1.1", "revisao-m1-1.1", "e-falha-confirmada"]) {
    for (const t of ["light", "dark"] as const) {
      test(`${nome} (${t}) com e sem painel`, async ({ page }) => {
        await abrir(page, nome, R);
        if (t === "dark") await tema(page, "dark");
        expect(await axe(page)).toEqual([]);
        const b = page.locator("#tabela-testes [data-painel-de]").first();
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
    test(`CA-042: execução ${nome} batem com a referência (${t})`, async ({ page }) => {
      await abrir(page, nome, R);
      if (t === "dark") await tema(page, "dark");
      await page.mouse.move(0, 0);
      await pronto(page);
      await expect(page.locator('[data-secao="test_pass_rate"]')).toHaveScreenshot(`execucao-${nome}-${t}.png`);
    });
  }
}

test("capturas do relatório de execução para a entrega", async ({ browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  for (const [nome, hash, arq] of [
    ["simulado", R, "execucao-simulado"],
    ["e-falha-confirmada", R, "execucao-falhas"],
    ["e-falha-confirmada", `${R}?item=tests.sdqe.test_sdqe_rf_001%3A%3Atest_ca_002_aceita_reserva_igual_ao_estoque`, "execucao-painel"],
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
