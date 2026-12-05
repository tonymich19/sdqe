import { describe, expect, it } from "vitest";
import { AtributoProibido, h, hrefSeguro, icone } from "../../src/dom";
import { conferirReferencias, quebrasPorIndicador } from "../../src/evidencias";
import { atualidade, origem, percentual } from "../../src/formatar";
import { hrefRota, lerHash } from "../../src/rotas";
import { REAIS, VALIDAS } from "../variantes";

describe("rotas e filtros (RF-010)", () => {
  it("hash vazio e #/overview vão para o Overview", () => {
    expect(lerHash("")).toEqual({ tipo: "rota", nome: "overview", reconhecidos: [], ignorados: [] });
    expect(lerHash("#/overview")).toMatchObject({ tipo: "rota", nome: "overview" });
    expect(lerHash("#/")).toMatchObject({ nome: "overview" });
  });
  it("CA-052: filtro do atalho de cobertura", () => {
    expect(lerHash("#/rastreabilidade?estado=sem_teste")).toEqual({ tipo: "rota", nome: "rastreabilidade", reconhecidos: [["estado", "sem_teste"]], ignorados: [] });
  });
  it("CA-053: reconhecidos e ignorados", () => {
    expect(lerHash("#/execucao?estado=falhou,inexistente&cor=azul")).toEqual({
      tipo: "rota",
      nome: "execucao",
      reconhecidos: [["estado", "falhou"]],
      ignorados: [["estado", "inexistente"], ["cor", "azul"]],
    });
  });
  it("CA-073: rota sem filtros, par sem = e valor vazio", () => {
    expect(lerHash("#/impacto?estado=falhou&x&estado=")).toEqual({
      tipo: "rota",
      nome: "impacto",
      reconhecidos: [],
      ignorados: [["estado", "falhou"], ["x", ""], ["estado", ""]],
    });
  });
  it("CA-074: chave repetida", () => {
    expect(lerHash("#/execucao?estado=falhou&estado=passou")).toMatchObject({ reconhecidos: [["estado", "falhou"], ["estado", "passou"]] });
  });
  it("CA-059: valor decodificado e codificação quebrada", () => {
    expect(lerHash("#/execucao?estado=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E")).toMatchObject({ ignorados: [["estado", "<img src=x onerror=alert(1)>"]] });
    expect(lerHash("#/execucao?estado=%E0%A4%A")).toMatchObject({ ignorados: [["estado", "%E0%A4%A"]] });
    expect(lerHash("#/execucao?a+b=c")).toMatchObject({ ignorados: [["a b", "c"]] });
  });
  it("CA-054: rota desconhecida e nomes herdados de Object", () => {
    expect(lerHash("#/nao-existe")).toEqual({ tipo: "desconhecida", caminho: "nao-existe" });
    expect(lerHash("#/constructor")).toMatchObject({ tipo: "desconhecida" });
    expect(lerHash("#/qualidade?constructor=x")).toMatchObject({ ignorados: [["constructor", "x"]] });
  });
  it("hrefRota monta o filtro", () => {
    expect(hrefRota("execucao", { estado: ["falhou"] })).toBe("#/execucao?estado=falhou");
    expect(hrefRota("impacto")).toBe("#/impacto");
  });
});

describe("dom seguro", () => {
  it("texto entra como texto", () => {
    const el = h("p", { class: "a" }, "<b>x</b>", 3, null, false, undefined, ["y", h("i")]);
    expect(el.textContent).toBe("<b>x</b>3y");
    expect(el.querySelector("b")).toBeNull();
  });
  it("recusa atributos de evento e links externos", () => {
    expect(() => h("a", { onclick: "x" })).toThrow(AtributoProibido);
    expect(() => h("a", { href: "javascript:alert(1)" })).toThrow(AtributoProibido);
    expect(() => h("a", { href: "https://exemplo.com" })).toThrow(AtributoProibido);
    expect(() => h("iframe", { srcdoc: "x" })).toThrow(AtributoProibido);
    expect(h("a", { href: "#/execucao?estado=falhou", hidden: true, title: null }).outerHTML).toBe('<a href="#/execucao?estado=falhou" hidden=""></a>');
  });
  it("hrefSeguro", () => {
    expect(hrefSeguro("./img/logo.svg")).toBe(true);
    expect(hrefSeguro("#/x y")).toBe(false);
    expect(hrefSeguro("../x")).toBe(false);
  });
  it("ícone decorativo", () => expect(icone("bi-x", "a").getAttribute("aria-hidden")).toBe("true"));
});

describe("formatar", () => {
  it("percentual pt-BR com uma casa", () => expect(percentual(66.7)).toBe("66,7%"));
  it("atualidade e origem nulas", () => {
    expect(atualidade(null).texto).toBe("Atualidade não informada");
    expect(origem(null).texto).toBe("Origem não informada");
    expect(origem("nao_declarada").texto).toBe("Origem não declarada");
  });
});

describe("integridade das referências (RF-003)", () => {
  it("CA-019: documentos reais não têm referência quebrada", () => {
    for (const f of Object.values(REAIS)) expect(conferirReferencias(f())).toEqual([]);
  });
  it("CA-020 e CA-021: referências quebradas apontam o caminho", () => {
    const q = conferirReferencias(VALIDAS["evidencia-quebrada"]!());
    expect(q).toContainEqual({ caminho: "/indicators/test_pass_rate/metric/evidence/0", id: "ev-inexistente", alvo: "evidence" });
    expect(q).toContainEqual({ caminho: "/evidence/0/artifact", id: "run-x/inexistente", alvo: "artifacts" });
  });
  it("CA-080: quebras agrupadas por indicador, direto ou pela evidência citada", () => {
    const d = VALIDAS["evidencia-quebrada"]!();
    const m = quebrasPorIndicador(d, conferirReferencias(d));
    expect([...m.keys()].sort()).toEqual(["code_mutation_score", "test_pass_rate"]);
    expect(m.get("test_pass_rate")!.map((q) => q.caminho)).toEqual(["/indicators/test_pass_rate/metric/evidence/0"]);
    expect(m.get("code_mutation_score")!.map((q) => q.caminho)).toEqual(["/evidence/0/artifact"]);
    expect(quebrasPorIndicador(REAIS.simulado!(), [])).toEqual(new Map());
  });
  it("CA-080: evidência sem artifact afeta quem a cita em qualquer campo, sem repetir", () => {
    const d = REAIS.simulado!();
    const id = d.evidence[0]!.id;
    d.evidence[0]!.artifact = "nao/existe";
    d.indicators.specification_quality.reasons[0].evidence = [id, id];
    d.indicators.specification_quality.secondary_metrics = [{ ...d.indicators.test_pass_rate.secondary_metrics[0], evidence: [id] }];
    d.indicators.specification_quality.items = [{ ...d.indicators.test_pass_rate.items[0], evidence: [id] }];
    d.indicators.specification_mutation_score.availability_reason.evidence = [id];
    d.indicators.test_pass_rate.source.complementary = [{ run_id: "r", artifact: d.artifacts[0]!.id, purpose: "p", hashes_checked: [], evidence: [id] }];
    d.indicators.test_pass_rate.critical_history[0].resolution = { kind: "revalidado", run_id: "r", items: [], evidence: [id] };
    const m = quebrasPorIndicador(d, conferirReferencias(d));
    expect(m.get("specification_quality")).toHaveLength(1);
    expect(m.has("specification_mutation_score")).toBe(true);
    expect(m.has("test_pass_rate")).toBe(true);
  });
  it("confere fontes, complementos, motivos e histórico", () => {
    const d = REAIS.simulado!();
    d.indicators.test_pass_rate.source.artifacts = ["x/y"];
    d.indicators.test_pass_rate.source.complementary = [{ run_id: "r", artifact: "a/b", purpose: "p", hashes_checked: [], evidence: ["e1"] }];
    d.indicators.test_pass_rate.reasons[0].evidence = ["e2"];
    d.indicators.test_pass_rate.secondary_metrics[0].evidence = ["e3"];
    d.indicators.test_pass_rate.items[0].evidence = ["e4"];
    d.indicators.specification_mutation_score.availability_reason.evidence = ["e5"];
    d.indicators.test_pass_rate.critical_history[0].resolution = { kind: "revalidado", run_id: "r", items: [], evidence: ["e6"] };
    const ids = conferirReferencias(d).map((q) => q.id);
    expect(ids).toEqual(expect.arrayContaining(["x/y", "a/b", "e1", "e2", "e3", "e4", "e5", "e6"]));
  });
});
