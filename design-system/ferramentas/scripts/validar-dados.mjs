// Validação em runtime (Ajv, JSON Schema 2020-12) de um documento contra o schema exportado do
// contrato indicators.v1 (docs/schemas/indicators.v1.schema.json, $id sdqe/indicators/1.0).
// Confere também os três identificadores do contrato e, nos dados de exemplo, data_origin simulado.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";

const here = dirname(fileURLToPath(import.meta.url));
const repo = join(here, "..", "..", "..");
const schema = JSON.parse(readFileSync(join(repo, "docs", "schemas", "indicators.v1.schema.json"), "utf8"));
const validateSchema = new Ajv2020({ allErrors: true, strict: false }).compile(schema);
const IDS = { schema_version: "1.0", kind: "indicators", indicators_version: "indicators.v1" };

export function validar(doc, { exigirSimulado = true } = {}) {
  const problemas = [];
  for (const [k, v] of Object.entries(IDS))
    if (doc?.[k] !== v) problemas.push(`/${k} deveria ser ${JSON.stringify(v)}`);
  if (!validateSchema(doc)) problemas.push(...validateSchema.errors.map((e) => `${e.instancePath || "/"} ${e.message}`));
  if (exigirSimulado) {
    if (doc?.project?.data_origin !== "simulado") problemas.push("/project/data_origin: dado de exemplo precisa ser simulado");
    for (const [n, ind] of Object.entries(doc?.indicators ?? {}))
      if (ind.data_origin != null && ind.data_origin !== "simulado") problemas.push(`/indicators/${n}/data_origin não é simulado`);
  }
  return problemas;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const file = process.argv[2] ?? join(repo, "design-system", "adminlte-design-system", "assets", "sdqe", "dados", "indicators.v1.simulado.json");
  const doc = JSON.parse(readFileSync(file, "utf8"));
  const problemas = validar(doc);
  // Contraprova: as regras do allOf precisam recusar um documento quebrado de propósito.
  const quebrado = structuredClone(doc);
  quebrado.indicators.test_pass_rate.availability = "ausente";
  quebrado.indicators.test_pass_rate.classification = "adequado";
  quebrado.indicators_version = "1.0.0";
  const recusas = validar(quebrado);
  console.log(`schema ${schema.$id} · ${file}`);
  console.log(`contraprova (ausente + adequado + indicators_version 1.0.0): ${recusas.length} problema(s) apontado(s)`);
  if (problemas.length || recusas.length < 2) {
    console.log(problemas.join("\n") || "contraprova não recusou o documento quebrado");
    process.exit(1);
  }
  console.log("ok: documento válido no schema (com as regras allOf) e marcado como simulado");
}
