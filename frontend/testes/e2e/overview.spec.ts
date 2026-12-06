// E2E no Chromium por file://: documentos reais, variantes, console, CSP, gráficos e XSS.
import { expect, test } from "@playwright/test";
import { abrir, divergencias, graficosDesenhados } from "./apoio";

const COM_OVERVIEW = ["simulado", "demo-python", "demo-ts", "gate-incompleto", "gate-aprovado", "gate-nulo", "estados", "real", "nao-declarada", "desatualizado", "evidencia-quebrada", "cobertura-ausente"];

for (const nome of COM_OVERVIEW) {
  test(`CA-001, CA-018, CA-062, CA-066: ${nome} abre sem erro e os campos conferem`, async ({ page }) => {
    const r = await abrir(page, nome);
    await expect(page.locator("#gate")).toBeVisible();
    await expect(page.locator("#atalhos .small-box")).toHaveCount(6);
    await expect(page.locator("#indicadores .sdqe-indicador")).toHaveCount(6);
    expect(await divergencias(page)).toEqual([]);
    expect(await graficosDesenhados(page)).toBe(await page.locator("canvas[data-grafico]").count());
    expect(r.erros).toEqual([]);
    expect(r.csp).toEqual([]);
    expect(r.externas).toEqual([]);
  });
}

test("CA-043: cinco gráficos desenhados no simulado", async ({ page }) => {
  await abrir(page, "simulado");
  expect(await graficosDesenhados(page)).toBe(5);
});

for (const nome of ["versao-errada", "ausente-adequado", "sem-snapshot", "incompleto-adequado", "valor-sem-evidencia", "nao-objeto"]) {
  test(`CA-012 a CA-014: invalido-${nome} mostra o estado de documento inválido`, async ({ page }) => {
    const r = await abrir(page, `invalido-${nome}`);
    await expect(page.locator("#titulo-pagina")).toHaveText("Documento inválido");
    await expect(page.locator("#problemas li").first()).toBeVisible();
    await expect(page.locator(".sdqe-indicador")).toHaveCount(0);
    expect(r.erros).toEqual([]);
  });
}

test("CA-008: dados.js sem documento", async ({ page }) => {
  const r = await abrir(page, "sem-dados");
  await expect(page.locator("#titulo-pagina")).toHaveText("Nenhum documento carregado");
  expect(r.erros).toEqual([]);
});

test("CA-076: pasta sem dados.js", async ({ page }) => {
  const r = await abrir(page, "sem-dadosjs");
  await expect(page.locator("#titulo-pagina")).toHaveText("Nenhum documento carregado");
  // a falta do arquivo aparece no console (esperado; CA-062 vale para a pasta que o build grava)
  expect(r.erros.every((e) => /dados\.js|ERR_FILE_NOT_FOUND|Failed to load resource/.test(e))).toBe(true);
});

test("CA-006: estado de carregamento quando o script do painel não roda", async ({ page }) => {
  await page.goto(`file://${process.cwd()}/.tmp/paineis/carregando/index.html`);
  await expect(page.locator("#carregando")).toHaveText(/Carregando o documento/);
});

test("CA-058: XSS no dados.js não executa", async ({ page }) => {
  const r = await abrir(page, "xss");
  await expect(page.locator("#gate")).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { __xss?: number }).__xss)).toBeUndefined();
  await expect(page.locator("img")).toHaveCount(1);
  await expect(page.locator(".app-content-header")).toContainText('<img src=x onerror="window.__xss=1">');
  await expect(page.locator("#gate")).toContainText("</script><script>window.__xss=2</script>");
  expect(r.erros).toEqual([]);
});

test("CA-059: XSS na URL não executa", async ({ page }) => {
  const r = await abrir(page, "simulado", "#/quality-gate?estado=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E");
  await expect(page.locator("#filtros-ignorados")).toHaveText("estado = <img src=x onerror=alert(1)>");
  await expect(page.locator("img")).toHaveCount(1);
  expect(r.erros).toEqual([]);
});
