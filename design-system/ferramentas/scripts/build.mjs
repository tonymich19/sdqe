// Compila o tema SDQE (Sass do AdminLTE 4.10.4 com as variáveis do SDQE) e copia os assets
// de terceiros para uso local, sem CDN, com as licenças ao lado de cada pacote.
// Saída: design-system/adminlte-design-system/assets/sdqe/{css,vendor}
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as sass from "sass";
import { validar } from "./validar-dados.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const nm = join(root, "node_modules");
const out = join(root, "..", "adminlte-design-system", "assets", "sdqe");

const css = sass.compile(join(root, "scss", "sdqe.scss"), {
  loadPaths: [nm],
  style: "compressed",
  quietDeps: true,
  silenceDeprecations: ["import", "global-builtin", "color-functions", "if-function"],
});
mkdirSync(join(out, "css"), { recursive: true });
writeFileSync(join(out, "css", "sdqe.min.css"), css.css + "\n");

const vendor = join(out, "vendor");
rmSync(vendor, { recursive: true, force: true });
const copy = (pkg, files) => {
  for (const [from, to] of files) {
    const dst = join(vendor, pkg, to);
    mkdirSync(dirname(dst), { recursive: true });
    cpSync(join(nm, pkg, from), dst, { recursive: true });
  }
};
copy("admin-lte", [["dist/js/adminlte.min.js", "adminlte.min.js"], ["LICENSE", "LICENSE"]]);
copy("bootstrap", [["dist/js/bootstrap.bundle.min.js", "bootstrap.bundle.min.js"], ["LICENSE", "LICENSE"]]);
copy("bootstrap-icons", [
  ["font/bootstrap-icons.min.css", "bootstrap-icons.min.css"],
  ["font/fonts/bootstrap-icons.woff2", "fonts/bootstrap-icons.woff2"],
  ["font/fonts/bootstrap-icons.woff", "fonts/bootstrap-icons.woff"],
  ["LICENSE", "LICENSE"],
]);
copy("chart.js", [["dist/chart.umd.min.js", "chart.umd.min.js"], ["LICENSE.md", "LICENSE.md"]]);
const font = "@fontsource-variable/source-sans-3";
copy(font, [
  ["index.css", "index.css"],
  ...readdirSync(join(nm, font, "files")).map((f) => [`files/${f}`, `files/${f}`]),
  ["LICENSE", "LICENSE"],
]);
// dados.js: o documento simulado como script clássico (fetch não funciona em file://).
// Valida antes de gravar e escapa <, >, &, U+2028 e U+2029, para que nenhum texto do documento
// feche um <script> nem quebre o JavaScript, mesmo se o conteúdo for colado num HTML único.
const dadosJson = join(out, "dados", "indicators.v1.simulado.json");
const doc = JSON.parse(readFileSync(dadosJson, "utf8"));
const problemas = validar(doc);
if (problemas.length) throw new Error(`documento simulado inválido:\n${problemas.join("\n")}`);
writeFileSync(join(out, "dados", "dados.js"), `window.SDQE_INDICADORES = Object.freeze(${jsonSeguro(doc)});\n`);
console.log(`tema, assets e dados.js gravados em ${out}`);

export function jsonSeguro(valor) {
  return JSON.stringify(valor)
    .replace(/</g, "\\u003c")
    .replace(/>/g, "\\u003e")
    .replace(/&/g, "\\u0026")
    .replace(/\u2028/g, "\\u2028")
    .replace(/\u2029/g, "\\u2029");
}
