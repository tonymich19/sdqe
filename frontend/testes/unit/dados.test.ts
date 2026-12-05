// CA-060: dados.js escapado não fecha <script> e devolve o mesmo documento.
import { describe, expect, it } from "vitest";
// @ts-expect-error módulo .mjs do build, sem tipos
import { conteudoDados, jsonSeguro } from "../../scripts/dados.mjs";
import { VALIDAS } from "../variantes";

describe("dados.js", () => {
  it("CA-060: sem </script e com ida e volta exata", () => {
    const d = VALIDAS.xss!();
    const js: string = conteudoDados(d);
    expect(js).not.toMatch(/<\/script/i);
    expect(js).not.toMatch(/[<>&\u2028\u2029]/);
    const json = js.slice(js.indexOf("(") + 1, js.lastIndexOf(")"));
    expect(JSON.parse(json)).toEqual(d);
    expect(jsonSeguro("a<b")).toBe('"a\\u003cb"');
  });
  it("sem documento", () => {
    expect(conteudoDados(null)).not.toContain("SDQE_INDICADORES =");
  });
});
