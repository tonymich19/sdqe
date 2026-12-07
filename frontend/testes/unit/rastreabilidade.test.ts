// M4.2 Traceability Matrix: critérios da spec docs/dashboard/m4/m4.2/requisitos.md (CA-001 a CA-039).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it } from "vitest";
import { fecharPainel } from "../../src/painel-lateral";
import { validarDocumento } from "../../src/validar";
import { demoPythonV11, REPO, revisaoM1, simulado, type Doc } from "../variantes";
import { VARIANTES_RASTREABILIDADE as V, XSS } from "../variantes-rastreabilidade";
import { $, $$, divergencias, montar, numerosSemCampo, texto } from "./apoio";

const R = "#/rastreabilidade";
const txt = (el: Element | null | undefined) => (el?.textContent ?? "").replace(/\s+/g, " ").trim();
const linhas = () => $$("#tabela-matriz tbody tr[data-item]").map((tr) => tr.dataset.item);
const grupos = () => $$("#tabela-matriz tbody tr[data-grupo]").map((tr) => tr.dataset.grupo);
const linha = (id: string) => $$("#tabela-matriz tr[data-item]").find((tr) => tr.dataset.item === id)!;
const col = (id: string, c: string) => txt(linha(id).querySelector(`[data-coluna="${c}"]`));
const contagem = (k: string) => txt($(`[data-contagem="${k}"] [data-campo]`));
const painel = () => $("#painel-lateral");
const abrir = (id: string) => linha(id).querySelector<HTMLElement>("[data-painel-de]")!.click();
const SEM10 = "Detalhe não disponibilizado no documento (contrato 1.0).";

beforeEach(() => fecharPainel(false));

describe("variantes do M4.2 são válidas no schema", () => {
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
      expect($("#relatorio-rastreabilidade")).not.toBeNull();
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    });
  }
  it("CA-002: a rota reaproveita os blocos comuns do M4.1", () => {
    const fonte = readFileSync(join(REPO, "frontend", "src", "telas", "rastreabilidade.ts"), "utf8");
    const imp = fonte.match(/import \{([^}]*)\} from "\.\/relatorio"/)?.[1] ?? "";
    for (const nome of ["resumo", "contagens", "barraFiltros", "tabela", "corpoItem"]) {
      expect(imp).toMatch(new RegExp(`\\b${nome}\\b`));
      expect(fonte).not.toMatch(new RegExp(`function ${nome}\\(`));
    }
  });
  it("CA-003: aviso de que teste associado não comprova conformidade", () => {
    montar(demoPythonV11(), R);
    expect(texto('[data-aviso="associado"]')).toBe("Teste associado não comprova conformidade: o estado de conformidade de cada critério está na coluna Conformidade e no Quality Report.");
  });
  it("CA-004: faixa de simulado e marcador de origem", () => {
    montar(demoPythonV11(), R);
    expect(texto("#relatorio-rastreabilidade")).toMatch(/Dados simulados/);
    expect($('[data-resumo="requirement_coverage"] [data-estado-de$="/data_origin"]')!.dataset.estado).toBe("simulado");
  });
});

describe("resumo (RF-001)", () => {
  it("CA-005: simulado do M2", () => {
    montar(simulado(), R);
    const r = $('[data-resumo="requirement_coverage"]')!;
    expect(txt(r.querySelector(".sdqe-selo"))).toBe("Crítico");
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("83,3%");
    expect(txt(r.querySelector('[data-campo$="/metric/numerator"]'))).toBe("5");
    expect(txt(r.querySelector('[data-campo$="/metric/denominator"]'))).toBe("6");
    expect(txt(r.querySelector('[data-campo$="/secondary_metrics/0/display"]'))).toBe("33,3%");
    const esperado = { covered: 5, partial: 0, without_test: 1, blocked: 0, manual: 0, not_measured: 0, reviewed: 2, eligible: 6 };
    for (const [k, v] of Object.entries(esperado)) expect(contagem(k)).toBe(String(v));
  });
  it("CA-006: sem counts.exception, nenhuma contagem de exceção", () => {
    montar(simulado(), R);
    expect($('[data-contagem="exception"]')).toBeNull();
  });
  it("CA-007: motivos da demo Python", () => {
    montar(demoPythonV11(), R);
    const m = $('[data-motivos="requirement_coverage"]')!;
    expect(txt(m.querySelector('[data-code="criterio_sem_teste"]'))).toContain("CA-005");
    const exp = txt(m.querySelector('[data-code="evidencia_experimental"]'));
    for (const n of ["001", "002", "003", "004", "006"]) expect(exp).toContain(`CA-${n}`);
  });
  it("CA-008: tabela acessível do gráfico", () => {
    montar(simulado(), R);
    const t = $('[data-tabela-grafico="requirement_coverage"]')!;
    expect(Array.from(t.querySelectorAll<HTMLElement>("[data-campo]")).map((e) => e.dataset.campo!.split("/").pop())).toEqual([
      "covered",
      "partial",
      "without_test",
      "blocked",
      "manual",
      "not_measured",
    ]);
    expect($("#grafico-rastreabilidade")).not.toBeNull();
  });
  it("CA-009: testes sem critério copiados de test_pass_rate", () => {
    montar(demoPythonV11(), R);
    const b = $('[data-bloco="sem-criterio"]')!;
    expect(b.querySelector<HTMLElement>("[data-campo]")!.dataset.campo).toBe("/indicators/test_pass_rate/counts/without_criterion");
    expect(txt(b.querySelector("[data-campo]"))).toBe("0");
  });
  it("CA-010: revisão do M1 sem cobertura medida", () => {
    montar(revisaoM1(), R);
    const r = $('[data-resumo="requirement_coverage"]')!;
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("N/A");
    expect(txt(r)).toContain("Sem dados");
    expect(txt(r)).toContain("sem_execucao");
    expect(txt(r)).toContain("nenhuma execução produziu este indicador");
    expect(texto('[data-bloco="matriz"] [data-texto-vazio]')).toBe("O documento não traz itens para este indicador.");
  });
});

describe("matriz (RF-002)", () => {
  it("CA-011: seis critérios na ordem, grupos por requisito sem número", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    expect(linhas()).toEqual(doc.indicators.requirement_coverage.items.map((x: Doc) => x.id));
    expect(grupos()).toEqual(["RF-001", "RF-002", "RF-003"]);
    for (const g of $$("#tabela-matriz tr[data-grupo]")) {
      const it = doc.indicators.requirement_coverage.items.find((x: Doc) => x.detail.requirement_id === g.dataset.grupo);
      expect(txt(g)).toContain(it.detail.requirement_title);
      expect(txt(g).replace(g.dataset.grupo!, "")).not.toMatch(/\d/);
    }
  });
  it("CA-012: linha do item 001", () => {
    montar(demoPythonV11(), R);
    expect(col("CA-001", "texto")).toBe("Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.");
    expect(col("CA-001", "estado")).toBe("Coberto");
    expect(col("CA-001", "testes")).toBe("test_ca_001_recusa_reserva_acima_do_estoque · passou");
    expect(col("CA-001", "extensao")).toBe("integral");
  });
  it("CA-013: linha do item 005", () => {
    montar(demoPythonV11(), R);
    expect(col("CA-005", "estado")).toBe("Sem teste");
    expect(col("CA-005", "testes")).toBe("lista vazia na fonte");
    expect(col("CA-005", "relacao")).toBe("N/A");
  });
  it("CA-014: relação confirmada x inferida", () => {
    montar(simulado(), R);
    const a = linha("CA-001").querySelector<HTMLElement>('[data-coluna="relacao"]')!;
    expect(a.querySelector("[data-relacao]")!.getAttribute("data-relacao")).toBe("confirmada");
    expect(txt(a)).toContain("aprovado_humano");
    expect(txt(a)).toContain("revisada");
    const b = linha("CA-003").querySelector<HTMLElement>('[data-coluna="relacao"]')!;
    expect(b.querySelector("[data-relacao]")!.getAttribute("data-relacao")).toBe("inferida");
    expect(txt(b)).toContain("experimental");
  });
  it("CA-015: 1.0 sem grupos e com o texto do 1.0", () => {
    montar(simulado(), R);
    expect(grupos()).toEqual([]);
    for (const c of ["texto", "testes", "extensao", "abertas", "excecao"]) expect(col("CA-002", c)).toBe(SEM10);
  });
  it("CA-016: estados de cobertura, roteiro manual e exceção", () => {
    const doc = V["estados-cobertura"]!();
    montar(doc, R);
    expect(col("CA-004", "estado")).toBe("Parcialmente coberto");
    expect(col("CA-004", "abertas")).toBe("valor exato do limite");
    expect(col("CA-006", "estado")).toBe("Bloqueado por Critical");
    expect(col("CA-005", "estado")).toBe("Avaliação humana");
    expect(col("CA-005", "testes")).toContain("manual/roteiro-005.md");
    expect(col("CA-005", "testes")).toContain("pendente");
    expect(col("CA-002", "excecao")).toBe("Liberado por exceção humana: não é comprovação de conformidade.");
    expect(linha("CA-002").querySelector<HTMLElement>('[data-coluna="estado"] [data-estado]')!.dataset.estado).toBe("coberto");
  });
  it("CA-017: conformidade copiada de specification_compliance com link", () => {
    montar(simulado(), R);
    expect(col("CA-002", "conformidade")).toBe("Não conformidade confirmada");
    expect(col("CA-004", "conformidade")).toBe("Falha em investigação");
    expect(linha("CA-002").querySelector('[data-coluna="conformidade"] a')!.getAttribute("href")).toBe("#/qualidade?indicador=specification_compliance&item=CA-002");
  });
  it("CA-018: sem item de conformidade mostra —", () => {
    montar(V["sem-conformidade"]!(), R);
    expect(col("CA-003", "conformidade")).toBe("—");
  });
});

describe("testes sem critério (RF-003)", () => {
  it("CA-019: demo Python", () => {
    montar(demoPythonV11(), R);
    expect(texto('[data-bloco="sem-criterio"]')).toContain("O documento não traz testes sem critério.");
  });
  it("CA-020: variante com um teste sem critério", () => {
    const doc = V["teste-sem-criterio"]!();
    montar(doc, R);
    const t = doc.indicators.test_pass_rate.items[4];
    const tr = $$("#tabela-sem-criterio tbody tr");
    expect(tr.map((x) => x.dataset.item)).toEqual([t.id]);
    expect(txt(tr[0])).toContain(t.detail.name);
    expect(txt(tr[0])).toContain("tests/test_extra.py");
    expect(txt(tr[0])).toContain(t.state);
  });
  it("CA-021: 1.0 mostra a contagem e o aviso", () => {
    montar(simulado(), R);
    const b = texto('[data-bloco="sem-criterio"]');
    expect(b).toContain("O documento não traz os critérios de cada teste (contrato 1.0); a lista está no artefato de execução.");
    expect($('[data-bloco="sem-criterio"] [data-campo="/indicators/test_pass_rate/counts/without_criterion"]')).not.toBeNull();
  });
});

describe("rastreabilidade humana (RF-004)", () => {
  it("CA-022: marcador na coluna Relação", () => {
    montar(V["rastreabilidade-humana"]!(), R);
    expect(col("CA-002", "relacao")).toContain("registro humano usado no estado");
    expect(col("CA-001", "relacao")).not.toContain("registro humano");
  });
  it("CA-023: usada x histórico no painel", () => {
    montar(V["rastreabilidade-humana"]!(), R);
    abrir("CA-002");
    const b = painel()!.querySelector('[data-bloco="rastreabilidade-humana"]')!;
    const u = b.querySelector('[data-bloco="usadas"]')!;
    const h = b.querySelector('[data-bloco="historico"]')!;
    expect(u.querySelectorAll("[data-entrada]")).toHaveLength(1);
    expect(txt(u)).toContain("pessoa-revisora");
    expect(h.querySelectorAll("[data-entrada]")).toHaveLength(1);
    expect(txt(h)).toContain("desatualizado");
  });
  it("CA-024: lista vazia na fonte", () => {
    montar(demoPythonV11(), R);
    abrir("CA-001");
    expect(txt(painel()!.querySelector('[data-bloco="rastreabilidade-humana"]'))).toContain("lista vazia na fonte");
  });
});

describe("filtros (RF-005)", () => {
  it("CA-025: estado=sem_teste", () => {
    montar(simulado(), `${R}?estado=sem_teste`);
    expect(linhas()).toEqual(["CA-005"]);
  });
  it("CA-026: requisito", () => {
    montar(demoPythonV11(), `${R}?requisito=RF-002`);
    expect(linhas()).toEqual(["CA-003", "CA-004", "CA-006"]);
    expect(grupos()).toEqual(["RF-002"]);
  });
  it("CA-027: relação confirmada", () => {
    montar(simulado(), `${R}?relacao=confirmada`);
    expect(linhas()).toEqual(["CA-001", "CA-002"]);
  });
  it("CA-028: busca sem diferença de maiúsculas", () => {
    const doc = demoPythonV11();
    montar(doc, `${R}?busca=FRETE`);
    const esperado = doc.indicators.requirement_coverage.items.filter((x: Doc) => /frete/i.test(x.detail.text)).map((x: Doc) => x.id);
    expect(esperado.length).toBeGreaterThan(0);
    expect(linhas()).toEqual(esperado);
  });
  it("CA-029: ordem -id", () => {
    montar(demoPythonV11(), `${R}?ordem=-id`);
    const l = linhas();
    expect(l[0]).toBe("CA-006");
    expect(l.at(-1)).toBe("CA-001");
  });
  it("CA-030: valores do M3 e chaves desconhecidas ignorados; requisito ignorado em 1.0", () => {
    montar(demoPythonV11(), `${R}?estado=bloqueado,manual&cor=azul`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado).sort()).toEqual(["cor=azul", "estado=bloqueado", "estado=manual"]);
    montar(simulado(), `${R}?requisito=RF-001`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado)).toEqual(["requisito=RF-001"]);
  });
  it("CA-031: nenhum item e Limpar filtros", () => {
    montar(demoPythonV11(), `${R}?estado=bloqueado_critical`);
    expect(texto('[data-bloco="matriz"] [data-texto-vazio]')).toBe("Nenhum item corresponde aos filtros.");
    expect($('[data-bloco="matriz"] [data-vazio] a[data-limpar]')!.getAttribute("href")).toBe("#/rastreabilidade");
  });
  it("CA-032: escolher Sem teste muda o hash e filtra", () => {
    const p = montar(demoPythonV11(), R);
    const sel = $("#filtro-estado-rc") as HTMLSelectElement;
    sel.value = "sem_teste";
    sel.dispatchEvent(new Event("change"));
    expect(window.location.hash).toContain("estado=sem_teste");
    p.render(false);
    expect(linhas()).toEqual(["CA-005"]);
  });
});

describe("painel (RF-006)", () => {
  it("CA-033: fontes do item 001", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    abrir("CA-001");
    const p = painel()!;
    expect(txt(p.querySelector('[data-fonte="requisito"] [data-detalhe="requirement_id"]'))).toBe("RF-001");
    const ev = p.querySelector('[data-fonte="criterio"] [data-evidencia="ev-174311396d02"]')!;
    expect(txt(ev.querySelector("pre"))).toBe(doc.indicators.requirement_coverage.items[0].detail.text);
    expect(divergencias(doc)).toEqual([]);
  });
  it("CA-034: 1.0", () => {
    const doc = simulado();
    montar(doc, R);
    abrir("CA-002");
    expect(txt(painel())).toContain(SEM10);
    const it = doc.indicators.requirement_coverage.items.find((x: Doc) => x.id === "CA-002");
    expect(painel()!.querySelectorAll("[data-evidencia]")).toHaveLength(it.evidence.length);
  });
  it("CA-035: item no hash e Esc", () => {
    montar(demoPythonV11(), `${R}?item=CA-003`);
    expect(texto("#painel-titulo")).toBe("Detalhe de CA-003");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(painel()).toBeNull();
    expect(document.activeElement).toBe(linha("CA-003").querySelector("[data-painel-de]"));
  });
  it("CA-036: evidência quebrada", () => {
    const doc = V["evidencia-quebrada-cobertura"]!();
    montar(doc, R);
    const r = $('[data-resumo="requirement_coverage"]')!;
    expect(txt(r)).toContain("Integridade da evidência não confirmada.");
    expect(r.dataset.estado).toBe(String(doc.indicators.requirement_coverage.classification));
    abrir("CA-001");
    expect(txt(painel()!.querySelector('[data-evidencia="ev-inexistente"]'))).toBe("Referência quebrada: ev-inexistente");
  });
  it("CA-042 (unidade): texto hostil literal", () => {
    montar(V.xss!(), R);
    expect(col("CA-001", "texto")).toBe(XSS);
    expect(txt($('#tabela-matriz tr[data-grupo="RF-001"]'))).toContain(XSS);
    abrir("CA-001");
    expect(document.querySelector("#conteudo img, #painel-lateral img")).toBeNull();
  });
});

describe("navegação (RF-007)", () => {
  it("CA-037: atalho do Overview", () => {
    const doc = simulado();
    montar(doc);
    const href = $('[data-atalho="requirement_coverage"] .small-box-footer')!.getAttribute("href")!;
    expect(href).toBe("#/rastreabilidade?estado=sem_teste");
    montar(doc, href);
    expect(linhas()).toEqual(["CA-005"]);
  });
  it("CA-038: Abrir a matriz e barra lateral", () => {
    const doc = demoPythonV11();
    montar(doc);
    const a = $$('[data-indicador="requirement_coverage"] a').find((x) => x.textContent?.includes("Abrir a matriz"))!;
    expect(a.getAttribute("href")).toBe("#/rastreabilidade");
    montar(doc, "#/rastreabilidade");
    expect($('#navigation a[data-rota="rastreabilidade"]')!.getAttribute("aria-current")).toBe("page");
  });
  it("CA-039 (atualizado no M4.6): #/quality-gate abre o relatório do gate, não este", () => {
    montar(demoPythonV11(), "#/quality-gate");
    expect($("#relatorio-rastreabilidade")).toBeNull();
    expect($("#relatorio-quality-gate")).not.toBeNull();
  });
});
