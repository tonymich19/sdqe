// RF-002: validação em runtime pelo validador standalone gerado do schema oficial.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import Ajv2020 from "ajv/dist/2020.js";
import { describe, expect, it } from "vitest";
import { lerJson, mensagemAjv, validarDocumento } from "../../src/validar";
import { INVALIDAS, REAIS, REPO, VALIDAS } from "../variantes";

const schema = JSON.parse(readFileSync(join(REPO, "docs", "schemas", "indicators.v1.schema.json"), "utf8"));
const ajvCompleto = new Ajv2020({ allErrors: true, strict: false }).compile(schema);

describe("documentos reais e variantes válidas", () => {
  for (const [nome, f] of Object.entries({ ...REAIS, ...VALIDAS })) {
    it(`${nome} é aceito`, () => {
      const r = validarDocumento(f());
      expect(r.ok, JSON.stringify(r)).toBe(true);
    });
  }
});

describe("documentos recusados", () => {
  for (const [nome, f] of Object.entries(INVALIDAS)) {
    it(`${nome} é recusado`, () => expect(validarDocumento(f()).ok).toBe(false));
  }

  it("CA-012: indicators_version 1.0.0 aponta /indicators_version com a mensagem fixada", () => {
    const r = validarDocumento(INVALIDAS["versao-errada"]!());
    expect(r.ok).toBe(false);
    if (r.ok) return;
    expect(r.problemas).toContainEqual({ caminho: "/indicators_version", mensagem: 'deveria ser "indicators.v1"; o documento traz "1.0.0"' });
  });

  it("CA-013: ausente + adequado cita /indicators/test_pass_rate", () => {
    const r = validarDocumento(INVALIDAS["ausente-adequado"]!());
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.problemas.some((p) => p.caminho.startsWith("/indicators/test_pass_rate"))).toBe(true);
  });

  it("CA-014: sem snapshot cita / com a propriedade obrigatória", () => {
    const r = validarDocumento(INVALIDAS["sem-snapshot"]!());
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.problemas).toContainEqual({ caminho: "/", mensagem: 'falta a propriedade obrigatória "snapshot"' });
  });

  it("documento que não é objeto", () => {
    for (const v of [null, 3, "x", [1]]) expect(validarDocumento(v)).toEqual({ ok: false, problemas: [{ caminho: "/", mensagem: "o documento não é um objeto JSON" }] });
  });

  it("CA-010: texto que não é JSON", () => {
    expect(lerJson("{nao")).toEqual({ ok: false, problemas: [{ caminho: "/", mensagem: "o arquivo não é um JSON válido" }] });
    expect(lerJson(JSON.stringify(REAIS.simulado!())).ok).toBe(true);
  });
});

describe("CA-017: standalone e Ajv 2020 compilado em tempo de teste concordam", () => {
  const todos = { ...REAIS, ...VALIDAS, ...INVALIDAS };
  for (const [nome, f] of Object.entries(todos)) {
    it(nome, () => {
      const doc = f();
      const id = typeof doc === "object" && doc !== null && !Array.isArray(doc);
      const esperado = ajvCompleto(doc) && id && (doc as { kind?: string }).kind === "indicators";
      expect(validarDocumento(doc).ok).toBe(esperado);
    });
  }
});

describe("mensagens do Ajv em português", () => {
  const caso = (keyword: string, params: Record<string, unknown>, message?: string) =>
    mensagemAjv({ instancePath: "/x", schemaPath: "#", keyword, params, message });
  it.each([
    ["required", { missingProperty: "a" }, 'falta a propriedade obrigatória "a"'],
    ["additionalProperties", { additionalProperty: "b" }, 'propriedade não prevista no contrato: "b"'],
    ["type", { type: "string" }, "deveria ser do tipo string"],
    ["const", { allowedValue: "1.0" }, 'deveria ser "1.0"'],
    ["enum", { allowedValues: ["a", "b"] }, 'deveria ser um destes valores: "a", "b"'],
    ["if", { failingKeyword: "then" }, "não atende à regra condicional do contrato (then)"],
    ["not", {}, "valor proibido por uma regra do contrato"],
    ["minItems", { limit: 1 }, "deveria ter pelo menos 1 item(ns)"],
  ])("%s", (k, p, esperado) => expect(caso(k, p)).toBe(esperado));
  it("palavra-chave sem tradução", () => {
    expect(caso("pattern", {}, "must match")).toBe("pattern: must match");
    expect(caso("pattern", {})).toBe("pattern: valor recusado pelo schema");
  });
});

describe("M4.0 (CA-145): o painel lê os documentos 1.0 e 1.1", () => {
  it("schema_version 1.1 é aceito e 2.0 é recusado com a mensagem das duas versões", () => {
    const d = REAIS["demo-python-1.1"]!();
    expect(d.schema_version).toBe("1.1");
    expect(validarDocumento(d).ok).toBe(true);
    const r = validarDocumento({ ...d, schema_version: "2.0" });
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.problemas).toContainEqual({ caminho: "/schema_version", mensagem: 'deveria ser "1.0" ou "1.1"; o documento traz "2.0"' });
  });

  it("a projeção 1.0 do documento 1.1 é um documento 1.0 válido", () => {
    const p = REAIS["demo-python-1.1-projecao"]!();
    expect(p.schema_version).toBe("1.0");
    expect(validarDocumento(p).ok).toBe(true);
  });
});
