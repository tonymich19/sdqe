// RF-001 (carregamento), RF-010 (rotas no DOM) e a montagem dos gráficos com um Chart falso.
import { afterEach, describe, expect, it, vi } from "vitest";
import { estadoInicial } from "../../src/app";
import { desenharGraficos } from "../../src/graficos";
import { INVALIDAS, REAIS, REPO, VALIDAS } from "../variantes";
import { $, $$, montar, texto } from "./apoio";

const esperar = () => new Promise((r) => setTimeout(r, 20));
const arquivo = (conteudo: string, nome: string) => new File([conteudo], nome, { type: "application/json" });

afterEach(() => {
  delete (globalThis as { Chart?: unknown }).Chart;
});

describe("estados de carregamento (RF-001)", () => {
  it("CA-006: o HTML traz o estado de carregamento antes do script", async () => {
    const { readFileSync } = await import("node:fs");
    const { join } = await import("node:path");
    const html = readFileSync(join(REPO, "frontend", "pagina", "index.html"), "utf8");
    expect(html).toMatch(/role="status"[^>]*>[\s\S]*Carregando o documento/);
  });
  it("estado inicial", () => {
    expect(estadoInicial(undefined)).toEqual({ tipo: "sem-dados" });
    expect(estadoInicial(REAIS.simulado!())).toMatchObject({ tipo: "valido", origem: "dados.js" });
    expect(estadoInicial({})).toMatchObject({ tipo: "invalido" });
  });
  it("CA-007: dados.js válido mostra o Overview e a origem", () => {
    montar(REAIS.simulado!());
    expect($("#gate")).not.toBeNull();
    expect(texto("#fonte-documento")).toBe("Fonte: dados.js");
    expect(texto("#origem-dados")).toBe("Origem dos dados: Simulado");
    expect(document.title).toBe("Overview · SDQE");
  });
  it("CA-008: sem documento", () => {
    montar(undefined);
    expect(texto("#titulo-pagina")).toBe("Nenhum documento carregado");
    expect($('label[for="arquivo"]')).not.toBeNull();
    expect($$(".sdqe-indicador")).toHaveLength(0);
    expect(texto("#fonte-documento")).toBe("");
  });
  it("CA-012: documento inválido em dados.js", () => {
    montar(INVALIDAS["versao-errada"]!());
    expect(texto("#titulo-pagina")).toBe("Documento inválido");
    expect($('[data-caminho="/indicators_version"]')).not.toBeNull();
    expect($$(".sdqe-indicador")).toHaveLength(0);
  });
  it("lista de problemas cortada", () => {
    const d = REAIS.simulado!();
    for (let i = 0; i < 60; i++) d[`extra${i}`] = i;
    montar(d);
    expect($$("#problemas li")).toHaveLength(50);
    expect(texto("#estado-invalido")).toContain("Lista cortada");
  });
});

describe("seletor de arquivo (RF-001)", () => {
  it("CA-009: troca A por B e mostra o nome de B", () => {
    const p = montar(REAIS.simulado!());
    p.carregarTexto(JSON.stringify(REAIS["demo-python"]!()), "demo.json");
    expect(texto("#fonte-documento")).toBe("Fonte: demo.json");
    expect(texto('[data-atalho="test_pass_rate"] h3')).toContain("0");
    expect(document.activeElement?.id).toBe("titulo-pagina");
  });
  it("CA-068: extensão não importa, o conteúdo decide", async () => {
    const p = montar(undefined);
    p.carregarArquivo(arquivo(JSON.stringify(REAIS.simulado!()), "documento.txt"));
    expect($("#carregando")).not.toBeNull();
    await esperar();
    expect($("#gate")).not.toBeNull();
    expect(texto("#fonte-documento")).toBe("Fonte: documento.txt");
  });
  it("CA-010 e CA-069: arquivo que não é JSON substitui A pelo estado inválido", async () => {
    const p = montar(REAIS.simulado!());
    p.carregarArquivo(arquivo("{nao é json", "b.json"));
    await esperar();
    expect(texto("#estado-invalido")).toContain("o arquivo não é um JSON válido");
    expect(texto("#fonte-documento")).toBe("Fonte: b.json");
    expect($$(".sdqe-indicador")).toHaveLength(0);
  });
  it("CA-011: acima de 20 MB não é lido", () => {
    const p = montar(REAIS.simulado!());
    const f = arquivo("{}", "grande.json");
    Object.defineProperty(f, "size", { value: 20 * 1024 * 1024 + 1 });
    const spy = vi.spyOn(FileReader.prototype, "readAsText");
    p.carregarArquivo(f);
    expect(spy).not.toHaveBeenCalled();
    expect(texto("#estado-invalido")).toContain("arquivo maior que 20 MB");
  });
  it("CA-077: exatamente 20.971.520 bytes é aceito", async () => {
    const json = JSON.stringify(REAIS.simulado!());
    const tamanho = 20 * 1024 * 1024;
    const conteudo = json + " ".repeat(tamanho - new TextEncoder().encode(json).length);
    const f = arquivo(conteudo, "limite.json");
    expect(f.size).toBe(tamanho);
    const p = montar(undefined);
    p.carregarArquivo(f);
    await new Promise((r) => setTimeout(r, 300));
    expect($("#gate")).not.toBeNull();
  });
  it("erro de leitura vira estado inválido", () => {
    const p = montar(undefined);
    vi.spyOn(FileReader.prototype, "readAsText").mockImplementation(function (this: FileReader) {
      this.onerror?.(new ProgressEvent("error") as ProgressEvent<FileReader>);
    });
    p.carregarArquivo(arquivo("{}", "x.json"));
    expect(texto("#estado-invalido")).toContain("o arquivo não pôde ser lido");
    vi.restoreAllMocks();
  });
});

describe("rotas no DOM (RF-010)", () => {
  it("CA-052: página provisória com o filtro (rota ainda pendente depois do M4.3)", () => {
    montar(REAIS.simulado!(), "#/mutacao-spec?estado=Killed");
    expect(texto("#titulo-pagina")).toBe("Specification Mutation");
    expect(texto("#relatorio-pendente")).toBe("Relatório pendente: a tela detalhada será implementada no M4.");
    expect(texto("#filtros-reconhecidos")).toBe("estado = Killed");
    expect(texto("#filtros-ignorados")).toBe("nenhum filtro ignorado");
  });
  it("CA-053 e CA-073: ignorados com (vazio)", () => {
    montar(undefined, "#/impacto?estado=falhou&x&estado=");
    expect(texto("#filtros-reconhecidos")).toBe("nenhum filtro");
    expect($$("#filtros-ignorados li").map((l) => l.textContent)).toEqual(["estado = falhou", "x = (vazio)", "estado = (vazio)"]);
  });
  it("CA-059: XSS na URL vira texto", () => {
    montar(REAIS.simulado!(), "#/mutacao-spec?estado=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E");
    expect($$("#conteudo img")).toHaveLength(0);
    expect(texto("#filtros-ignorados")).toBe("estado = <img src=x onerror=alert(1)>");
  });
  it("CA-054 e CA-055: sidebar, título da aba e rota desconhecida", () => {
    const p = montar(REAIS.simulado!(), "#/qualidade");
    const ativos = () => $$("#navigation a.active").map((a) => a.dataset.rota);
    expect(ativos()).toEqual(["qualidade"]);
    expect($('#navigation a[data-rota="qualidade"]')!.getAttribute("aria-current")).toBe("page");
    expect(document.title).toBe("Quality Report · SDQE");
    window.location.hash = "#/nao-existe";
    p.render(true);
    expect(ativos()).toEqual([]);
    expect(document.title).toBe("Página não encontrada · SDQE");
    expect(texto("#nao-encontrada")).toContain("A rota #/nao-existe não existe");
    expect($('#nao-encontrada a[href="#/overview"]')).not.toBeNull();
    expect(document.activeElement?.id).toBe("titulo-pagina");
  });
});

describe("gráficos com Chart falso (RF-007)", () => {
  it("CA-045: datasets iguais a counts, sem total, reviewed e eligible", () => {
    const configs: { id: string; cfg: any }[] = [];
    const destruidos: string[] = [];
    (globalThis as { Chart?: unknown }).Chart = class {
      id: string;
      constructor(el: HTMLCanvasElement, cfg: unknown) {
        this.id = el.id;
        configs.push({ id: el.id, cfg });
      }
      destroy() {
        destruidos.push(this.id);
      }
    };
    const d = REAIS.simulado!();
    montar(d);
    expect(configs.map((c) => c.id)).toEqual(["grafico-cobertura", "grafico-conformidade", "grafico-testes", "grafico-code", "grafico-spec"]);
    const cob = configs[0]!.cfg;
    expect(cob.data.datasets.map((s: any) => s.data[0])).toEqual(["covered", "partial", "without_test", "blocked", "manual", "not_measured"].map((k) => d.indicators.requirement_coverage.counts[k]));
    expect(cob.data.datasets.map((s: any) => s.label)).toEqual(["Cobertos: 5", "Parciais: 0", "Sem teste: 1", "Bloqueados: 0", "Manuais: 0", "Não medidos: 0"]);
    expect(configs[2]!.cfg.type).toBe("doughnut");
    expect(configs[2]!.cfg.data.datasets[0].data).toEqual([3, 2, 0]);
    // troca de rota destrói os gráficos
    window.location.hash = "#/qualidade";
    montar(d, "#/qualidade");
    expect(destruidos).toHaveLength(5);
    expect(desenharGraficos(d, document.createElement("div"))).toBe(0);
  });
  it("sem Chart.js global nada é desenhado", () => {
    expect(desenharGraficos(REAIS.simulado!())).toBe(0);
  });
});

describe("main.ts liga a página", () => {
  it("renderiza, troca de rota e lê o seletor", async () => {
    montar(undefined);
    (window as any).SDQE_INDICADORES = VALIDAS.real!();
    vi.resetModules();
    await import("../../src/main");
    expect($("#gate")).not.toBeNull();
    window.location.hash = "#/mutacao-spec";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(texto("#titulo-pagina")).toBe("Specification Mutation");
    const entrada = $("#arquivo") as HTMLInputElement;
    Object.defineProperty(entrada, "files", { value: [arquivo(JSON.stringify(REAIS.simulado!()), "z.json")], configurable: true });
    entrada.dispatchEvent(new Event("change"));
    expect(window.location.hash).toBe("#/overview");
    await new Promise((r) => setTimeout(r, 200));
    expect(texto("#fonte-documento")).toBe("Fonte: z.json");
    Object.defineProperty(entrada, "files", { value: [], configurable: true });
    entrada.dispatchEvent(new Event("change"));
    delete (window as any).SDQE_INDICADORES;
  });
});
