// Gera, a partir do schema oficial docs/schemas/indicators.v1.schema.json:
//   src/gerado/contrato.ts   tipos TypeScript do documento (json-schema-to-typescript)
//   src/gerado/validador.js  validador do Ajv 2020 no modo standalone (sem eval nem new Function)
// Com --conferir, não grava: compara com os arquivos versionados e sai com 1 se mudaram.
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";
import standaloneCode from "ajv/dist/standalone/index.js";
import { compile } from "json-schema-to-typescript";

const here = dirname(fileURLToPath(import.meta.url));
const raiz = join(here, "..");
const schemaPath = join(raiz, "..", "docs", "schemas", "indicators.v1.schema.json");
const bruto = readFileSync(schemaPath, "utf8");
const schema = JSON.parse(bruto);
const sha = createHash("sha256").update(bruto).digest("hex");
const cabecalho = (o) =>
  `// GERADO por frontend/scripts/gerar-contrato.mjs a partir de docs/schemas/indicators.v1.schema.json\n` +
  `// schema $id ${schema.$id} · sha256 ${sha}\n// Não edite à mão: rode \`npm run gerar\`.\n${o}`;

export async function gerarTipos() {
  const ts = await compile(structuredClone(schema), "IndicatorsDocument", {
    bannerComment: "",
    additionalProperties: false,
    unreachableDefinitions: true,
    style: { singleQuote: false },
  });
  return cabecalho("/* eslint-disable */\n" + ts);
}

export function gerarValidador() {
  const ajv = new Ajv2020({ allErrors: true, strict: false, code: { source: true, esm: true, lines: true } });
  const validar = ajv.compile(schema);
  return cabecalho(standaloneCode(ajv, validar));
}

const saidas = [
  [join(raiz, "src", "gerado", "contrato.ts"), await gerarTipos()],
  [join(raiz, "src", "gerado", "validador.js"), gerarValidador()],
];
if (process.argv.includes("--conferir")) {
  const mudaram = saidas.filter(([p, c]) => {
    try {
      return readFileSync(p, "utf8") !== c;
    } catch {
      return true;
    }
  });
  for (const [p] of mudaram) console.error(`desatualizado: ${p} (rode npm run gerar)`);
  if (mudaram.length) process.exit(1);
  console.log("ok: tipos e validador gerados batem com o schema oficial");
} else {
  for (const [p, c] of saidas) writeFileSync(p, c);
  console.log(`gerados a partir do schema ${schema.$id} (sha256 ${sha.slice(0, 12)})`);
}
