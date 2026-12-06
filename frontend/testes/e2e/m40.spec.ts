// M4.0 (CA-145): o Overview é o mesmo para um documento 1.1 e para a sua projeção 1.0.
// Os pares vêm de tests/fixtures/indicadores-1.0/gerar_dados_painel.py (demos congeladas).
import { expect, test, type Page } from "@playwright/test";
import pixelmatch from "pixelmatch";
import { PNG } from "pngjs";
import { abrir, divergencias, tema } from "./apoio";

const REGIOES = ["#gate", "#atalhos", "#indicadores", "#situacao"];

async function capturar(page: Page, nome: string, t: "light" | "dark") {
  const r = await abrir(page, nome);
  if (t === "dark") await tema(page, "dark");
  await page.mouse.move(0, 0);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(200);
  const textos = await Promise.all(REGIOES.map((s) => page.locator(s).innerText()));
  const imagens = await Promise.all(REGIOES.map((s) => page.locator(s).screenshot()));
  return { r, textos, imagens, campos: await divergencias(page) };
}

function proporcao(a: Buffer, b: Buffer): number {
  const A = PNG.sync.read(a);
  const B = PNG.sync.read(b);
  if (A.width !== B.width || A.height !== B.height) return 1;
  return pixelmatch(A.data, B.data, null, A.width, A.height, { threshold: 0.1 }) / (A.width * A.height);
}

for (const demo of ["demo-python", "demo-ts"]) {
  for (const t of ["light", "dark"] as const) {
    test(`CA-145: ${demo} 1.1 e projeção 1.0 mostram o mesmo Overview (${t})`, async ({ browser }) => {
      const p11 = await browser.newPage();
      const p10 = await browser.newPage();
      const a = await capturar(p11, `${demo}-1.1`, t);
      const b = await capturar(p10, `${demo}-1.1-projecao`, t);
      for (const x of [a, b]) {
        expect(x.r.erros).toEqual([]);
        expect(x.r.csp).toEqual([]);
        expect(x.r.externas).toEqual([]);
        expect(x.campos).toEqual([]);
      }
      expect(a.textos).toEqual(b.textos);
      a.imagens.forEach((img, i) => expect(proporcao(img, b.imagens[i]!), REGIOES[i]).toBeLessThanOrEqual(0.01));
      await p11.close();
      await p10.close();
    });
  }
}
