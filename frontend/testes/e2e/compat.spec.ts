// Compatibilidade offline (hardening do M3): roteiro curto que roda em Chromium, Firefox e WebKit.
// Firefox e WebKit só entram com SDQE_NAVEGADORES=firefox,webkit (ver playwright.config.ts).
import { expect, test } from "@playwright/test";
import { REAIS, VALIDAS } from "../variantes";
import { abrir, divergencias, graficosDesenhados } from "./apoio";

test.describe("@compat", () => {
  // No WebKit do Playwright, o contexto offline faz page.goto em file:// falhar com "internal
  // error". Lá a rede fica bloqueada por rota (toda URL http/https é abortada e registrada pelo
  // abrir()); no Chromium e no Firefox vale o modo offline do navegador.
  test.use({ offline: async ({ browserName }, use) => use(browserName !== "webkit") });
  test.beforeEach(async ({ page, browserName }) => {
    if (browserName === "webkit") await page.route(/^(https?|wss?):/, (rota) => rota.abort());
  });

  test("CA-084: Overview abre offline, completo, sem erro e sem sair de file://", async ({ page }) => {
    const r = await abrir(page, "simulado");
    await expect(page.locator("#gate")).toBeVisible();
    await expect(page.locator("#atalhos .small-box")).toHaveCount(6);
    await expect(page.locator("#indicadores .sdqe-indicador")).toHaveCount(6);
    await expect(page.locator("#situacao")).toBeVisible();
    await expect.poll(() => graficosDesenhados(page)).toBe(5);
    expect(await divergencias(page)).toEqual([]);
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => document.fonts.check('16px "Source Sans 3 Variable"', "Overview"))).toBe(true);
    expect(r.erros).toEqual([]);
    expect(r.csp).toEqual([]);
    expect(r.externas).toEqual([]);
  });

  test("CA-084 (atualizado no M4.6): navegação por hash, filtro ignorado e página não encontrada", async ({ page }) => {
    const r = await abrir(page, "simulado");
    await page.evaluate(() => (window.location.hash = "#/quality-gate?cor=azul"));
    await expect(page.locator("#titulo-pagina")).toHaveText("Quality Gate Report");
    await expect(page.locator("[data-ignorado]")).toHaveText("cor=azul");
    await page.evaluate(() => (window.location.hash = "#/nao-existe"));
    await expect(page.locator("#conteudo")).toContainText("Página não encontrada");
    expect(r.erros).toEqual([]);
  });

  test("CA-084: seletor de arquivo com documento válido e com documento inválido", async ({ page }) => {
    await abrir(page, "sem-dados");
    const json = (o: unknown, name: string) => ({ name, mimeType: "application/json", buffer: Buffer.from(JSON.stringify(o)) });
    await page.setInputFiles("#arquivo", json(REAIS["demo-ts"]!(), "demo-ts.json"));
    await expect(page.locator("#indicadores .sdqe-indicador")).toHaveCount(6);
    await expect(page.locator("#fonte-nome")).toHaveText("demo-ts.json");
    await page.setInputFiles("#arquivo", { name: "x.json", mimeType: "application/json", buffer: Buffer.from("{nao json") });
    await expect(page.locator("#conteudo")).toContainText("o arquivo não é um JSON válido");
    await expect(page.locator("#indicadores")).toHaveCount(0);
  });

  test("CA-084: aviso de integridade e conteúdo hostil como texto", async ({ page }) => {
    await abrir(page, "evidencia-quebrada");
    await expect(page.locator('[data-indicador="test_pass_rate"] [data-integridade="nao-confirmada"]')).toBeVisible();
    await expect(page.locator('#gate [data-aviso-gate="integridade"]')).toBeVisible();
    const x = await abrir(page, "xss");
    await expect(page.locator("#gate")).toBeVisible();
    expect(await page.locator("img").count()).toBe(1);
    expect(x.erros).toEqual([]);
    expect(VALIDAS.xss).toBeDefined();
  });
  test("CA-076: Quality Report abre offline, filtra pelo hash e abre o painel lateral", async ({ page }) => {
    const r = await abrir(page, "demo-python-1.1", "#/qualidade?indicador=code_mutation_score&estado=Survived");
    await expect(page.locator("[data-secao]")).toHaveCount(1);
    await expect(page.locator("#tabela-mutantes tbody tr")).toHaveCount(2);
    await page.locator("#tabela-mutantes [data-painel-de]").first().click();
    await expect(page.locator("#painel-lateral")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator("#painel-lateral")).toHaveCount(0);
    expect(await divergencias(page)).toEqual([]);
    expect(r.erros).toEqual([]);
    expect(r.csp).toEqual([]);
    expect(r.externas).toEqual([]);
  });
  test("CA-045 do M4.2: matriz abre offline, filtra pelo hash e abre o painel lateral", async ({ page }) => {
    const r = await abrir(page, "demo-python-1.1", "#/rastreabilidade?requisito=RF-002");
    await expect(page.locator("#tabela-matriz tbody tr[data-item]")).toHaveCount(3);
    await page.locator("#tabela-matriz [data-painel-de]").first().click();
    await expect(page.locator("#painel-lateral")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator("#painel-lateral")).toHaveCount(0);
    expect(await divergencias(page)).toEqual([]);
    expect(r.erros).toEqual([]);
    expect(r.externas).toEqual([]);
  });
  test("CA-043 do M4.3: relatório de execução abre offline, filtra pelo hash e abre o painel lateral", async ({ page }) => {
    const r = await abrir(page, "simulado", "#/execucao?estado=falhou");
    await expect(page.locator("#tabela-testes tbody tr[data-item]")).toHaveCount(2);
    await page.locator("#tabela-testes [data-painel-de]").first().click();
    await expect(page.locator("#painel-lateral")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator("#painel-lateral")).toHaveCount(0);
    expect(await divergencias(page)).toEqual([]);
    expect(r.erros).toEqual([]);
    expect(r.externas).toEqual([]);
  });
  test("CA-039 do M4.4: mutação da spec abre offline, filtra pelo hash e abre o painel lateral", async ({ page }) => {
    const r = await abrir(page, "demo-python-1.1", "#/mutacao-spec?operador=remocao_condicao");
    await expect(page.locator("#tabela-mutantes-spec tbody tr[data-item]")).toHaveCount(5);
    await page.locator("#tabela-mutantes-spec [data-painel-de]").first().click();
    await expect(page.locator("#painel-lateral")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator("#painel-lateral")).toHaveCount(0);
    expect(await divergencias(page)).toEqual([]);
    expect(r.erros).toEqual([]);
    expect(r.externas).toEqual([]);
  });
  test("CA-031 do M4.5: impacto abre offline, filtra pelo hash e abre o painel de evidência", async ({ page }) => {
    const r = await abrir(page, "i-mudancas", "#/impacto?mudanca=adicionado");
    await expect(page.locator("#tabela-criterios-impacto tbody tr[data-item]")).toHaveCount(1);
    await page.locator('[data-bloco="resumo-impacto"] [data-painel-de]').click();
    await expect(page.locator("#painel-lateral")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator("#painel-lateral")).toHaveCount(0);
    expect(await divergencias(page)).toEqual([]);
    expect(r.erros).toEqual([]);
    expect(r.externas).toEqual([]);
  });
  test("CA-038 do M4.6: quality gate abre offline, filtra pelo hash e abre o painel de evidência", async ({ page }) => {
    const r = await abrir(page, "g-risco", "#/quality-gate?motivo=risco_nao_classificado");
    await expect(page.locator("#tabela-motivos-gate tbody tr[data-motivo]")).toHaveCount(1);
    await page.locator('[data-resumo="quality_gate"] [data-painel-de]').click();
    await expect(page.locator("#painel-lateral")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator("#painel-lateral")).toHaveCount(0);
    expect(await divergencias(page)).toEqual([]);
    expect(r.erros).toEqual([]);
    expect(r.externas).toEqual([]);
  });
});



