// M4.6 Quality Gate Report: critérios da spec docs/dashboard/m4/m4.6/requisitos.md (CA-001 a CA-031, CA-035).
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it } from "vitest";
import { fecharPainel } from "../../src/painel-lateral";
import { ROTAS } from "../../src/rotas";
import { validarDocumento } from "../../src/validar";
import { demoPythonV11, REPO, revisaoM1, simulado, type Doc } from "../variantes";
import { VARIANTES_GATE as V, XSS } from "../variantes-gate";
import { $, $$, divergencias, montar, numerosSemCampo, texto } from "./apoio";

const R = "#/quality-gate";
const txt = (el: Element | null | undefined) => (el?.textContent ?? "").replace(/\s+/g, " ").trim();
const bloco = (b: string) => $(`[data-bloco="${b}"]`);
const motivos = () => $$("#tabela-motivos-gate tbody tr[data-motivo]").map((tr) => tr.dataset.motivo);
const linhaM = (c: string) => $$("#tabela-motivos-gate tr[data-motivo]").find((tr) => tr.dataset.motivo === c)!;
const colM = (c: string, col: string) => txt(linhaM(c).querySelector(`[data-coluna="${col}"]`));
const painel = () => $("#painel-lateral");
const CA = (n: string) => `CA-${n}`;

beforeEach(() => fecharPainel(false));

describe("variantes do M4.6 são válidas no schema", () => {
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
      expect($("#relatorio-quality-gate")).not.toBeNull();
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    });
  }
  it("CA-002: a rota reaproveita os blocos comuns", () => {
    const fonte = readFileSync(join(REPO, "frontend", "src", "telas", "quality-gate.ts"), "utf8");
    const imp = fonte.match(/import \{([^}]*)\} from "\.\/relatorio"/)?.[1] ?? "";
    for (const nome of ["resumo", "barraFiltros", "tabela", "seloConformidade", "botaoEvidencia"]) {
      expect(imp).toMatch(new RegExp(`\\b${nome}\\b`));
      expect(fonte).not.toMatch(new RegExp(`function ${nome}\\(`));
    }
  });
  it("CA-003: gate ausente na revisão do M1", () => {
    montar(revisaoM1(), R);
    const r = txt($('[data-resumo="quality_gate"]'));
    expect(r).toContain("Sem dados");
    expect(r).toContain("sem_execucao");
    expect(r).toContain("nenhuma execução produziu este indicador");
    expect($("#tabela-motivos-gate")).toBeNull();
  });
  it("CA-004: nenhuma página provisória e toda rota com relatório", () => {
    const pasta = join(REPO, "frontend", "src");
    const fontes = [...readdirSync(pasta), ...readdirSync(join(pasta, "telas")).map((f) => `telas/${f}`)].filter((f) => f.endsWith(".ts")).map((f) => readFileSync(join(pasta, f), "utf8"));
    expect(fontes.some((s) => /export function pendente\(/.test(s))).toBe(false);
    const app = readFileSync(join(pasta, "app.ts"), "utf8");
    for (const nome of Object.keys(ROTAS).filter((n) => n !== "overview")) expect(app).toContain(`rota.nome === "${nome}"`);
  });
});

describe("decisão do núcleo (RF-001)", () => {
  it("CA-005: demo Python", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    const d = bloco("decisao")!;
    expect(txt(d)).toContain("Reprovado");
    expect(d.querySelector('[data-campo="/indicators/quality_gate/gate/profile"]')!.textContent).toBe("padrao");
    expect(d.querySelector('[data-campo="/indicators/quality_gate/gate/code"]')!.textContent).toBe("1");
    expect(d.querySelector('[data-campo="/indicators/quality_gate/source/run_id"]')!.textContent).toBe(doc.indicators.quality_gate.source.run_id);
  });
  it("CA-006: regras com status e perfil marcados", () => {
    montar(demoPythonV11(), R);
    const r = bloco("regras")!;
    expect($$("[data-regra-status]").map((x) => x.dataset.regraStatus)).toEqual(["aprovado", "aprovado_com_excecoes", "reprovado", "incompleto"]);
    expect($$("[data-regra-perfil]").map((x) => x.dataset.regraPerfil)).toEqual(["padrao", "oficial"]);
    expect(txt(r)).toMatch(/Código de saída 0\..*Código de saída 1\..*Código de saída 2\./);
    const marcados = $$("[data-nesta-execucao]").map((m) => (m.parentElement as HTMLElement).dataset.regraStatus ?? `perfil:${(m.parentElement as HTMLElement).dataset.regraPerfil}`);
    expect(marcados).toEqual(["reprovado", "perfil:padrao"]);
  });
  it("CA-007: aprovado com exceções", () => {
    montar(V.excecoes!(), R);
    expect(txt(bloco("decisao"))).toContain("Aprovado com exceções");
    expect(bloco("decisao")!.querySelector('[data-campo="/indicators/quality_gate/gate/code"]')!.textContent).toBe("0");
    expect(txt($('[data-regra-status="aprovado_com_excecoes"]')!.nextElementSibling)).toContain("não é integral");
  });
  it("CA-008: incompleto", () => {
    montar(V.incompleto!(), R);
    expect(txt(bloco("decisao"))).toContain("Incompleto");
    expect(bloco("decisao")!.querySelector('[data-campo="/indicators/quality_gate/gate/code"]')!.textContent).toBe("2");
    expect(colM("etapa_incompleta", "itens")).toBe("executar");
  });
  it("CA-009: evidência quebrada", () => {
    montar(V["evidencia-quebrada-gate"]!(), R);
    const r = $('[data-resumo="quality_gate"]')!;
    expect(txt(r)).toContain("Integridade da evidência não confirmada.");
    expect(txt(bloco("decisao"))).toContain("Reprovado");
    r.querySelector<HTMLElement>("[data-painel-de]")!.click();
    expect(txt(painel()!.querySelector('[data-evidencia="ev-inexistente"]'))).toBe("Referência quebrada: ev-inexistente");
  });
  it("CA-010 (unidade): evidência da métrica no painel e Esc", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    const b = $('[data-resumo="quality_gate"] [data-painel-de]')!;
    b.click();
    const ev = painel()!.querySelector(`[data-evidencia="${doc.indicators.quality_gate.metric.evidence[0]}"]`)!;
    expect(txt(ev)).toContain("/quality_gate");
    expect(txt(ev)).toContain("manifest");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(painel()).toBeNull();
    expect(document.activeElement).toBe(b);
  });
});

describe("motivos do gate (RF-002)", () => {
  it("CA-011: demo Python", () => {
    montar(demoPythonV11(), R);
    expect(motivos()).toEqual(["classificacao_pendente", "criterio_sem_teste"]);
    expect(colM("classificacao_pendente", "artefato")).toBe("coverage.json");
    expect(colM("classificacao_pendente", "mensagem")).toBe("motivo do gate (coverage.json)");
    expect([...linhaM("classificacao_pendente").querySelectorAll('[data-coluna="itens"] [data-campo]')].map((x) => x.textContent)).toEqual(["001", "002", "003", "004", "005", "006"].map(CA));
    expect(colM("criterio_sem_teste", "itens")).toBe(CA("005"));
  });
  it("CA-012: critério com link para a matriz", () => {
    montar(demoPythonV11(), R);
    expect(linhaM("criterio_sem_teste").querySelector("a")!.getAttribute("href")).toBe(`#/rastreabilidade?item=${CA("005")}`);
  });
  it("CA-013: testes com link para o Test Execution", () => {
    const doc = simulado();
    montar(doc, R);
    const ids = doc.indicators.quality_gate.gate.reasons.find((r: { code: string }) => r.code === "testes_falharam").items as string[];
    const hrefs = [...linhaM("testes_falharam").querySelectorAll("a")].map((a) => a.getAttribute("href"));
    expect(hrefs).toEqual(ids.map((id) => `#/execucao?item=${encodeURIComponent(id).replace(/%3A/gi, ":")}`));
  });
  it("CA-014: filtro por motivo", () => {
    montar(demoPythonV11(), `${R}?motivo=criterio_sem_teste`);
    expect(motivos()).toEqual(["criterio_sem_teste"]);
    expect(($("#filtro-motivo-qg") as HTMLSelectElement).value).toBe("criterio_sem_teste");
  });
  it("CA-015: busca", () => {
    montar(demoPythonV11(), `${R}?busca=${CA("005")}`);
    expect(motivos()).toEqual(["classificacao_pendente", "criterio_sem_teste"]);
    montar(demoPythonV11(), `${R}?busca=nada-casa`);
    expect(texto('[data-bloco="motivos-gate"] [data-texto-vazio]')).toBe("Nenhum item corresponde aos filtros.");
    expect($('[data-bloco="motivos-gate"] [data-vazio] [data-limpar]')).not.toBeNull();
  });
  it("CA-016: gate sem motivos", () => {
    montar(V["sem-motivos"]!(), R);
    expect($("#tabela-motivos-gate")).toBeNull();
    expect(texto("[data-sem-motivos]")).toBe("O núcleo não gravou motivo para este gate.");
  });
  it("CA-017 (unidade): evidência do motivo", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    linhaM("classificacao_pendente").querySelector<HTMLElement>("[data-painel-de]")!.click();
    const id = doc.indicators.quality_gate.reasons[0].evidence[0];
    expect(txt(painel()!.querySelector(`[data-evidencia="${id}"]`))).toContain("/quality_gate/reasons/0");
  });
  it("CA-018: filtros ignorados com gate ausente", () => {
    montar(revisaoM1(), `${R}?motivo=x&cor=azul`);
    expect($$("[data-ignorado]").map((x) => x.dataset.ignorado).sort()).toEqual(["cor=azul", "motivo=x"]);
  });
});

describe("exceções humanas (RF-003)", () => {
  const FIXOS = ["Exceção humana autorizada não é cobertura nem comprovação de qualidade.", "Quem autorizou, quando, a justificativa e a validade da exceção não estão no documento de indicadores; ficam no analysis.json da execução."];
  it("CA-019: lista vazia", () => {
    montar(demoPythonV11(), R);
    const b = txt(bloco("excecoes"));
    expect(b).toContain("lista vazia na fonte");
    for (const f of FIXOS) expect(b).toContain(f);
  });
  it("CA-020: exceção com link e selo", () => {
    montar(V.excecoes!(), R);
    const li = $(`[data-excecao="${CA("001")}"]`)!;
    expect(li.querySelector("a")!.getAttribute("href")).toBe(`#/rastreabilidade?item=${CA("001")}`);
    expect(li.querySelector("[data-estado-de]")).not.toBeNull();
  });
  it("CA-021: contrato 1.0", () => {
    montar(simulado(), R);
    for (const b of ["excecoes", "risco"]) expect(txt(bloco(b)!.querySelector(".card-body"))).toBe("O documento não traz o contexto do gate (contrato 1.0).");
  });
  it("CA-022: exceções indisponíveis", () => {
    montar(V["contexto-indisponivel"]!(), R);
    expect(txt(bloco("excecoes")!.querySelector(".card-body"))).toBe("indisponível");
  });
});

describe("gate por risco (RF-004)", () => {
  it("CA-023: não avaliado", () => {
    montar(demoPythonV11(), R);
    expect(texto('[data-risco="nao-avaliado"]')).toBe("Gate por risco não avaliado nesta execução (só com sdqe ciclo --gate-risco e o bloco risk no sdqe.json).");
  });
  it("CA-024: avaliado", () => {
    const doc = V.risco!();
    montar(doc, R);
    const b = txt(bloco("risco"));
    expect(b).toContain("alto");
    expect(b).toContain("baixo");
    expect(texto("[data-nota-risco]")).toBe(doc.indicators.quality_gate.gate_context.risk_gate.note);
    expect($$("#tabela-risco tbody tr").map((t) => t.dataset.requisito)).toEqual(["RF-001", "RF-002"]);
    expect(txt($('#tabela-risco tr[data-requisito="RF-002"] [data-coluna="nivel"]'))).toBe("sem nível declarado");
    expect(txt($('#tabela-risco tr[data-requisito="RF-001"] [data-coluna="falta"]'))).toBe("mutation_score_min");
  });
});

describe("críticos, completude e histórico (RF-005)", () => {
  it("CA-025: críticos sem resolução", () => {
    montar(demoPythonV11(), R);
    const trs = $$("#tabela-criticos tbody tr");
    expect(trs.map((t) => t.dataset.indicador)).toEqual(["requirement_coverage", "requirement_coverage", "quality_gate", "quality_gate"]);
    expect(trs[0]!.querySelector("a")!.getAttribute("href")).toBe("#/rastreabilidade");
  });
  it("CA-026: completude", () => {
    montar(demoPythonV11(), R);
    const b = bloco("completude")!;
    expect(b.querySelector('[data-estado-de="/snapshot/completeness/complete"]')!.textContent).toBe("completa");
    expect(txt(b).match(/lista vazia na fonte/g)).toHaveLength(4);
  });
  it("CA-027: tentativa mais nova que falhou", () => {
    montar(V["tentativa-falhou"]!(), R);
    expect(txt($("[data-tentativas]"))).toBe("quality_gate · 20261206T205000Z-c0ffee");
  });
  it("CA-028: execuções com o status do gate", () => {
    const doc = demoPythonV11();
    montar(doc, R);
    const trs = $$("#tabela-execucoes-gate tbody tr");
    expect(trs.map((t) => t.dataset.run)).toEqual(doc.runs.map((r: { run_id: string }) => r.run_id));
    expect(trs.map((t) => txt(t.querySelector('[data-coluna="gate"]')))).toEqual(["aprovado", "aprovado", "reprovado"]);
  });
  it("CA-029: contrato 1.0 sem status do gate por execução", () => {
    montar(simulado(), R);
    const cols = $$('#tabela-execucoes-gate [data-coluna="gate"]').map(txt);
    expect(cols.length).toBeGreaterThan(0);
    expect(new Set(cols)).toEqual(new Set(["não disponível no contrato 1.0"]));
  });
  it("CA-030: histórico de motivos críticos", () => {
    montar(demoPythonV11(), R);
    const trs = $$("#tabela-historico-gate tbody tr");
    expect(trs).toHaveLength(2);
    for (const t of trs) {
      expect(txt(t)).toContain("Não resolvido");
      expect(txt(t)).toContain("classificacao_pendente");
      expect(txt(t)).toContain("criterio_sem_teste");
    }
  });
});

describe("limitações e alertas (RF-006)", () => {
  it("CA-031: limitações e links", () => {
    montar(demoPythonV11(), R);
    const l = txt(bloco("limitacoes"));
    expect(l).toContain("lista vazia na fonte");
    expect(l).toContain("O documento é uma fotografia: a tendência do gate entre execuções não é calculada pelo painel.");
    expect($('[data-link="alertas-critical"]')!.getAttribute("href")).toBe("#/qualidade?severidade=Critical");
  });
});

describe("segurança (RF-007)", () => {
  it("CA-035 (unidade): XSS literal no item, na nota e na busca", () => {
    montar(V.xss!(), `${R}?busca=${encodeURIComponent(XSS)}`);
    expect(texto("[data-nota-risco]")).toBe(XSS);
    expect(colM("classificacao_pendente", "itens")).toContain(XSS);
    expect(($('[data-filtro="busca"]') as HTMLInputElement).value).toBe(XSS);
    expect(document.querySelector("#conteudo img")).toBeNull();
  });
  it("CA-032 (unidade): sidebar marca Quality Gate", () => {
    montar(demoPythonV11(), R);
    expect($('#navigation a[data-rota="quality-gate"]')!.getAttribute("aria-current")).toBe("page");
    expect(texto("#titulo-pagina")).toBe("Quality Gate Report");
  });
});
