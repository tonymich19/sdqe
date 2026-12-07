// CA-061 (rede desligada) e CA-063/CA-064 (axe-core, WCAG 2.1 A e AA, claro e escuro).
import { expect, test } from "@playwright/test";
import { abrir, axe, graficosDesenhados, tema, url } from "./apoio";

test("CA-061: sem rede, o Overview abre completo e nada sai de file://", async ({ browser }) => {
  const contexto = await browser.newContext({ offline: true });
  const externas: string[] = [];
  await contexto.route("**/*", (rota) => {
    const u = rota.request().url();
    if (u.startsWith("file://") || u.startsWith("data:")) return rota.continue();
    externas.push(u);
    return rota.abort();
  });
  const page = await contexto.newPage();
  page.on("request", (q) => {
    if (!q.url().startsWith("file://") && !q.url().startsWith("data:")) externas.push(q.url());
  });
  await page.goto(url("simulado"));
  await expect(page.locator("#gate")).toBeVisible();
  await expect(page.locator("#atalhos .small-box")).toHaveCount(6);
  await expect(page.locator("#indicadores .sdqe-indicador")).toHaveCount(6);
  await expect(page.locator("#situacao")).toBeVisible();
  expect(await graficosDesenhados(page)).toBe(5);
  await page.evaluate(() => document.fonts.ready);
  const fontes = await page.evaluate(() => ({
    texto: document.fonts.check('16px "Source Sans 3 Variable"', "Overview"),
    icones: document.fonts.check('16px "bootstrap-icons"'),
    carregadas: Array.from(document.fonts).filter((f) => f.status === "loaded").map((f) => f.family),
  }));
  expect(fontes.texto).toBe(true);
  expect(fontes.icones).toBe(true);
  expect(fontes.carregadas.join(",")).toMatch(/Source Sans 3 Variable/);
  expect(fontes.carregadas.join(",")).toMatch(/bootstrap-icons/);
  expect(externas).toEqual([]);
  await contexto.close();
});

const TELAS: [string, string, string][] = [
  ["Overview simulado", "simulado", ""],
  ["Overview demo Python", "demo-python", ""],
  ["Overview com estados", "estados", ""],
  ["Overview com gate nulo", "gate-nulo", ""],
  ["sem dados", "sem-dados", ""],
  ["documento inválido", "invalido-versao-errada", ""],
  ["filtro ignorado no Quality Gate Report", "simulado", "#/quality-gate?cor=azul"],
  ["página não encontrada", "simulado", "#/nao-existe"],
];

test.describe("acessibilidade", () => {
  test.use({ bypassCSP: true }); // só para injetar o axe-core
  for (const [rotulo, nome, hash] of TELAS) {
    for (const t of ["light", "dark"] as const) {
      test(`CA-063/CA-064: ${rotulo} (${t})`, async ({ page }) => {
        await abrir(page, nome, hash);
        if (t === "dark") await tema(page, "dark");
        expect(await axe(page)).toEqual([]);
      });
    }
  }
  for (const t of ["light", "dark"] as const) {
    test(`CA-064: carregamento (${t})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: t });
      await page.goto(`file://${process.cwd()}/.tmp/paineis/carregando/index.html`);
      await expect(page.locator("#carregando")).toBeVisible();
      expect(await axe(page)).toEqual([]);
    });
  }
});
