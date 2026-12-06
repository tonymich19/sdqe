// M4.5 Change Impact Report: critérios da spec docs/dashboard/m4/m4.5/requisitos.md (CA-001 a CA-025, CA-028).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it } from "vitest";
import { fecharPainel } from "../../src/painel-lateral";
import { validarDocumento } from "../../src/validar";
import { demoPythonV11, REPO, revisaoM1, simulado, type Doc } from "../variantes";
import { VARIANTES_IMPACTO as V, XSS } from "../variantes-impacto";
import { $, $$, divergencias, montar, numerosSemCampo, texto } from "./apoio";

const R = "#/impacto";
const txt = (el: Element | null | undefined) => (el?.textContent ?? "").replace(/\s+/g, " ").trim();
const reqs = () => $$("#tabela-requisitos-impacto tbody tr[data-item]").map((tr) => tr.dataset.item);
const crits = () => $$("#tabela-criterios-impacto tbody tr[data-item]").map((tr) => tr.dataset.item);
const linhaC = (id: string) => $$("#tabela-criterios-impacto tr[data-item]").find((tr) => tr.dataset.item === id)!;
const linhaR = (id: string) => $$("#tabela-requisitos-impacto tr[data-item]").find((tr) => tr.dataset.item === id)!;
const colC = (id: string, c: string) => txt(linhaC(id).querySelector(`[data-coluna="${c}"]`));
const colR = (id: string, c: string) => txt(linhaR(id).querySelector(`[data-coluna="${c}"]`));
const resumo = () => $('[data-bloco="resumo-impacto"]')!;
const painel = () => $("#painel-lateral");
const INFERIDA = "Associação inferida pelo SDQE: o arquivo de teste cita o id do critério. Não é dependência comprovada.";
const TESTE = "tests/sdqe/test_sdqe_rf_002.py";

beforeEach(() => fecharPainel(false));

describe("variantes do M4.5 são válidas no schema", () => {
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
      expect($("#relatorio-impacto")).not.toBeNull();
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    });
  }
  it("CA-002: a rota reaproveita os blocos comuns", () => {
    const fonte = readFileSync(join(REPO, "frontend", "src", "telas", "impacto.ts"), "utf8");
    const imp = fonte.match(/import \{([^}]*)\} from "\.\/relatorio"/)?.[1] ?? "";
    for (const nome of ["barraFiltros", "tabela", "seloConformidade", "botaoEvidencia"]) {
      expect(imp).toMatch(new RegExp(`\\b${nome}\\b`));
      expect(fonte).not.toMatch(new RegExp(`function ${nome}\\(`));
    }
  });
  it("CA-003: 1.0 sem impacto", () => {
    montar(simulado(), R);
    expect(texto("#relatorio-impacto")).toContain("O documento não traz impacto de mudança (contrato 1.0).");
    expect($("#tabela-criterios-impacto")).toBeNull();
  });
  it("CA-004: impacto ausente", () => {
    montar(V.ausente!(), R);
    const r = txt(resumo());
    expect(r).toContain("Sem dados");
    expect(r).toContain("sem_impacto");
    expect(r).toContain("nenhuma execução gravou impact.json");
    expect($("#tabela-criterios-impacto")).toBeNull();
  });
});

describe("resumo (RF-001)", () => {
  it("CA-005: demo Python", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    const r = txt(resumo());
    expect(r).toContain("Disponível");
    expect(r).toContain("Atual");
    expect(r).toContain(doc.change_impact.run_id);
    expect(r).toContain("Há mudanças entre as versões comparadas.");
  });
  it("CA-006: revisão do M1 sem mudanças", () => {
    montar(revisaoM1(), R);
    expect(txt(resumo())).toContain("Nenhuma mudança entre as versões comparadas.");
    expect(texto('[data-bloco="requisitos-impacto"]')).toContain("lista vazia na fonte");
    expect(texto('[data-bloco="criterios-impacto"]')).toContain("lista vazia na fonte");
  });
  it("CA-007: versões comparadas sem campos null nos dois lados", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    expect($$("#tabela-versoes tbody tr").map((t) => t.dataset.entrada)).toEqual(["app_sha256", "config_sha256", "spec_path", "spec_sha256", "tests_sha256"]);
    const tr = $('#tabela-versoes tr[data-entrada="spec_sha256"]')!;
    expect(tr.querySelector('[data-campo="/change_impact/detail/previous/spec_sha256"]')!.textContent).toBe(doc.change_impact.detail.previous.spec_sha256);
    expect(tr.querySelector('[data-campo="/change_impact/detail/current/spec_sha256"]')!.textContent).toBe(doc.change_impact.detail.current.spec_sha256);
  });
  it("CA-008: desatualizado", () => {
    montar(V.desatualizado!(), R);
    expect(txt(resumo())).toContain("Desatualizado");
    expect(txt(resumo())).toContain("tests_sha256");
  });
  it("CA-009: evidência quebrada", () => {
    montar(V["evidencia-quebrada-impacto"]!(), R);
    expect(txt(resumo())).toContain("Integridade da evidência não confirmada.");
    resumo().querySelector<HTMLElement>("[data-painel-de]")!.click();
    expect(txt(painel()!.querySelector('[data-evidencia="ev-inexistente"]'))).toBe("Referência quebrada: ev-inexistente");
  });
  it("CA-010 (unidade): evidência do impacto no painel e Esc", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    const b = resumo().querySelector<HTMLElement>("[data-painel-de]")!;
    b.click();
    const id = doc.change_impact.detail.sources[0].evidence[0];
    const ev = painel()!.querySelector(`[data-evidencia="${id}"]`)!;
    expect(txt(ev)).toContain("/impact");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(painel()).toBeNull();
    expect(document.activeElement).toBe(b);
  });
});

describe("requisitos afetados (RF-002)", () => {
  it("CA-011: lista vazia", () => {
    montar(demoPythonV11(), R);
    expect(texto('[data-bloco="requisitos-impacto"]')).toContain("lista vazia na fonte");
    expect($("#tabela-requisitos-impacto")).toBeNull();
  });
  it("CA-012: alterado e adicionado", () => {
    montar(V.mudancas!(), R);
    expect(reqs()).toEqual(["RF-003", "RF-004"]);
    expect(colR("RF-003", "mudanca")).toBe("Alterado");
    expect(colR("RF-003", "campos")).toBe("title");
    expect(colR("RF-003", "testes")).toBe("tests/sdqe/test_sdqe_rf_003.py");
    expect(colR("RF-004", "mudanca")).toBe("Adicionado");
    expect(colR("RF-004", "testes")).toBe("lista vazia na fonte");
  });
});

describe("critérios afetados (RF-003)", () => {
  it("CA-013: critério alterado da demo Python", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    expect(crits()).toEqual(["CA-006"]);
    expect(colC("CA-006", "requisito")).toBe("RF-002");
    expect(colC("CA-006", "mudanca")).toBe("Alterado");
    expect(colC("CA-006", "antes")).toBe("Dado um cliente cadastrado, quando o pedido vale 99, então o frete é cobrado.");
    expect(colC("CA-006", "depois")).toBe("Dado um cliente cadastrado, quando o pedido vale 99,90, então o frete é cobrado.");
    expect(colC("CA-006", "testes")).toBe(TESTE);
    expect(colC("CA-006", "revalidar")).toContain("Revalidar");
    const sc = doc.indicators.specification_compliance.items.findIndex((x: Doc) => x.id === "CA-006");
    expect(linhaC("CA-006").querySelector<HTMLElement>('[data-coluna="revalidar"] [data-estado]')!.dataset.estadoDe).toBe(`/indicators/specification_compliance/items/${sc}/state`);
  });
  it("CA-014: aviso de relação inferida e nome da coluna", () => {
    montar(demoPythonV11(), R);
    expect(texto('[data-bloco="criterios-impacto"] [data-aviso="inferida"]')).toBe(INFERIDA);
    expect($$("#tabela-criterios-impacto thead th").map((t) => txt(t))).toContain("Testes potencialmente impactados");
  });
  it("CA-015: adicionado com lacuna e removido sem link", () => {
    montar(V.mudancas!(), R);
    expect(colC("CA-007", "mudanca")).toBe("Adicionado");
    expect(colC("CA-007", "lacuna")).toBe("Critério sem teste associado: lacuna de cobertura");
    expect(colC("CA-007", "revalidar")).toContain("Revalidar");
    expect(colC("CA-005", "mudanca")).toBe("Removido");
    expect(colC("CA-005", "antes")).toBe("Ao confirmar o pedido, a entrega deve ocorrer em prazo razoável.");
    expect(colC("CA-005", "depois")).toBe("N/A");
    expect(colC("CA-005", "revalidar")).toBe("—");
    expect(linhaC("CA-005").querySelector('[data-coluna="criterio"] a')).toBeNull();
  });
  it("CA-016: link para a matriz", () => {
    montar(demoPythonV11(), R);
    expect(linhaC("CA-006").querySelector('[data-coluna="criterio"] a')!.getAttribute("href")).toBe("#/rastreabilidade?item=CA-006");
  });
});

describe("testes, revalidação e PRD (RF-004)", () => {
  it("CA-017: demo Python", () => {
    montar(demoPythonV11(), R);
    const t = $('[data-bloco="testes-impactados"]')!;
    expect(txt(t)).toContain(TESTE);
    expect(txt(t)).toContain(INFERIDA);
    const r = $('[data-bloco="revalidar"]')!;
    expect(txt(r)).toContain("CA-006");
    expect(r.querySelector("[data-estado]")).not.toBeNull();
    expect(txt($('[data-bloco="prd"]'))).toContain("lista vazia na fonte");
  });
  it("CA-018: regra do PRD", () => {
    montar(V.prd!(), R);
    expect(txt($('[data-bloco="prd"]'))).toContain("R-01");
  });
});

describe("filtros (RF-005)", () => {
  it("CA-019: mudanca=adicionado", () => {
    montar(V.mudancas!(), `${R}?mudanca=adicionado`);
    expect(reqs()).toEqual(["RF-004"]);
    expect(crits()).toEqual(["CA-007"]);
  });
  it("CA-020: requisito=RF-002", () => {
    montar(V.mudancas!(), `${R}?requisito=RF-002`);
    expect(crits()).toEqual(["CA-006"]);
    expect(texto('[data-bloco="requisitos-impacto"] [data-texto-vazio]')).toBe("Nenhum item corresponde aos filtros.");
  });
  it("CA-021: busca", () => {
    montar(demoPythonV11(), `${R}?busca=99,90`);
    expect(crits()).toEqual(["CA-006"]);
  });
  it("CA-022: ignorados", () => {
    montar(demoPythonV11(), `${R}?mudanca=renomeado&cor=azul`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado).sort()).toEqual(["cor=azul", "mudanca=renomeado"]);
    montar(simulado(), `${R}?mudanca=alterado`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado)).toEqual(["mudanca=alterado"]);
  });
  it("CA-023: escolher Removido e Limpar filtros", () => {
    const p = montar(demoPythonV11(), R);
    const sel = $("#filtro-mudanca-ci") as HTMLSelectElement;
    sel.value = "removido";
    sel.dispatchEvent(new Event("change"));
    expect(window.location.hash).toContain("mudanca=removido");
    p.render(false);
    expect(texto('[data-bloco="criterios-impacto"] [data-texto-vazio]')).toBe("Nenhum item corresponde aos filtros.");
    expect($('[data-bloco="criterios-impacto"] a[data-limpar]')!.getAttribute("href")).toBe("#/impacto");
  });
  it("CA-028 (unidade): texto hostil literal", () => {
    montar(V.xss!(), R);
    expect(colC("CA-006", "depois")).toBe(XSS);
    expect(txt($('[data-bloco="testes-impactados"]'))).toContain(XSS);
    expect(document.querySelector("#conteudo img")).toBeNull();
  });
});

describe("navegação (RF-006)", () => {
  it("CA-024: barra lateral e links", () => {
    montar(demoPythonV11(), R);
    expect($('#navigation a[data-rota="impacto"]')!.getAttribute("aria-current")).toBe("page");
    const hrefs = $$("#relatorio-impacto a").map((a) => a.getAttribute("href"));
    expect(hrefs).toContain("#/rastreabilidade");
    expect(hrefs).toContain("#/qualidade");
  });
  it("CA-025 (atualizado no M4.6): #/quality-gate abre o relatório do gate, não este", () => {
    montar(demoPythonV11(), "#/quality-gate");
    expect($("#relatorio-impacto")).toBeNull();
    expect($("#relatorio-quality-gate")).not.toBeNull();
  });
});
