// M5 (CA-020): o dashboard gravado pelo `sdqe painel` (Python, arquivos estáticos empacotados)
// abre por file:// com toda a rede bloqueada, sem erro de console e sem requisição externa.
// O job do frontend no CI grava .tmp/painel-gerado antes do e2e; sem a pasta o teste é pulado.
import { existsSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { expect, test } from "@playwright/test";

const GERADO = join(process.cwd(), ".tmp", "painel-gerado", "index.html");

test("CA-020 do M5: dashboard do sdqe painel abre offline e navega até o Quality Gate", async ({ browser }) => {
  test.skip(!existsSync(GERADO), "rode `sdqe painel --saida frontend/.tmp/painel-gerado` antes");
  const contexto = await browser.newContext({ offline: true });
  const externas: string[] = [];
  const erros: string[] = [];
  await contexto.route("**/*", (rota) => {
    const u = rota.request().url();
    if (u.startsWith("file://") || u.startsWith("data:")) return rota.continue();
    externas.push(u);
    return rota.abort();
  });
  const page = await contexto.newPage();
  page.on("console", (m) => m.type() === "error" && erros.push(m.text()));
  page.on("pageerror", (e) => erros.push(e.message));
  await page.goto(pathToFileURL(GERADO).href);
  await expect(page.locator("#gate")).toBeVisible();
  await expect(page.locator("#indicadores .sdqe-indicador")).toHaveCount(6);
  await page.locator('#gate a[href="#/quality-gate"]').click();
  await expect(page.locator("#relatorio-quality-gate")).toBeVisible();
  expect(erros).toEqual([]);
  expect(externas).toEqual([]);
  await contexto.close();
});
