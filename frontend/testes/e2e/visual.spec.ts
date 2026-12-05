// CA-067: regressão visual. (1) Mede a diferença de pixels entre o Overview do M3 e o Overview
// aprovado no M2, região por região, com o mesmo documento simulado (só registra). (2) Compara
// cada região do M3 com a referência versionada em testes/e2e/referencias (falha acima de 1%).
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type Locator, type Page } from "@playwright/test";
import pixelmatch from "pixelmatch";
import { PNG } from "pngjs";
import { REPO } from "../variantes";
import { abrir, tema } from "./apoio";

const M2 = `file://${join(REPO, "design-system", "adminlte-design-system", "assets", "sdqe", "index.html")}`;
const SAIDA = join(process.cwd(), ".tmp", "visual");

const REGIOES: [string, (p: Page) => Locator, (p: Page) => Locator][] = [
  ["quality-gate", (p) => p.locator("#gate"), (p) => p.locator("section.sdqe-gate")],
  ["atalhos", (p) => p.locator("#atalhos"), (p) => p.locator('h2:has-text("Pontos de atenção") + .row')],
  ["indicadores", (p) => p.locator("#indicadores"), (p) => p.locator('h2:has-text("Indicadores") + .row')],
  ["situacao", (p) => p.locator("#situacao"), (p) => p.locator('.card:has(h2:has-text("Situação dos dados"))')],
];

async function pronto(page: Page) {
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(200);
}

function diferenca(a: Buffer, b: Buffer, nome: string): { percentual: number; tamanhoM3: string; tamanhoM2: string } {
  const A = PNG.sync.read(a);
  const B = PNG.sync.read(b);
  const w = Math.max(A.width, B.width);
  const h = Math.max(A.height, B.height);
  const pad = (img: PNG) => {
    const out = new PNG({ width: w, height: h });
    out.data.fill(0);
    PNG.bitblt(img, out, 0, 0, img.width, img.height, 0, 0);
    return out;
  };
  const pa = pad(A);
  const pb = pad(B);
  const diff = new PNG({ width: w, height: h });
  const n = pixelmatch(pa.data, pb.data, diff.data, w, h, { threshold: 0.1 });
  writeFileSync(join(SAIDA, `diff-${nome}.png`), PNG.sync.write(diff));
  return { percentual: Math.round((n / (w * h)) * 10000) / 100, tamanhoM3: `${A.width}x${A.height}`, tamanhoM2: `${B.width}x${B.height}` };
}

test("CA-067: diferença por região entre o M3 e o Overview aprovado no M2", async ({ page, browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  await abrir(page, "simulado");
  await pronto(page);
  const m2 = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await m2.goto(M2);
  await pronto(m2);
  const resultado: Record<string, unknown> = {};
  for (const [nome, m3loc, m2loc] of REGIOES) {
    const a = await m3loc(page).screenshot();
    const b = await m2loc(m2).screenshot();
    writeFileSync(join(SAIDA, `m3-${nome}.png`), a);
    writeFileSync(join(SAIDA, `m2-${nome}.png`), b);
    resultado[nome] = diferenca(a, b, nome);
  }
  // Segunda medida: o M3 com a fonte que o M2 de fato usou (a do sistema, por causa do defeito
  // da família "Source Sans 3" x "Source Sans 3 Variable"), para separar o efeito da fonte.
  const fonteM2 = await m2.evaluate(() => getComputedStyle(document.body).fontFamily);
  await page.evaluate((f) => document.documentElement.style.setProperty("--bs-font-sans-serif", f.replace(/^"Source Sans 3 Variable",\s*/, "")), fonteM2);
  await pronto(page);
  for (const [nome, m3loc, m2loc] of REGIOES) {
    const a = await m3loc(page).screenshot();
    const b = await m2loc(m2).screenshot();
    resultado[`${nome} (mesma fonte do M2)`] = diferenca(a, b, `${nome}-mesma-fonte`);
  }
  writeFileSync(join(SAIDA, "m2-x-m3.json"), JSON.stringify(resultado, null, 2));
  console.log(JSON.stringify(resultado));
  await m2.close();
});

for (const t of ["light", "dark"] as const) {
  test(`CA-067: regiões do M3 batem com a referência (${t})`, async ({ page }) => {
    await abrir(page, "simulado");
    if (t === "dark") await tema(page, "dark");
    await page.mouse.move(0, 0);
    await pronto(page);
    for (const [nome, m3loc] of REGIOES) await expect(m3loc(page)).toHaveScreenshot(`${nome}-${t}.png`);
  });
}

test("capturas da página inteira, claro e escuro, para a entrega", async ({ browser }) => {
  mkdirSync(SAIDA, { recursive: true });
  for (const t of ["light", "dark"] as const) {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, colorScheme: t });
    const page = await ctx.newPage();
    await abrir(page, "simulado");
    await pronto(page);
    await page.screenshot({ path: join(SAIDA, `overview-${t === "light" ? "claro" : "escuro"}.png`), fullPage: true });
    await ctx.close();
  }
});
