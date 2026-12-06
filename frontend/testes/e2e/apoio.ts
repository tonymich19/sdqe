import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import { expect, type Page } from "@playwright/test";

export const PAINEIS = join(dirname(fileURLToPath(import.meta.url)), "..", "..", ".tmp", "paineis");
export const url = (nome: string, hash = "") => `file://${join(PAINEIS, nome, "index.html")}${hash}`;
export const AXE = readFileSync(createRequire(import.meta.url).resolve("axe-core/axe.min.js"), "utf8");

export interface Registro {
  erros: string[];
  csp: string[];
  externas: string[];
}

/** Abre o painel registrando erros de console, violações de CSP e requisições fora de file://. */
export async function abrir(page: Page, nome: string, hash = ""): Promise<Registro> {
  const r: Registro = { erros: [], csp: [], externas: [] };
  page.on("console", (m) => {
    if (m.type() === "error") r.erros.push(m.text());
    if (/Content Security Policy|Content-Security-Policy/i.test(m.text())) r.csp.push(m.text());
  });
  page.on("pageerror", (e) => r.erros.push(`pageerror: ${e.message}`));
  page.on("request", (q) => {
    if (!q.url().startsWith("file://") && !q.url().startsWith("data:")) r.externas.push(q.url());
  });
  page.on("dialog", async (d) => {
    r.erros.push(`dialog: ${d.message()}`);
    await d.dismiss();
  });
  await page.goto(url(nome, hash));
  await page.waitForFunction(() => !document.getElementById("conteudo")?.hasAttribute("aria-busy"));
  return r;
}

/** CA-001 no navegador: cada data-campo mostra o campo do documento carregado. */
export async function divergencias(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const doc = (window as unknown as { SDQE_INDICADORES: unknown }).SDQE_INDICADORES;
    const valor = (ptr: string) =>
      ptr
        .slice(1)
        .split("/")
        .reduce<unknown>((a, p) => (a && typeof a === "object" ? (a as Record<string, unknown>)[p.replace(/~1/g, "/").replace(/~0/g, "~")] : undefined), doc);
    const erros: string[] = [];
    for (const el of Array.from(document.querySelectorAll("[data-campo]"))) {
      const ptr = el.getAttribute("data-campo")!;
      const v = valor(ptr);
      const esperado = el.hasAttribute("data-texto") ? el.getAttribute("data-texto") : v === null ? "null" : String(v);
      if (v === undefined || el.textContent !== esperado) erros.push(`${ptr}: ${el.textContent} != ${String(v)}`);
    }
    return erros;
  });
}

export async function graficosDesenhados(page: Page): Promise<number> {
  return page.evaluate(() => {
    const C = (window as unknown as { Chart: { getChart(c: HTMLCanvasElement): unknown } }).Chart;
    return Array.from(document.querySelectorAll<HTMLCanvasElement>("canvas[data-grafico]")).filter((c) => C.getChart(c) && c.width > 0).length;
  });
}

export async function axe(page: Page): Promise<string[]> {
  await page.evaluate(AXE);
  const res = await page.evaluate(() =>
    (window as unknown as { axe: { run(o: unknown, c: unknown): Promise<{ violations: { id: string; nodes: { target: string[] }[] }[] }> } }).axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
    }),
  );
  return res.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`);
}

export async function tema(page: Page, valor: "light" | "dark"): Promise<void> {
  await page.click("#bd-theme");
  await page.click(`[data-bs-theme-value="${valor}"]`);
  await expect(page.locator("html")).toHaveAttribute("data-bs-theme", valor);
  await page.keyboard.press("Escape");
  // espera as transições de cor do Bootstrap terminarem antes de medir contraste ou capturar
  await page.waitForTimeout(400);
}

/** Gráficos dos relatórios do M4 (canvas[data-grafico-relatorio]) desenhados pelo Chart.js. */
export async function graficosRelatorio(page: Page): Promise<number> {
  return page.evaluate(() => {
    const C = (window as unknown as { Chart: { getChart(c: HTMLCanvasElement): unknown } }).Chart;
    return Array.from(document.querySelectorAll<HTMLCanvasElement>("canvas[data-grafico-relatorio]")).filter((c) => C.getChart(c) && c.width > 0).length;
  });
}

/** Espera as fontes e as transições antes de capturar. */
export async function pronto(page: Page): Promise<void> {
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(200);
}
