// M6, PV-01 e PV-02: desempenho com o documento de volume (scripts/volume_indicadores.py, escala 1:
// 2.000 critérios, 320 alertas, 5.000 testes, 3.000 mutantes de código e 500 de spec). Para cada
// relatório com lista grande, mede abertura até a primeira tabela, filtro pelo hash, pesquisa e
// abertura do painel de detalhe. Os tempos ficam em .tmp/volume/medicoes-<navegador>.json e no log.
// Na matriz o filtro é estado=coberto: o documento de volume só tem critérios cobertos, então é o pior caso (nenhuma linha sai).
// O limite de 10 s por ação só pega problema crítico; os números medidos são a evidência.
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { abrir } from "./apoio";
import { VOLUME } from "./preparar";

const LIMITE_MS = 10_000;

interface Cenario {
  rota: string;
  tabela: string;
  filtro: string;
}

const CENARIOS: Record<string, Cenario> = {
  "Quality Report (alertas)": { rota: "#/qualidade?indicador=specification_quality", tabela: "#tabela-alertas", filtro: "severidade=Critical" },
  "Quality Report (conformidade)": { rota: "#/qualidade?indicador=specification_compliance", tabela: "#tabela-criterios", filtro: "estado=nao_verificado" },
  "Quality Report (mutação de código)": { rota: "#/qualidade?indicador=code_mutation_score", tabela: "#tabela-mutantes", filtro: "estado=Survived" },
  "Traceability Matrix": { rota: "#/rastreabilidade", tabela: "#tabela-matriz", filtro: "estado=coberto" },
  "Test Execution": { rota: "#/execucao", tabela: "#tabela-testes", filtro: "estado=falhou" },
  "Specification Mutation": { rota: "#/mutacao-spec", tabela: "#tabela-mutantes-spec", filtro: "estado=Survived" },
};

/** Marca o conteúdo atual e espera a tela nova (o painel troca o #conteudo inteiro a cada rota). */
async function rerender(page: Page, acao: () => Promise<unknown>): Promise<number> {
  await page.evaluate(() => document.querySelector("#conteudo > *")?.setAttribute("data-velho", ""));
  const t0 = Date.now();
  await acao();
  await page.waitForFunction(() => !document.querySelector("#conteudo [data-velho]") && !!document.querySelector("#titulo-pagina"));
  return Date.now() - t0;
}

const comFiltro = (rota: string, f: string) => `${rota}${rota.includes("?") ? "&" : "?"}${f}`;

test("PV-01 @volume: abertura, filtro, pesquisa e painel de detalhe com o documento de volume", async ({ page, browserName }) => {
  test.skip(!existsSync(VOLUME), "rode scripts/volume_indicadores.py --saida frontend/.tmp/volume/indicators-escala-1.json");
  test.setTimeout(600_000);
  const medicoes: Record<string, Record<string, number>> = {};
  for (const [nome, c] of Object.entries(CENARIOS)) {
    const m: Record<string, number> = {};
    let t0 = Date.now();
    const r = await abrir(page, "volume", c.rota);
    await page.locator(c.tabela).waitFor();
    m.abertura_ms = Date.now() - t0;
    m.linhas = await page.locator(`${c.tabela} tbody tr`).count();
    const id = (await page.locator(`${c.tabela} tbody tr[data-item]`).first().getAttribute("data-item")) ?? "";
    m.filtro_ms = await rerender(page, () => page.evaluate((h) => (location.hash = h), comFiltro(c.rota, c.filtro)));
    m.linhas_filtro = await page.locator(`${c.tabela} tbody tr`).count();
    m.pesquisa_ms = await rerender(page, () => page.evaluate((h) => (location.hash = h), comFiltro(c.rota, `busca=${encodeURIComponent(id)}`)));
    m.linhas_pesquisa = await page.locator(`${c.tabela} tbody tr`).count();
    expect(m.linhas_pesquisa, `${nome}: a pesquisa pelo id ${id} acha a linha`).toBeGreaterThan(0);
    await page.evaluate((h) => (location.hash = h), c.rota);
    await page.locator(c.tabela).waitFor();
    const botao = page.locator(`${c.tabela} tbody tr[data-item] [data-painel-de]`).first();
    // clique pelo DOM: o click do Playwright inclui rolagem e espera de estabilidade da tabela longa
    t0 = Date.now();
    await botao.evaluate((b) => (b as HTMLElement).click());
    await page.locator("#painel-lateral").waitFor();
    m.painel_ms = Date.now() - t0;
    await page.keyboard.press("Escape");
    expect(r.erros).toEqual([]);
    for (const k of ["abertura_ms", "filtro_ms", "pesquisa_ms", "painel_ms"]) expect(m[k], `${nome}: ${k}`).toBeLessThan(LIMITE_MS);
    medicoes[nome] = m;
    console.log(`PV-01 ${browserName} ${nome}: ${JSON.stringify(m)}`);
  }
  const pasta = join(process.cwd(), ".tmp", "volume");
  mkdirSync(pasta, { recursive: true });
  writeFileSync(join(pasta, `medicoes-${browserName}.json`), JSON.stringify({ navegador: browserName, versao: page.context().browser()?.version(), medicoes }, null, 2) + "\n");
});
