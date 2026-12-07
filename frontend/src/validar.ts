// Validação do documento em tempo de execução: identificadores do contrato e o schema oficial
// inteiro (com as regras allOf), pelo validador gerado no build com o Ajv standalone.
import type { IndicatorsDocument } from "./gerado/contrato";
import validate, { type ErroAjv } from "./gerado/validador.js";

export interface Problema {
  caminho: string;
  mensagem: string;
}

export type Resultado = { ok: true; doc: IndicatorsDocument } | { ok: false; problemas: Problema[] };

export const IDENTIFICADORES = { kind: "indicators", indicators_version: "indicators.v1" } as const;
/** Versões do documento que o painel lê (M4.0: a 1.1 só acrescenta campos opcionais). */
export const VERSOES = ["1.0", "1.1"] as const;

export function mensagemAjv(e: ErroAjv): string {
  const p = e.params;
  switch (e.keyword) {
    case "required":
      return `falta a propriedade obrigatória "${String(p.missingProperty)}"`;
    case "additionalProperties":
      return `propriedade não prevista no contrato: "${String(p.additionalProperty)}"`;
    case "type":
      return `deveria ser do tipo ${String(p.type)}`;
    case "const":
      return `deveria ser ${JSON.stringify(p.allowedValue)}`;
    case "enum":
      return `deveria ser um destes valores: ${(p.allowedValues as unknown[]).map((v) => JSON.stringify(v)).join(", ")}`;
    case "if":
      return `não atende à regra condicional do contrato (${String(p.failingKeyword)})`;
    case "not":
      return "valor proibido por uma regra do contrato";
    case "minItems":
      return `deveria ter pelo menos ${String(p.limit)} item(ns)`;
    default:
      return `${e.keyword}: ${e.message ?? "valor recusado pelo schema"}`;
  }
}

export function validarDocumento(dados: unknown): Resultado {
  const problemas: Problema[] = [];
  if (typeof dados !== "object" || dados === null || Array.isArray(dados)) {
    return { ok: false, problemas: [{ caminho: "/", mensagem: "o documento não é um objeto JSON" }] };
  }
  const obj = dados as Record<string, unknown>;
  for (const [campo, valor] of Object.entries(IDENTIFICADORES)) {
    if (obj[campo] !== valor) {
      problemas.push({ caminho: `/${campo}`, mensagem: `deveria ser ${JSON.stringify(valor)}; o documento traz ${JSON.stringify(obj[campo] ?? null)}` });
    }
  }
  if (!(VERSOES as readonly unknown[]).includes(obj.schema_version)) {
    problemas.push({
      caminho: "/schema_version",
      mensagem: `deveria ser ${VERSOES.map((v) => JSON.stringify(v)).join(" ou ")}; o documento traz ${JSON.stringify(obj.schema_version ?? null)}`,
    });
  }
  if (!validate(dados)) {
    const vistos = new Set(problemas.map((p) => p.caminho + "\u0000" + p.mensagem));
    for (const e of validate.errors ?? []) {
      const caminho = e.instancePath || "/";
      // o identificador errado já foi explicado acima, com o valor encontrado
      if ((e.keyword === "const" || e.keyword === "enum") && caminho in { "/kind": 1, "/schema_version": 1, "/indicators_version": 1 }) continue;
      const mensagem = mensagemAjv(e);
      const chave = caminho + "\u0000" + mensagem;
      if (!vistos.has(chave)) {
        vistos.add(chave);
        problemas.push({ caminho, mensagem });
      }
    }
  }
  return problemas.length ? { ok: false, problemas } : { ok: true, doc: dados as IndicatorsDocument };
}

/** Lê o texto de um arquivo escolhido pela pessoa. */
export function lerJson(texto: string): Resultado {
  let dados: unknown;
  try {
    dados = JSON.parse(texto);
  } catch {
    return { ok: false, problemas: [{ caminho: "/", mensagem: "o arquivo não é um JSON válido" }] };
  }
  return validarDocumento(dados);
}

export const LIMITE_BYTES = 20 * 1024 * 1024;
