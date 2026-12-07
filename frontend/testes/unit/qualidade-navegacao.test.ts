// M4.1 RF-007 (navegação a partir do Overview) e gráficos do relatório com Chart falso.
import { afterEach, describe, expect, it } from "vitest";
import { desenharGraficosQualidade } from "../../src/graficos";
import { demoPythonV11, simulado, type Doc } from "../variantes";
import { $, $$, montar } from "./apoio";

const seguir = (sel: string, doc: Doc) => {
  const href = $(sel)!.getAttribute("href")!;
  montar(doc, href);
  return href;
};
const ids = (t: string) => $$(`#${t} tbody tr`).map((tr) => tr.dataset.item);
const secoes = () => $$("[data-secao]").map((s) => s.dataset.secao);

describe("atalhos e cards do Overview levam ao Quality Report (RF-007)", () => {
  it("CA-065: Investigar alertas da spec", () => {
    const doc = demoPythonV11();
    montar(doc);
    expect(seguir('[data-atalho="specification_quality"] .small-box-footer', doc)).toBe("#/qualidade?indicador=specification_quality&tipo=alerta");
    expect(secoes()).toEqual(["specification_quality"]);
  });
  it("CA-066: atalho de não conformidade", () => {
    const doc = simulado();
    montar(doc);
    seguir('[data-atalho="specification_compliance"] .small-box-footer', doc);
    expect(ids("tabela-criterios")).toEqual(["CA-002", "CA-004", "CA-005"]);
  });
  it("CA-067: Ver sobreviventes", () => {
    const doc = demoPythonV11();
    montar(doc);
    seguir('[data-atalho="code_mutation_score"] .small-box-footer', doc);
    expect(ids("tabela-mutantes")).toEqual(["app/estoque.py:5:23:comparador:>->>=", "app/estoque.py:5:25:limite_numerico:0->1"]);
  });
  for (const ind of ["specification_quality", "specification_compliance", "code_mutation_score"]) {
    it(`CA-068: Abrir relatório de ${ind}`, () => {
      const doc = demoPythonV11();
      montar(doc);
      const a = $$(`[data-indicador="${ind}"] a`).find((x) => x.textContent?.includes("Abrir relatório"))!;
      montar(doc, a.getAttribute("href")!);
      expect(secoes()).toEqual([ind]);
    });
  }
});

describe("gráficos do relatório (CA-030, CA-038)", () => {
  afterEach(() => {
    delete (globalThis as { Chart?: unknown }).Chart;
  });
  it("barras com counts na ordem da spec; nada sem Chart global", () => {
    const doc = demoPythonV11();
    montar(doc, "#/qualidade");
    expect(desenharGraficosQualidade(doc)).toBe(0);
    const configs: { id: string; cfg: any }[] = [];
    (globalThis as { Chart?: unknown }).Chart = class {
      constructor(el: HTMLCanvasElement, cfg: unknown) {
        configs.push({ id: el.id, cfg });
      }
      destroy() {}
    };
    expect(desenharGraficosQualidade(doc)).toBe(2);
    const cm = configs.find((c) => c.id === "grafico-qualidade-cm")!.cfg;
    const c = doc.indicators.code_mutation_score.counts;
    expect(cm.data.datasets[0].data).toEqual(["killed", "survived", "invalid", "equivalent", "indeterminate", "not_measured", "unclassified"].map((k) => c[k]));
    expect(cm.data.labels[0]).toBe(`Killed: ${c.killed}`);
    const sc = configs.find((x) => x.id === "grafico-qualidade-sc")!.cfg;
    expect(sc.data.datasets[0].data).toHaveLength(6);
  });
});
