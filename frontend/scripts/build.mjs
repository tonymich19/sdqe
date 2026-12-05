// Build do painel (M3): dist/ com index.html, js/painel.js (IIFE), css/painel.min.css, vendor/,
// img/ e dados.js. Uso: node scripts/build.mjs [--dados doc.json] [--saida DIR] [--sem-dados]
// Sem --dados, usa o documento simulado aprovado no M2. Não é o comando sdqe painel (M5).
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import * as esbuild from "esbuild";
import * as sass from "sass";
import { conteudoDados } from "./dados.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const raiz = join(here, "..");
const repo = join(raiz, "..");
const nm = join(raiz, "node_modules");
const ds = join(repo, "design-system", "adminlte-design-system", "assets", "sdqe");
export const SIMULADO = join(ds, "dados", "indicators.v1.simulado.json");

function arg(nome) {
  const i = process.argv.indexOf(nome);
  return i >= 0 ? process.argv[i + 1] : undefined;
}

export async function montar({ saida = join(raiz, "dist"), dados = SIMULADO, semDados = false } = {}) {
  rmSync(saida, { recursive: true, force: true });
  mkdirSync(join(saida, "js"), { recursive: true });
  mkdirSync(join(saida, "css"), { recursive: true });
  await esbuild.build({
    entryPoints: [join(raiz, "src", "main.ts")],
    bundle: true,
    format: "iife",
    target: "es2020",
    minify: true,
    sourcemap: false,
    legalComments: "none",
    outfile: join(saida, "js", "painel.js"),
    logLevel: "warning",
  });
  const css = sass.compile(join(raiz, "estilos", "painel.scss"), {
    loadPaths: [nm],
    style: "compressed",
    quietDeps: true,
    silenceDeprecations: ["import", "global-builtin", "color-functions", "if-function"],
  });
  writeFileSync(join(saida, "css", "painel.min.css"), css.css + "\n");
  cpSync(join(raiz, "pagina", "index.html"), join(saida, "index.html"));
  // scripts do M2 aprovados (preset de tema do AdminLTE), copiados sem mudança
  cpSync(join(ds, "js", "tema.js"), join(saida, "js", "tema.js"));
  cpSync(join(ds, "js", "chart-tema.js"), join(saida, "js", "chart-tema.js"));
  cpSync(join(ds, "img"), join(saida, "img"), { recursive: true });
  const vendor = join(saida, "vendor");
  const copiar = (pkg, arquivos) => {
    for (const [de, para] of arquivos) {
      const dst = join(vendor, pkg, para);
      mkdirSync(dirname(dst), { recursive: true });
      cpSync(join(nm, pkg, de), dst, { recursive: true });
    }
  };
  copiar("admin-lte", [["dist/js/adminlte.min.js", "adminlte.min.js"], ["LICENSE", "LICENSE"]]);
  copiar("bootstrap", [["dist/js/bootstrap.bundle.min.js", "bootstrap.bundle.min.js"], ["LICENSE", "LICENSE"]]);
  copiar("bootstrap-icons", [
    ["font/bootstrap-icons.min.css", "bootstrap-icons.min.css"],
    ["font/fonts/bootstrap-icons.woff2", "fonts/bootstrap-icons.woff2"],
    ["font/fonts/bootstrap-icons.woff", "fonts/bootstrap-icons.woff"],
    ["LICENSE", "LICENSE"],
  ]);
  copiar("chart.js", [["dist/chart.umd.min.js", "chart.umd.min.js"], ["LICENSE.md", "LICENSE.md"]]);
  const fonte = "@fontsource-variable/source-sans-3";
  copiar(fonte, [
    ["index.css", "index.css"],
    ...readdirSync(join(nm, fonte, "files")).map((f) => [`files/${f}`, `files/${f}`]),
    ["LICENSE", "LICENSE"],
  ]);
  // O painel valida o documento ao abrir; o build não filtra: um documento inválido mostra a
  // tela de documento inválido, como mostraria se viesse de outra execução.
  const doc = semDados ? null : JSON.parse(readFileSync(dados, "utf8"));
  writeFileSync(join(saida, "dados.js"), conteudoDados(doc));
  return saida;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const saida = await montar({
    saida: arg("--saida") ? resolve(arg("--saida")) : undefined,
    dados: arg("--dados") ? resolve(arg("--dados")) : undefined,
    semDados: process.argv.includes("--sem-dados"),
  });
  console.log(`painel gravado em ${saida}`);
}
