// M4.1 RF-000: o Quality Report mostra campos do documento, sem calcular nada.
import { describe, expect, it } from "vitest";
import { REAIS, VALIDAS } from "../variantes";
import { $, $$, divergencias, montar, numerosSemCampo } from "./apoio";

describe("CA-001: todo número exibido no Quality Report é campo do documento", () => {
  for (const [nome, f] of Object.entries({ ...REAIS, ...VALIDAS })) {
    it(nome, () => {
      const doc = f();
      montar(doc, "#/qualidade");
      if ($("#estado-invalido")) return;
      expect($$("[data-secao]").length).toBe(3);
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    });
  }
});
