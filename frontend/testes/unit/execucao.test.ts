// M4.3 Test Execution Report: critérios da spec docs/dashboard/m4/m4.3/requisitos.md (CA-001 a CA-037).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it } from "vitest";
import { fecharPainel } from "../../src/painel-lateral";
import { validarDocumento } from "../../src/validar";
import { demoPythonV11, REPO, revisaoM1, simulado, type Doc } from "../variantes";
import { VARIANTES_EXECUCAO as V, XSS } from "../variantes-execucao";
import { $, $$, divergencias, montar, numerosSemCampo, texto } from "./apoio";

const R = "#/execucao";
const txt = (el: Element | null | undefined) => (el?.textContent ?? "").replace(/\s+/g, " ").trim();
const linhas = () => $$("#tabela-testes tbody tr[data-item]").map((tr) => tr.dataset.item);
const linha = (id: string) => $$("#tabela-testes tr[data-item]").find((tr) => tr.dataset.item === id)!;
const col = (id: string, c: string) => txt(linha(id).querySelector(`[data-coluna="${c}"]`));
const contagem = (k: string) => txt($(`[data-contagem="${k}"] [data-campo]`));
const painel = () => $("#painel-lateral");
const abrir = (id: string) => linha(id).querySelector<HTMLElement>("[data-painel-de]")!.click();
const SEM10 = "Detalhe não disponibilizado no documento (contrato 1.0).";
const ids = (d: Doc) => d.indicators.test_pass_rate.items.map((x: Doc) => x.id) as string[];
const T1 = (d: Doc) => ids(d)[0]!;
const T2 = (d: Doc) => ids(d)[1]!; // test_ca_002_aceita_reserva_igual_ao_estoque
const T3 = (d: Doc) => ids(d)[2]!;
const T4 = (d: Doc) => ids(d)[3]!; // test_ca_004_nao_cadastrado_pedido_150_frete_cobrado

beforeEach(() => fecharPainel(false));

describe("variantes do M4.3 são válidas no schema", () => {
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
      expect($("#relatorio-execucao")).not.toBeNull();
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    });
  }
  it("CA-002: a rota reaproveita os blocos comuns", () => {
    const fonte = readFileSync(join(REPO, "frontend", "src", "telas", "execucao.ts"), "utf8");
    const imp = fonte.match(/import \{([^}]*)\} from "\.\/relatorio"/)?.[1] ?? "";
    for (const nome of ["resumo", "contagens", "motivos", "barraFiltros", "tabela", "abrirItem"]) {
      expect(imp).toMatch(new RegExp(`\\b${nome}\\b`));
      expect(fonte).not.toMatch(new RegExp(`function ${nome}\\(`));
    }
  });
  it("CA-003: faixa de simulado e marcador de origem", () => {
    montar(demoPythonV11(), R);
    expect(texto("#relatorio-execucao")).toMatch(/Dados simulados/);
    expect($('[data-resumo="test_pass_rate"] [data-estado-de$="/data_origin"]')!.dataset.estado).toBe("simulado");
  });
});

describe("resumo (RF-001)", () => {
  it("CA-004: simulado do M2", () => {
    montar(simulado(), R);
    const r = $('[data-resumo="test_pass_rate"]')!;
    expect(txt(r.querySelector(".sdqe-selo"))).toBe("Crítico");
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("60,0%");
    expect(txt(r.querySelector('[data-campo$="/metric/numerator"]'))).toBe("3");
    expect(txt(r.querySelector('[data-campo$="/metric/denominator"]'))).toBe("5");
    const esperado = { passou: 3, falhou: 2, nao_executou: 0, total: 5, without_criterion: 0, manual_passou: 0, manual_falhou: 0, manual_pendente: 0 };
    for (const [k, v] of Object.entries(esperado)) expect(contagem(k)).toBe(String(v));
  });
  it("CA-005: demo Python", () => {
    montar(demoPythonV11(), R);
    const r = $('[data-resumo="test_pass_rate"]')!;
    expect(txt(r.querySelector(".sdqe-selo"))).toBe("Adequado");
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("100,0%");
    expect(txt(r.querySelector('[data-campo$="/secondary_metrics/0/display"]'))).toBe("N/A");
    expect(txt($('[data-motivos="test_pass_rate"] [data-code="sem_roteiros_executados"]'))).toContain("nenhum roteiro manual passou ou falhou");
  });
  it("CA-006: testes_falharam com os dois testes", () => {
    const doc = simulado();
    montar(doc, R);
    const m = txt($('[data-motivos="test_pass_rate"] [data-code="testes_falharam"]'));
    expect(m).toContain(T2(doc));
    expect(m).toContain(T4(doc));
  });
  it("CA-007: tabela acessível do gráfico", () => {
    montar(simulado(), R);
    const t = $('[data-tabela-grafico="test_pass_rate"]')!;
    expect(Array.from(t.querySelectorAll<HTMLElement>("[data-campo]")).map((e) => e.dataset.campo!.split("/").pop())).toEqual(["passou", "falhou", "nao_executou"]);
    expect($("#grafico-execucao")).not.toBeNull();
  });
  it("CA-008: revisão do M1 sem execução", () => {
    montar(revisaoM1(), R);
    const r = $('[data-resumo="test_pass_rate"]')!;
    expect(txt(r.querySelector('[data-campo$="/metric/display"]'))).toBe("N/A");
    expect(txt(r)).toContain("Sem dados");
    expect(txt(r)).toContain("sem_execucao");
    expect(txt(r)).toContain("nenhuma execução produziu este indicador");
    expect(texto('[data-bloco="testes"] [data-texto-vazio]')).toBe("O documento não traz itens para este indicador.");
  });
});

describe("tabela de testes (RF-002)", () => {
  it("CA-009: cinco testes aprovados na ordem", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    expect(linhas()).toEqual(ids(doc));
    for (const id of ids(doc)) expect(col(id, "estado")).toBe("Aprovado");
  });
  it("CA-010: linha do primeiro teste", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    const t = T1(doc);
    expect(col(t, "nome")).toBe("test_ca_001_recusa_reserva_acima_do_estoque");
    expect(col(t, "arquivo")).toBe("N/A");
    expect(col(t, "duracao")).toBe("N/A");
    expect(col(t, "mensagem")).toBe("N/A");
    expect(col(t, "criterios")).toBe("CA-001");
    expect(linha(t).querySelector('[data-coluna="criterios"] a')!.getAttribute("href")).toBe("#/rastreabilidade?item=CA-001");
    expect(col(t, "qualidade")).toBe("não disponibilizado pela fonte");
  });
  it("CA-011: reprovado e não executado", () => {
    const doc = V.falhas!();
    montar(doc, R);
    expect(col(T2(doc), "estado")).toBe("Reprovado");
    expect(col(T2(doc), "mensagem")).toBe("AssertionError: reserva recusada");
    expect(col(T2(doc), "duracao")).toBe("0.0123 s");
    expect(col(T2(doc), "arquivo")).toBe("tests/sdqe/test_sdqe_rf_001.py");
    expect(col(T4(doc), "estado")).toBe("Não executado");
    expect(col(T4(doc), "mensagem")).toBe("erro de coleta");
  });
  it("CA-012: 1.0 com o texto do 1.0", () => {
    const doc = simulado();
    montar(doc, R);
    expect(linhas()).toEqual(ids(doc));
    for (const c of ["nome", "arquivo", "duracao", "mensagem", "criterios", "qualidade", "origem"]) expect(col(T2(doc), c)).toBe(SEM10);
    expect(col(T2(doc), "estado")).toBe("Reprovado");
  });
  it("CA-013: qualidade do teste", () => {
    const doc = V["qualidade-teste"]!();
    montar(doc, R);
    expect(col(T1(doc), "qualidade")).toContain("qualificado");
    expect(col(T1(doc), "qualidade")).toContain("instavel");
    abrir(T1(doc));
    const f = painel()!.querySelector('[data-fonte="qualidade"]')!;
    expect(txt(f)).toContain("detects_violation");
    expect(txt(f)).toContain("resultado mudou entre repetições");
  });
  it("CA-014: teste sem critério", () => {
    const doc = V["teste-sem-criterio"]!();
    montar(doc, R);
    expect(col(ids(doc)[4]!, "criterios")).toBe("lista vazia na fonte");
  });
});

describe("origem da falha (RF-003)", () => {
  it("CA-015: origem provável inferida", () => {
    const doc = V.falhas!();
    montar(doc, R);
    const c = linha(T2(doc)).querySelector('[data-coluna="origem"]')!;
    expect(txt(c)).toContain("provável, inferida pelo SDQE");
    expect(txt(c)).toContain("Produto (código)");
    expect(txt(c)).toContain("codigo");
    expect(txt(c)).not.toContain("confirmada por pessoa");
    expect(c.querySelector('[data-origem="inferida"] .sdqe-inferido')).not.toBeNull();
  });
  it("CA-016: origem confirmada por revisão humana usada no estado", () => {
    const doc = V["falha-confirmada"]!();
    montar(doc, R);
    const c = col(T2(doc), "origem");
    expect(c).toContain("confirmada por pessoa");
    expect(c).toContain("Teste");
    expect(c).not.toContain("inferida");
  });
  it("CA-017: painel com conformidade e revisões", () => {
    const doc = V["falha-confirmada"]!();
    montar(doc, R);
    abrir(T2(doc));
    const b = painel()!.querySelector('[data-bloco="falha-revisoes"] [data-criterio="CA-002"]')!;
    expect(txt(b.querySelector("[data-estado]"))).toBe("Não verificado");
    expect(b.querySelector("a[data-estado]")!.getAttribute("href")).toBe("#/qualidade?indicador=specification_compliance&item=CA-002");
    const u = b.querySelector('[data-bloco="usadas"]')!;
    const h = b.querySelector('[data-bloco="historico"]')!;
    expect(u.querySelectorAll("[data-entrada]")).toHaveLength(1);
    expect(txt(u)).toContain("pessoa-revisora");
    expect(h.querySelectorAll("[data-entrada]")).toHaveLength(1);
    expect(txt(h)).toContain("teste_alterado");
    expect(divergencias(doc)).toEqual([]);
  });
  it("CA-018: sem classificação", () => {
    const doc = V["sem-origem"]!();
    montar(doc, R);
    expect(col(T2(doc), "origem")).toBe("sem classificação");
  });
  it("CA-019: aprovados mostram — e a legenda aparece", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    for (const id of ids(doc)) expect(col(id, "origem")).toBe("—");
    expect(texto('[data-aviso="origem"]')).toBe("Origem confirmada só por revisão humana usada no estado; origem provável é inferida pelo SDQE. O núcleo não classifica falha de ambiente.");
  });
  it("CA-020: não executado mostra —", () => {
    const doc = V.falhas!();
    montar(doc, R);
    expect(col(T4(doc), "origem")).toBe("—");
  });
});

describe("histórico de testes críticos (RF-004)", () => {
  it("CA-021: três execuções não resolvidas", () => {
    const doc = simulado();
    montar(doc, R);
    const tr = $$("#tabela-historico tbody tr");
    expect(tr.map((x) => x.dataset.run)).toEqual(doc.indicators.test_pass_rate.critical_history.map((x: Doc) => x.run_id));
    for (const x of tr) {
      expect(txt(x)).toContain(T2(doc));
      expect(txt(x)).toContain(T4(doc));
      expect(txt(x)).toContain("Não resolvido");
    }
  });
  it("CA-022: histórico vazio", () => {
    montar(demoPythonV11(), R);
    expect(texto('[data-bloco="historico-criticos"]')).toContain("O documento não traz histórico de testes críticos.");
  });
  it("CA-023: entrada resolvida", () => {
    montar(V["historico-resolvido"]!(), R);
    const tr = $$("#tabela-historico tbody tr")[0]!;
    expect(txt(tr)).toContain("Resolvido");
    expect(txt(tr)).not.toContain("Não resolvido");
    expect(txt(tr)).toContain("revalidado");
  });
});

describe("filtros e painel (RF-005)", () => {
  it("CA-024: estado=falhou", () => {
    const doc = simulado();
    montar(doc, `${R}?estado=falhou`);
    expect(linhas()).toEqual([T2(doc), T4(doc)]);
  });
  it("CA-025: critério", () => {
    const doc = demoPythonV11();
    montar(doc, `${R}?criterio=CA-003`);
    expect(linhas()).toEqual([T3(doc)]);
  });
  it("CA-026: origem pelo valor exibido", () => {
    const doc = V.falhas!();
    montar(doc, `${R}?origem=codigo`);
    expect(linhas()).toEqual([T2(doc)]);
    montar(V["falha-confirmada"]!(), `${R}?origem=codigo`);
    expect(texto('[data-bloco="testes"] [data-texto-vazio]')).toBe("Nenhum item corresponde aos filtros.");
  });
  it("CA-027: busca na mensagem", () => {
    const doc = V.falhas!();
    montar(doc, `${R}?busca=COLETA`);
    expect(linhas()).toEqual([T4(doc)]);
  });
  it("CA-028: ordem por estado", () => {
    const doc = V.falhas!();
    montar(doc, `${R}?ordem=estado`);
    const l = linhas();
    expect(l[0]).toBe(T2(doc));
    expect(l[1]).toBe(T4(doc));
    expect(l.slice(2).every((id) => col(id!, "estado") === "Aprovado")).toBe(true);
  });
  it("CA-029: valores e chaves desconhecidos; critério e origem ignorados em 1.0", () => {
    montar(demoPythonV11(), `${R}?estado=falhou,inexistente&cor=azul`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado).sort()).toEqual(["cor=azul", "estado=inexistente"]);
    montar(simulado(), `${R}?criterio=CA-001&origem=codigo`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado).sort()).toEqual(["criterio=CA-001", "origem=codigo"]);
  });
  it("CA-030: escolher Reprovado muda o hash; Limpar filtros", () => {
    const p = montar(demoPythonV11(), R);
    const sel = $("#filtro-estado-tp") as HTMLSelectElement;
    sel.value = "falhou";
    sel.dispatchEvent(new Event("change"));
    expect(window.location.hash).toContain("estado=falhou");
    p.render(false);
    expect(texto('[data-bloco="testes"] [data-texto-vazio]')).toBe("Nenhum item corresponde aos filtros.");
    expect($('[data-bloco="testes"] [data-vazio] a[data-limpar]')!.getAttribute("href")).toBe("#/execucao");
  });
  it("CA-031: painel do primeiro teste", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    abrir(T1(doc));
    const p = painel()!;
    const f = p.querySelector('[data-fonte="resultado"]')!;
    for (const c of ["name", "outcome", "criterion_ids"]) expect(f.querySelector(`[data-detalhe="${c}"]`)).not.toBeNull();
    const ev = f.querySelector('[data-evidencia="ev-d3ea972a8be7"]')!;
    expect(txt(ev)).toContain("/execution");
    expect(txt(ev)).toContain("/results/0");
    expect(txt(p.querySelector('[data-indisponiveis] [data-detalhe="quality"]'))).toBe("não disponibilizado pela fonte");
    expect(divergencias(doc)).toEqual([]);
  });
  it("CA-032: painel em 1.0", () => {
    const doc = simulado();
    montar(doc, R);
    abrir(T2(doc));
    expect(txt(painel())).toContain(SEM10);
    expect(painel()!.querySelectorAll("[data-evidencia]")).toHaveLength(doc.indicators.test_pass_rate.items[1].evidence.length);
  });
  it("CA-033: item no hash e Esc", () => {
    const doc = V.falhas!();
    montar(doc, `${R}?item=${encodeURIComponent(T2(doc))}`);
    expect(texto("#painel-titulo")).toBe(`Detalhe de ${T2(doc)}`);
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(painel()).toBeNull();
    expect(document.activeElement).toBe(linha(T2(doc)).querySelector("[data-painel-de]"));
  });
  it("CA-034: evidência quebrada", () => {
    const doc = V["evidencia-quebrada-execucao"]!();
    montar(doc, R);
    const r = $('[data-resumo="test_pass_rate"]')!;
    expect(txt(r)).toContain("Integridade da evidência não confirmada.");
    expect(r.dataset.estado).toBe(String(doc.indicators.test_pass_rate.classification));
    abrir(T1(doc));
    expect(txt(painel()!.querySelector('[data-evidencia="ev-inexistente"]'))).toBe("Referência quebrada: ev-inexistente");
  });
  it("CA-040 (unidade): texto hostil literal", () => {
    const doc = V.xss!();
    montar(doc, R);
    expect(col(T1(doc), "nome")).toBe(XSS);
    expect(col(T1(doc), "mensagem")).toBe(XSS);
    abrir(T1(doc));
    expect(document.querySelector("#conteudo img, #painel-lateral img")).toBeNull();
  });
});

describe("navegação (RF-006)", () => {
  it("CA-035: atalho do Overview", () => {
    const doc = simulado();
    montar(doc);
    const href = $('[data-atalho="test_pass_rate"] .small-box-footer')!.getAttribute("href")!;
    expect(href).toBe("#/execucao?estado=falhou");
    montar(doc, href);
    expect(linhas()).toEqual([T2(doc), T4(doc)]);
  });
  it("CA-036: Abrir relatório e barra lateral", () => {
    const doc = demoPythonV11();
    montar(doc);
    const a = $$('[data-indicador="test_pass_rate"] a').find((x) => x.textContent?.includes("Abrir relatório"))!;
    expect(a.getAttribute("href")).toBe("#/execucao");
    montar(doc, "#/execucao");
    expect($('#navigation a[data-rota="execucao"]')!.getAttribute("aria-current")).toBe("page");
    expect($$("#relatorio-execucao a").some((x) => x.getAttribute("href") === "#/rastreabilidade")).toBe(true);
    expect($$("#relatorio-execucao a").some((x) => x.getAttribute("href") === "#/qualidade")).toBe(true);
  });
  it("CA-037 (atualizado no M4.6): #/quality-gate abre o relatório do gate, não este", () => {
    montar(demoPythonV11(), "#/quality-gate");
    expect($("#relatorio-execucao")).toBeNull();
    expect($("#relatorio-quality-gate")).not.toBeNull();
  });
});
