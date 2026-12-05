// Navegação, sidebar, tema e seletor de arquivo (RF-001, RF-009, RF-010).
import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { INVALIDAS, REAIS, VALIDAS } from "../variantes";
import { abrir, tema } from "./apoio";

test("CA-052, CA-055 e CA-057: atalho, sidebar, título e voltar", async ({ page }) => {
  await abrir(page, "simulado");
  await page.locator('[data-atalho="requirement_coverage"] .small-box-footer').click();
  await expect(page).toHaveURL(/#\/rastreabilidade\?estado=sem_teste$/);
  await expect(page.locator("#titulo-pagina")).toHaveText("Traceability Matrix");
  await expect(page.locator("#titulo-pagina")).toBeFocused();
  await expect(page.locator("#relatorio-pendente")).toHaveText("Relatório pendente: a tela detalhada será implementada no M4.");
  await expect(page.locator("#filtros-reconhecidos")).toHaveText("estado = sem_teste");
  await expect(page.locator("#navigation a.active")).toHaveAttribute("data-rota", "rastreabilidade");
  await expect(page).toHaveTitle("Traceability Matrix · SDQE");
  await page.locator('#navigation a[data-rota="qualidade"]').click();
  await expect(page).toHaveTitle("Quality Report · SDQE");
  await page.goBack();
  await expect(page.locator("#titulo-pagina")).toHaveText("Traceability Matrix");
  await page.goBack();
  await expect(page.locator("#gate")).toBeVisible();
  await expect(page.locator("#navigation a.active")).toHaveAttribute("data-rota", "overview");
});

test("CA-053 e CA-054: filtros ignorados e rota desconhecida", async ({ page }) => {
  await abrir(page, "simulado", "#/execucao?estado=falhou,inexistente&cor=azul");
  await expect(page.locator("#filtros-reconhecidos li")).toHaveText(["estado = falhou"]);
  await expect(page.locator("#filtros-ignorados li")).toHaveText(["estado = inexistente", "cor = azul"]);
  await page.evaluate(() => (location.hash = "#/nao-existe"));
  await expect(page.locator("#nao-encontrada")).toContainText("A rota #/nao-existe não existe");
  await expect(page.locator("#navigation a.active")).toHaveCount(0);
  await expect(page).toHaveTitle("Página não encontrada · SDQE");
  await page.locator('#nao-encontrada a[href="#/overview"]').click();
  await expect(page.locator("#gate")).toBeVisible();
});

test.describe("sidebar responsiva", () => {
  test.use({ viewport: { width: 390, height: 844 } });
  test("CA-056: recolhida em 390 px e abre pelo botão", async ({ page }) => {
    await abrir(page, "simulado");
    const sidebar = page.locator(".app-sidebar");
    const visivel = async () => (await sidebar.boundingBox())!.x >= 0;
    expect(await visivel()).toBe(false);
    await page.locator('[data-lte-toggle="sidebar"]').click();
    await expect.poll(visivel).toBe(true);
  });
});

test("CA-079: aberta em 1280 px", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await abrir(page, "simulado");
  expect((await page.locator(".app-sidebar").boundingBox())!.x).toBeGreaterThanOrEqual(0);
  await expect(page.locator(".app-sidebar")).toBeInViewport();
});

test("CA-050 e CA-072: tema escuro, localStorage e cor das legendas", async ({ page }) => {
  await abrir(page, "simulado");
  const legenda = () => page.evaluate(() => (window as any).Chart.defaults.plugins.legend.labels.color as string);
  const corpo = () => page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--bs-body-color").trim());
  const clara = await legenda();
  expect(clara).toBe(await corpo());
  await tema(page, "dark");
  expect(await page.evaluate(() => localStorage.getItem("lte-theme"))).toBe("dark");
  await expect.poll(legenda).not.toBe(clara);
  expect(await legenda()).toBe(await corpo());
});

test("CA-051: tema guardado vale antes da pintura", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("lte-theme", "dark"));
  await page.addInitScript(() => {
    // registra o tema no primeiro momento em que o conteúdo do painel aparece
    new MutationObserver((_m, obs) => {
      if (document.getElementById("gate")) {
        (window as unknown as { temaNaPintura?: string }).temaNaPintura = document.documentElement.getAttribute("data-bs-theme") ?? "";
        obs.disconnect();
      }
    }).observe(document, { childList: true, subtree: true });
  });
  await abrir(page, "simulado");
  await expect(page.locator("html")).toHaveAttribute("data-bs-theme", "dark");
  expect(await page.evaluate(() => (window as unknown as { temaNaPintura?: string }).temaNaPintura)).toBe("dark");
});

test.describe("preferência do sistema", () => {
  test.use({ colorScheme: "dark" });
  test("CA-071: Automático segue prefers-color-scheme", async ({ page }) => {
    await abrir(page, "simulado");
    await expect(page.locator("html")).toHaveAttribute("data-bs-theme", "dark");
  });
});

const arquivo = (name: string, conteudo: string | Buffer) => ({ name, mimeType: "application/json", buffer: Buffer.isBuffer(conteudo) ? conteudo : Buffer.from(conteudo) });

test("CA-009, CA-068 e CA-069: seletor de arquivo", async ({ page }) => {
  const r = await abrir(page, "simulado");
  await page.setInputFiles("#arquivo", arquivo("demo.json", JSON.stringify(REAIS["demo-python"]!())));
  await expect(page.locator("#fonte-nome")).toHaveText("demo.json");
  await expect(page.locator('[data-atalho="specification_mutation_score"] h3')).toHaveText("N/A");
  await page.setInputFiles("#arquivo", arquivo("documento.txt", JSON.stringify(REAIS.simulado!())));
  await expect(page.locator("#fonte-nome")).toHaveText("documento.txt");
  await expect(page.locator("#gate")).toBeVisible();
  await page.setInputFiles("#arquivo", arquivo("b.json", "isto não é json"));
  await expect(page.locator("#estado-invalido")).toContainText("o arquivo não é um JSON válido");
  await expect(page.locator("#fonte-nome")).toHaveText("b.json");
  await expect(page.locator(".sdqe-indicador")).toHaveCount(0);
  expect(r.erros).toEqual([]);
});

test("CA-012 pelo seletor e CA-058 pelo seletor", async ({ page }) => {
  await abrir(page, "sem-dados");
  await page.setInputFiles("#arquivo", arquivo("v.json", JSON.stringify(INVALIDAS["versao-errada"]!())));
  await expect(page.locator('[data-caminho="/indicators_version"]')).toContainText('deveria ser "indicators.v1"; o documento traz "1.0.0"');
  await page.setInputFiles("#arquivo", arquivo("x.json", JSON.stringify(VALIDAS.xss!())));
  await expect(page.locator("#gate")).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { __xss?: number }).__xss)).toBeUndefined();
  await expect(page.locator("img")).toHaveCount(1);
});

test("CA-011 e CA-077: limite de 20 MB", async ({ page }) => {
  await abrir(page, "sem-dados");
  const limite = 20 * 1024 * 1024;
  const json = Buffer.from(JSON.stringify(REAIS.simulado!()));
  const exato = Buffer.concat([json, Buffer.alloc(limite - json.length, " ")]);
  await page.setInputFiles("#arquivo", arquivo("exato.json", exato));
  await expect(page.locator("#gate")).toBeVisible({ timeout: 15000 });
  await page.setInputFiles("#arquivo", arquivo("grande.json", Buffer.concat([exato, Buffer.from(" ")])));
  await expect(page.locator("#estado-invalido")).toContainText("arquivo maior que 20 MB");
});

test("o seletor fica acessível pelo teclado", async ({ page }) => {
  await abrir(page, "simulado");
  await page.locator("#arquivo").focus();
  await expect(page.locator("#arquivo")).toBeFocused();
  void readFileSync;
});
