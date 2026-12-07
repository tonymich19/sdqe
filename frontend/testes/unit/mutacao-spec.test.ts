// M4.4 Specification Mutation Report: critérios da spec docs/dashboard/m4/m4.4/requisitos.md (CA-001 a CA-033).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it } from "vitest";
import { fecharPainel } from "../../src/painel-lateral";
import { validarDocumento } from "../../src/validar";
import { demoPythonV11, REPO, revisaoM1, simulado, type Doc } from "../variantes";
import { VARIANTES_MUTACAO_SPEC as V, XSS } from "../variantes-mutacao-spec";
import { $, $$, divergencias, montar, numerosSemCampo, texto } from "./apoio";

const R = "#/mutacao-spec";
const txt = (el: Element | null | undefined) => (el?.textContent ?? "").replace(/\s+/g, " ").trim();
const linhas = () => $$("#tabela-mutantes-spec tbody tr[data-item]").map((tr) => tr.dataset.item);
const linha = (id: string) => $$("#tabela-mutantes-spec tr[data-item]").find((tr) => tr.dataset.item === id)!;
const col = (id: string, c: string) => txt(linha(id).querySelector(`[data-coluna="${c}"]`));
const contagem = (k: string) => txt($(`[data-contagem="${k}"] [data-campo]`));
const painel = () => $("#painel-lateral");
const abrir = (id: string) => linha(id).querySelector<HTMLElement>("[data-painel-de]")!.click();
const SEM10 = "Detalhe não disponibilizado no documento (contrato 1.0).";
const ids = (d: Doc) => d.indicators.specification_mutation_score.items.map((x: Doc) => x.id) as string[];
const LACUNA = "Possível lacuna nos testes — requer investigação";
const ALEGACAO = "Equivalência alegada pela IA, pendente de decisão humana: não conta como Equivalent.";

beforeEach(() => fecharPainel(false));

describe("variantes do M4.4 são válidas no schema", () => {
  for (const [nome, f] of Object.entries(V)) {
    it(nome, () => {
      const r = validarDocumento(f());
      expect(r.ok ? [] : r.problemas).toEqual([]);
    });
  }
});

describe("regras comuns (RF-000)", () => {
  const docs: Record<string, () => Doc> = { simulado, "demo-python-1.1": demoPythonV11, "revisao-m1-1.1": revisaoM1, ...V };
  for (const [nome, f] of Object.entries(docs)) {
    it(`CA-001: ${nome}`, () => {
      const doc = f();
      montar(doc, R);
      expect($("#relatorio-mutacao-spec")).not.toBeNull();
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    });
  }
  it("CA-002: a rota reaproveita os blocos comuns; o Quality Report usa o mesmo bloco de operadores", () => {
    const fonte = readFileSync(join(REPO, "frontend", "src", "telas", "mutacao-spec.ts"), "utf8");
    const imp = fonte.match(/import \{([^}]*)\} from "\.\/relatorio"/)?.[1] ?? "";
    for (const nome of ["resumo", "contagens", "porOperador", "motivos", "barraFiltros", "tabela", "abrirItem"]) {
      expect(imp).toMatch(new RegExp(`\\b${nome}\\b`));
      expect(fonte).not.toMatch(new RegExp(`function ${nome}\\(`));
    }
    const q = readFileSync(join(REPO, "frontend", "src", "telas", "qualidade.ts"), "utf8");
    expect(q.match(/import \{([^}]*)\} from "\.\/relatorio"/)?.[1]).toMatch(/\bporOperador\b/);
    expect(q).not.toMatch(/function porOperador\(/);
  });
  it("CA-003: faixa de simulado e marcador de origem", () => {
    montar(demoPythonV11(), R);
    expect(texto("#relatorio-mutacao-spec")).toMatch(/Dados simulados/);
    expect($('[data-resumo="specification_mutation_score"] [data-estado-de$="/data_origin"]')!.dataset.estado).toBe("simulado");
  });
});

describe("explicação (RF-001)", () => {
  it("CA-004: definições, sete estados e link para a mutação de código", () => {
    montar(demoPythonV11(), R);
    const b = $('[data-bloco="explicacao"]')!;
    expect(txt(b)).toContain("Mutação de código altera o programa e verifica se os testes percebem a mudança.");
    expect(txt(b)).toContain("Mutação de especificação altera o texto de um critério, aplica uma implementação experimental que obedece à regra mutada e roda os mesmos testes, sem mudar nenhum resultado esperado.");
    expect($$('[data-bloco="explicacao"] [data-estado-explicado]').map((e) => e.dataset.estadoExplicado)).toEqual(["Killed", "Survived", "Invalid", "Equivalent", "Indeterminado", "Não medido", "sem_classificacao"]);
    expect(txt(b.querySelector('[data-estado-explicado="Equivalent"]')!.nextElementSibling)).toBe("só por decisão humana");
    expect(b.querySelector('a[href="#/qualidade?indicador=code_mutation_score"]')).not.toBeNull();
  });
  it("CA-005: visível também sem execução", () => {
    montar(revisaoM1(), R);
    expect($('[data-bloco="explicacao"]')).not.toBeNull();
  });
});

describe("resumo (RF-002)", () => {
  it("CA-006: demo Python", () => {
    montar(demoPythonV11(), R);
    const r = $('[data-resumo="specification_mutation_score"]')!;
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("N/A");
    expect(txt(r)).toContain("sem_mutantes_pontuaveis");
    expect(txt(r)).toContain("nenhum mutante Killed ou Survived");
    expect(txt(r)).toContain("spec_sha256");
    expect(txt(r.querySelector('[data-campo$="/secondary_metrics/0/display"]'))).toBe("100,0%");
    expect(txt(r.querySelector('[data-campo$="/secondary_metrics/1/display"]'))).toBe("0,0%");
    const esperado = { killed: 0, survived: 0, invalid: 9, equivalent: 0, indeterminate: 0, not_measured: 1, unclassified: 0, total: 10 };
    for (const [k, v] of Object.entries(esperado)) expect(contagem(k)).toBe(String(v));
  });
  it("CA-007: suite_experimental", () => {
    montar(demoPythonV11(), R);
    expect(txt($('[data-motivos="specification_mutation_score"] [data-code="suite_experimental"]'))).toContain("mutação medida com suíte experimental");
  });
  it("CA-008: tabela acessível do gráfico", () => {
    montar(demoPythonV11(), R);
    const t = $('[data-tabela-grafico="specification_mutation_score"]')!;
    expect(Array.from(t.querySelectorAll<HTMLElement>("[data-campo]")).map((e) => e.dataset.campo!.split("/").pop())).toEqual(["killed", "survived", "invalid", "equivalent", "indeterminate", "not_measured", "unclassified"]);
    expect($("#grafico-mutacao-spec")).not.toBeNull();
  });
  it("CA-009: variante com estados adicionais", () => {
    const doc = V["estados-mutacao"]!();
    montar(doc, R);
    const r = $('[data-resumo="specification_mutation_score"]')!;
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("50,0%");
    expect(txt(r.querySelector('[data-campo$="/metric/numerator"]'))).toBe("1");
    expect(txt(r.querySelector('[data-campo$="/metric/denominator"]'))).toBe("2");
    expect(txt($('[data-motivos="specification_mutation_score"] [data-code="sobreviventes"]'))).toContain(ids(doc)[1]!);
  });
  it("CA-010: revisão do M1 sem execução", () => {
    montar(revisaoM1(), R);
    const r = $('[data-resumo="specification_mutation_score"]')!;
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("N/A");
    expect(txt(r)).toContain("Sem dados");
    expect(txt(r)).toContain("sem_execucao");
    expect(texto('[data-bloco="mutantes"] [data-texto-vazio]')).toBe("O documento não traz itens para este indicador.");
  });
});

describe("estados por operador (RF-003)", () => {
  const cel = (op: string, k: string) => txt($(`#tabela-operadores-spec tr[data-operador="${op}"] [data-campo$="/${k}"]`));
  it("CA-011: demo Python", () => {
    montar(demoPythonV11(), R);
    expect($$("#tabela-operadores-spec tbody tr").map((t) => t.dataset.operador)).toEqual(["inversao_booleana", "remocao_condicao"]);
    expect(cel("inversao_booleana", "invalid")).toBe("5");
    expect(cel("inversao_booleana", "total")).toBe("5");
    expect(cel("remocao_condicao", "invalid")).toBe("4");
    expect(cel("remocao_condicao", "not_measured")).toBe("1");
    expect($('#tabela-operadores-spec [data-campo]')!.dataset.campo).toMatch(/^\/indicators\/specification_mutation_score\/breakdown\/by_operator\//);
  });
  it("CA-012: 1.0", () => {
    montar(simulado(), R);
    expect(txt($('[data-bloco="operadores"] .card-body'))).toBe(SEM10);
  });
  it("CA-013: o Code Mutation do Quality Report continua com a mesma tabela", () => {
    montar(demoPythonV11(), "#/qualidade?indicador=code_mutation_score");
    const t = $("#tabela-operadores")!;
    expect(t).not.toBeNull();
    expect(t.querySelector<HTMLElement>("[data-campo]")!.dataset.campo).toMatch(/^\/indicators\/code_mutation_score\/breakdown\/by_operator\//);
  });
});

describe("tabela de mutantes (RF-004)", () => {
  it("CA-014: dez mutantes na ordem", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    expect(linhas()).toEqual(ids(doc));
    ids(doc).forEach((id, i) => expect(col(id, "estado")).toBe(i < 9 ? "Invalid" : "Não medido"));
  });
  it("CA-015: linha do primeiro mutante", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    const d = doc.indicators.specification_mutation_score.items[0].detail;
    const id = ids(doc)[0]!;
    expect(col(id, "requisito")).toBe("RF-001");
    expect(col(id, "criterio")).toBe("CA-001");
    expect(linha(id).querySelector('[data-coluna="criterio"] a')!.getAttribute("href")).toBe("#/rastreabilidade?item=CA-001");
    expect(col(id, "operador")).toBe("inversao_booleana");
    expect(col(id, "alteracao")).toContain(d.original_text);
    expect(col(id, "alteracao")).toContain(d.mutated_text);
    expect(col(id, "alteracao")).toContain("'recusada' invertido para 'aceita'");
    expect(col(id, "testes")).toBe("lista vazia na fonte");
    expect(col(id, "observacao")).toBe("sem_implementacao");
  });
  it("CA-016: Survived com alegação da IA", () => {
    const doc = V["estados-mutacao"]!();
    montar(doc, R);
    const c = col(ids(doc)[1]!, "estado");
    expect(c).toContain("Survived");
    expect(c).toContain(LACUNA);
    expect(c).toContain(ALEGACAO);
    expect(linha(ids(doc)[1]!).querySelector<HTMLElement>("[data-estado]")!.dataset.estado).toBe("Survived");
  });
  it("CA-017: Killed, Equivalent, Indeterminado e sem_classificacao", () => {
    const doc = V["estados-mutacao"]!();
    montar(doc, R);
    const [a, , c, d, e] = ids(doc);
    expect(col(a!, "estado")).toBe("Killed");
    expect(col(a!, "testes")).toBe(doc.indicators.test_pass_rate.items[0].id);
    expect(col(c!, "estado")).toBe("Equivalent");
    expect(col(c!, "observacao")).toContain("pessoa-revisora");
    expect(col(d!, "estado")).toBe("Indeterminado");
    expect(col(e!, "estado")).toBe("sem_classificacao");
    expect(col(e!, "observacao")).toContain("Revisão humana necessária");
  });
  it("CA-018: 1.0", () => {
    const doc = simulado();
    montar(doc, R);
    expect(linhas()).toEqual(ids(doc));
    for (const c of ["requisito", "criterio", "operador", "alteracao", "testes", "observacao"]) expect(col(ids(doc)[0]!, c)).toBe(SEM10);
    expect(col(ids(doc)[0]!, "estado")).toBe("Invalid");
  });
});

describe("filtros e painel (RF-005)", () => {
  it("CA-019: estado Não medido", () => {
    const doc = demoPythonV11();
    montar(doc, `${R}?estado=N%C3%A3o%20medido`);
    expect(linhas()).toEqual([ids(doc)[9]]);
  });
  it("CA-020: NaoMedido ignorado", () => {
    montar(demoPythonV11(), `${R}?estado=NaoMedido`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado)).toEqual(["estado=NaoMedido"]);
  });
  it("CA-021: operador", () => {
    const doc = demoPythonV11();
    montar(doc, `${R}?operador=remocao_condicao`);
    expect(linhas()).toEqual(doc.indicators.specification_mutation_score.items.filter((x: Doc) => x.detail.operator === "remocao_condicao").map((x: Doc) => x.id));
    expect(linhas()).toHaveLength(5);
  });
  it("CA-022: requisito e critério", () => {
    const doc = demoPythonV11();
    montar(doc, `${R}?requisito=RF-003`);
    expect(linhas()).toEqual([ids(doc)[9]]);
    montar(doc, `${R}?criterio=CA-001`);
    expect(linhas()).toEqual([ids(doc)[0], ids(doc)[2]]);
  });
  it("CA-023: busca nos textos", () => {
    const doc = demoPythonV11();
    montar(doc, `${R}?busca=FRETE`);
    expect(linhas()).toEqual(ids(doc).slice(4, 9));
  });
  it("CA-024: ordem por estado", () => {
    const doc = V["estados-mutacao"]!();
    montar(doc, `${R}?ordem=estado`);
    const est = linhas().map((id) => linha(id!).querySelector<HTMLElement>("[data-estado]")!.dataset.estado);
    const ordem = ["Killed", "Survived", "Invalid", "Equivalent", "Indeterminado", "Não medido", "sem_classificacao"];
    expect(est).toEqual([...est].sort((a, b) => ordem.indexOf(a!) - ordem.indexOf(b!)));
    expect(est[0]).toBe("Killed");
    expect(est.at(-1)).toBe("sem_classificacao");
  });
  it("CA-025: filtros de detalhe ignorados em 1.0", () => {
    montar(simulado(), `${R}?operador=inversao_booleana&requisito=RF-001`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado).sort()).toEqual(["operador=inversao_booleana", "requisito=RF-001"]);
  });
  it("CA-026: escolher Invalid muda o hash; Limpar filtros", () => {
    const p = montar(demoPythonV11(), R);
    const sel = $("#filtro-estado-sm") as HTMLSelectElement;
    sel.value = "Invalid";
    sel.dispatchEvent(new Event("change"));
    expect(window.location.hash).toContain("estado=Invalid");
    p.render(false);
    expect(linhas()).toHaveLength(9);
    expect($('[data-bloco="mutantes"] a[data-limpar]')!.getAttribute("href")).toBe("#/mutacao-spec");
  });
  it("CA-027: painel do primeiro mutante", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    abrir(ids(doc)[0]!);
    const f = painel()!.querySelector('[data-fonte="mutante"]')!;
    for (const c of ["operator", "original_text", "mutated_text"]) expect(f.querySelector(`[data-detalhe="${c}"]`)).not.toBeNull();
    const ev = f.querySelector("[data-evidencia]")!;
    expect(txt(ev)).toContain("/spec_mutation");
    expect(txt(ev)).toContain("/mutants/0");
    expect(divergencias(doc)).toEqual([]);
  });
  it("CA-028: painel em 1.0", () => {
    const doc = simulado();
    montar(doc, R);
    abrir(ids(doc)[0]!);
    expect(txt(painel())).toContain(SEM10);
    expect(painel()!.querySelectorAll("[data-evidencia]")).toHaveLength(doc.indicators.specification_mutation_score.items[0].evidence.length);
  });
  it("CA-029: item no hash e Esc", () => {
    const doc = demoPythonV11();
    const id = ids(doc)[9]!;
    montar(doc, `${R}?item=${encodeURIComponent(id)}`);
    expect(texto("#painel-titulo")).toBe(`Detalhe de ${id}`);
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(painel()).toBeNull();
    expect(document.activeElement).toBe(linha(id).querySelector("[data-painel-de]"));
  });
  it("CA-030: evidência quebrada", () => {
    const doc = V["evidencia-quebrada-mutacao"]!();
    montar(doc, R);
    const r = $('[data-resumo="specification_mutation_score"]')!;
    expect(txt(r)).toContain("Integridade da evidência não confirmada.");
    expect(r.dataset.estado).toBe(String(doc.indicators.specification_mutation_score.classification));
    abrir(ids(doc)[0]!);
    expect(txt(painel()!.querySelector('[data-evidencia="ev-inexistente"]'))).toBe("Referência quebrada: ev-inexistente");
  });
  it("CA-036 (unidade): texto hostil literal", () => {
    const doc = V.xss!();
    montar(doc, R);
    expect(col(ids(doc)[0]!, "alteracao")).toContain(XSS);
    abrir(ids(doc)[0]!);
    expect(document.querySelector("#conteudo img, #painel-lateral img")).toBeNull();
  });
});

describe("navegação (RF-006)", () => {
  it("CA-031: atalho do Overview", () => {
    const doc = simulado();
    montar(doc);
    const href = $('[data-atalho="specification_mutation_score"] .small-box-footer')!.getAttribute("href")!;
    expect(href).toBe("#/mutacao-spec?estado=Survived");
    montar(doc, href);
    expect(texto('[data-bloco="mutantes"] [data-texto-vazio]')).toBe("Nenhum item corresponde aos filtros.");
  });
  it("CA-032: Abrir relatório e barra lateral", () => {
    const doc = demoPythonV11();
    montar(doc);
    const a = $$('[data-indicador="specification_mutation_score"] a').find((x) => x.textContent?.includes("Abrir relatório"))!;
    expect(a.getAttribute("href")).toBe("#/mutacao-spec");
    montar(doc, R);
    expect($('#navigation a[data-rota="mutacao-spec"]')!.getAttribute("aria-current")).toBe("page");
    expect($$("#relatorio-mutacao-spec a").some((x) => x.getAttribute("href") === "#/rastreabilidade")).toBe(true);
  });
  it("CA-033 (atualizado no M4.6): #/quality-gate abre o relatório do gate, não este", () => {
    montar(demoPythonV11(), "#/quality-gate");
    expect($("#relatorio-mutacao-spec")).toBeNull();
    expect($("#relatorio-quality-gate")).not.toBeNull();
  });
});
