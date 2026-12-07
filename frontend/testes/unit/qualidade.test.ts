// M4.1 Quality Report: critérios CA-003 a CA-064 da spec v2 (docs/dashboard/m4/m4.1/requisitos.md).
// Os números esperados são os do documento; o teste só confere que o painel os copia.
import { beforeEach, describe, expect, it } from "vitest";
import { fecharPainel } from "../../src/painel-lateral";
import { validarDocumento } from "../../src/validar";
import { demoPythonV11, revisaoM1, simulado, VALIDAS, type Doc } from "../variantes";
import { MUTANTE_SOBREVIVENTE, VARIANTES_QUALIDADE, XSS } from "../variantes-qualidade";
import { $, $$, divergencias, montar, numerosSemCampo, texto } from "./apoio";

const Q = "#/qualidade";
const sec = (s: string) => $(`[data-secao="${s}"]`)!;
const ids = (tabela: string) => $$(`#${tabela} tbody tr`).map((tr) => tr.dataset.item);
const linha = (id: string) => $$("tr[data-item]").find((tr) => tr.dataset.item === id)!;
const col = (tr: HTMLElement, c: string) => (tr.querySelector(`[data-coluna="${c}"]`)?.textContent ?? "").replace(/\s+/g, " ").trim();
const txt = (el: Element | null | undefined) => (el?.textContent ?? "").replace(/\s+/g, " ").trim();
const contagem = (s: string, k: string) => sec(s).querySelector<HTMLElement>(`[data-contagem="${k}"]`);
const detalhe = (id: string) => linha(id).querySelector<HTMLElement>("[data-painel-de]")!;
const painel = () => $("#painel-lateral");

beforeEach(() => fecharPainel(false));

describe("variantes do M4.1 são válidas no schema", () => {
  for (const [nome, f] of Object.entries(VARIANTES_QUALIDADE)) {
    it(nome, () => {
      const r = validarDocumento(f());
      expect(r.ok ? [] : r.problemas).toEqual([]);
    });
  }
  it("CA-001 nas variantes", () => {
    for (const f of Object.values(VARIANTES_QUALIDADE)) {
      const doc = f();
      montar(doc, Q);
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    }
  });
});

describe("estrutura (RF-000)", () => {
  it("CA-003: três seções na ordem, título = label do indicador", () => {
    const doc = demoPythonV11();
    montar(doc, Q);
    expect($$("[data-secao]").map((s) => s.dataset.secao)).toEqual(["specification_quality", "specification_compliance", "code_mutation_score"]);
    for (const s of $$("[data-secao]")) expect(txt(s.querySelector("h2"))).toBe(doc.indicators[s.dataset.secao!].label);
  });
  it("CA-005: faixa de simulado e marcador de origem em cada seção", () => {
    montar(demoPythonV11(), Q);
    expect($("#relatorio-qualidade")!.textContent).toMatch(/simulad/i);
    for (const s of $$("[data-secao]")) expect(s.querySelector('[data-estado-de$="/data_origin"]')!.getAttribute("data-estado")).toBe("simulado");
  });
  it("CA-006: 1.0 mostra 'Detalhe não disponibilizado' nas colunas de detail, sem N/A nem 0", () => {
    montar(simulado(), Q);
    const tr = linha("CA-002");
    for (const c of ["requisito", "texto", "testes"]) expect(col(tr, c)).toBe("Detalhe não disponibilizado no documento (contrato 1.0).");
    const m = $$("#tabela-mutantes tbody tr")[0]!;
    for (const c of ["operador", "local", "original", "mutado", "testes"]) expect(col(m, c)).toBe("Detalhe não disponibilizado no documento (contrato 1.0).");
  });
  it("CA-007: motivo com mensagem do glossário", () => {
    montar(demoPythonV11(), Q);
    expect(col(linha("CA-005"), "motivos")).toBe("sem_teste Critério automatizável sem teste ligado.");
  });
  it("CA-008: motivo sem glossário", () => {
    montar(VARIANTES_QUALIDADE["codigo-novo"]!(), Q);
    expect(col(linha("CA-005"), "motivos")).toBe("codigo_novo mensagem não disponibilizada no documento");
  });
  it("CA-009: indisponível, null e lista vazia nunca se confundem", () => {
    montar(VARIANTES_QUALIDADE["detalhe-tres-casos"]!(), Q);
    detalhe("AL-001").click();
    const p = painel()!;
    expect(txt(p.querySelector('[data-detalhe="suggestion"]'))).toBe("não disponibilizado pela fonte");
    expect(p.querySelectorAll('[data-detalhe="suggestion"]')).toHaveLength(1);
    expect(txt(p.querySelector('[data-detalhe="term"]'))).toBe("N/A");
    fecharPainel(false);
    const al2 = linha("AL-002");
    detalhe("AL-002").click();
    void al2;
    expect(txt(painel())).not.toMatch(/\bNenhum\b/);
  });
});

describe("Specification Quality (RF-002)", () => {
  beforeEach(() => montar(revisaoM1(), Q));
  it("CA-010: resumo e contagens da revisão do M1", () => {
    const s = sec("specification_quality");
    expect(txt(s.querySelector("[data-resumo] .sdqe-selo"))).toBe("Crítico");
    expect(txt(s.querySelector('[data-campo$="/metric/display"]'))).toBe("96,4%");
    expect(txt(s.querySelector('[data-campo$="/metric/numerator"]'))).toBe("81");
    expect(txt(s.querySelector('[data-campo$="/metric/denominator"]'))).toBe("84");
    const esperado = { criteria: "84", blocked: "3", alerts: "15", critical: "3", warning: "10", info: "2", critical_problems: "0" };
    for (const [k, v] of Object.entries(esperado)) expect(txt(contagem("specification_quality", k)!.querySelector(`[data-campo$="/counts/${k}"]`))).toBe(v);
  });
  it("CA-011: 15 alertas na ordem do documento, severidade = state", () => {
    const doc = revisaoM1();
    expect(ids("tabela-alertas")).toEqual(Array.from({ length: 15 }, (_, i) => `AL-${String(i + 1).padStart(3, "0")}`));
    for (const tr of $$("#tabela-alertas tbody tr")) {
      const it = doc.indicators.specification_quality.items.find((x: Doc) => x.id === tr.dataset.item);
      expect(tr.querySelector<HTMLElement>("[data-estado]")!.dataset.estado).toBe(it.state);
    }
  });
  it("CA-012: linha do AL-001 copiada do detail", () => {
    const doc = revisaoM1();
    const tr = linha("AL-001");
    expect(txt(tr.querySelector("[data-estado]"))).toBe("Critical");
    expect(col(tr, "codigo")).toBe("CONTRADICAO");
    expect(col(tr, "canal")).toBe("semantica");
    expect(col(tr, "requisito")).toBe("RF-007");
    expect(col(tr, "criterio")).toBe("CA-047");
    expect(col(tr, "linha")).toBe("125");
    expect(col(tr, "mensagem")).toBe(doc.indicators.specification_quality.items[0].detail.message);
  });
  it("CA-013: painel do AL-001 com sugestão, termo N/A e reclassificação indisponível", () => {
    const doc = revisaoM1();
    detalhe("AL-001").click();
    const p = painel()!;
    expect(txt(p.querySelector('[data-detalhe="suggestion"]'))).toBe(doc.indicators.specification_quality.items[0].detail.suggestion);
    expect(txt(p.querySelector('[data-detalhe="term"]'))).toBe("N/A");
    expect(txt(p.querySelector('[data-indisponiveis] [data-detalhe="reclassification"]'))).toBe("não disponibilizado pela fonte");
  });
  it("CA-015: bloqueados = itens do documento; contagem exibida é counts.blocked", () => {
    expect(ids("tabela-bloqueados")).toEqual(["CA-047", "CA-075", "CA-082"]);
    const b = $('[data-bloco="bloqueados"]')!;
    expect(b.querySelector('[data-campo="/indicators/specification_quality/counts/blocked"]')).not.toBeNull();
  });
  it("CA-018: Alertas Critical = items do motivo critical", () => {
    const t = txt($('[data-bloco="alertas-critical"]'));
    expect(t).toContain("alerta Critical na spec");
    for (const id of ["CA-047", "CA-075", "CA-082"]) expect(t).toContain(id);
  });
  it("CA-019: categoria N/A com motivo, sem filtro de categoria", () => {
    expect(txt($('[data-bloco="ambiguidades"]'))).toBe("N/A · categoria do alerta não disponibilizada no documento");
    expect($$("#conteudo label").map((l) => txt(l).toLowerCase())).not.toContain("categoria");
  });
});

describe("Specification Quality: variantes", () => {
  it("CA-014: reclassificação ao lado da severidade original", () => {
    montar(VARIANTES_QUALIDADE.reclassificacao!(), Q);
    const tr = linha("AL-004");
    const selo = tr.querySelector<HTMLElement>("[data-estado]")!;
    expect(txt(selo)).toBe("Warning");
    expect(selo.className).toContain("text-warning-emphasis");
    const r = txt(tr.querySelector("[data-reclassificacao]"));
    expect(r).toContain("Reclassificado por pessoa");
    for (const s of ["Critical", "pessoa-revisora", "2026-12-05", "terminal_interativo"]) expect(r).toContain(s);
  });
  it("CA-016: 1.0 sem alertas: contagens 1.1 indisponíveis e estado vazio", () => {
    montar(simulado(), Q);
    for (const k of ["critical", "warning", "info"]) expect(txt(contagem("specification_quality", k))).toContain("não disponibilizado no documento (contrato 1.0)");
    expect(txt($('[data-bloco="alertas"] [data-texto-vazio]'))).toBe("O documento não traz alertas da spec.");
  });
  it("CA-017: item de problema do motor", () => {
    montar(VARIANTES_QUALIDADE.problema!(), Q);
    const tr = linha("PB-001");
    expect(col(tr, "codigo")).toBe("OBRIGACAO_SEM_RESULTADO");
    expect(col(tr, "criterio")).toBe("CA-020");
    expect(col(tr, "obrigacao")).toBe("OB-001");
    expect(col(tr, "mensagem")).toBe("obrigação sem resultado");
    for (const c of ["canal", "requisito", "linha"]) expect(col(tr, c)).toBe("—");
  });
  it("CA-020: demo Python: somente_estrutural e counts.alerts 0 copiados", () => {
    montar(demoPythonV11(), Q);
    const s = sec("specification_quality");
    expect(txt(s.querySelector('[data-motivos] [data-code="somente_estrutural"]'))).toContain("revisão semântica nao_executada");
    expect(txt(contagem("specification_quality", "alerts")!.querySelector("[data-campo]"))).toBe("0");
  });
});

describe("Specification Compliance (RF-003)", () => {
  it("CA-021: simulado do M2", () => {
    montar(simulado(), Q);
    const s = sec("specification_compliance");
    expect(txt(s.querySelector("[data-resumo] .sdqe-selo"))).toBe("Crítico");
    expect(txt(s.querySelector('[data-campo$="/metric/display"]'))).toBe("16,7%");
    expect(txt(s.querySelector('[data-campo$="/metric/numerator"]'))).toBe("1");
    expect(txt(s.querySelector('[data-campo$="/metric/denominator"]'))).toBe("6");
    const esperado = { conforme: 1, indicio_conformidade: 2, conforme_parcial: 0, nao_conforme_confirmado: 1, falha_em_investigacao: 1, nao_verificado: 1, total: 6 };
    for (const [k, v] of Object.entries(esperado)) expect(txt(contagem("specification_compliance", k)!.querySelector("[data-campo]"))).toBe(String(v));
  });
  it("CA-022: seis critérios na ordem, estados e motivos", () => {
    const doc = demoPythonV11();
    montar(doc, Q);
    expect(ids("tabela-criterios")).toEqual(doc.indicators.specification_compliance.items.map((x: Doc) => x.id));
    expect(ids("tabela-criterios").sort()).toEqual(["CA-001", "CA-002", "CA-003", "CA-004", "CA-005", "CA-006"]);
    for (const id of ["CA-001", "CA-002", "CA-003", "CA-004", "CA-006"]) {
      expect(txt(linha(id).querySelector("[data-estado]"))).toBe("Indício de conformidade");
      expect(col(linha(id), "motivos")).toContain("evidencia_experimental");
    }
    expect(txt(linha("CA-005").querySelector("[data-estado]"))).toBe("Não verificado");
    expect(col(linha("CA-005"), "motivos")).toContain("sem_teste");
  });
  it("CA-023: requisito, texto e teste do item 001", () => {
    montar(demoPythonV11(), Q);
    const tr = linha("CA-001");
    expect(col(tr, "requisito")).toBe("RF-001");
    expect(col(tr, "texto")).toBe("Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.");
    expect(col(tr, "testes")).toBe("test_ca_001_recusa_reserva_acima_do_estoque · passou");
  });
  it("CA-024: item 005: testes lista vazia, nível e origem N/A", () => {
    montar(demoPythonV11(), Q);
    const tr = linha("CA-005");
    expect(col(tr, "testes")).toBe("lista vazia na fonte");
    expect(col(tr, "evidence_level")).toBe("N/A");
    expect(col(tr, "origin")).toBe("N/A");
  });
  it("CA-025: origem provável inferida, confirmada sem marcador", () => {
    montar(simulado(), Q);
    const tr = linha("CA-002");
    expect(col(tr, "probable_origin")).toBe("codigo");
    expect(tr.querySelector('[data-coluna="probable_origin"] .sdqe-inferido')).not.toBeNull();
    expect(col(tr, "confirmed_origin")).toBe("codigo");
    expect(tr.querySelector('[data-coluna="confirmed_origin"] .sdqe-inferido')).toBeNull();
  });
  it("CA-026: confirmado x em investigação com cor e ícone próprios", () => {
    montar(simulado(), Q);
    const a = linha("CA-002").querySelector<HTMLElement>("[data-estado]")!;
    const b = linha("CA-004").querySelector<HTMLElement>("[data-estado]")!;
    expect(a.className).toContain("danger");
    expect(a.querySelector(".bi-x-octagon-fill")).not.toBeNull();
    expect(b.className).not.toContain("danger");
    expect(b.querySelector(".bi-x-octagon-fill")).toBeNull();
    expect(txt(b)).toBe("Falha em investigação");
  });
  it("CA-027: revisão usada x histórico", () => {
    montar(VARIANTES_QUALIDADE["revisoes-falha"]!(), Q);
    detalhe("CA-001").click();
    const p = painel()!;
    const usadas = p.querySelector('[data-bloco="usadas"]')!;
    const hist = p.querySelector('[data-bloco="historico"]')!;
    expect(txt(usadas)).toContain("usada no estado");
    expect(usadas.querySelectorAll("[data-entrada]")).toHaveLength(1);
    expect(txt(usadas)).toContain("teste");
    expect(txt(hist)).toContain("Histórico (não usado no estado)");
    expect(hist.querySelectorAll("[data-entrada]")).toHaveLength(1);
    expect(txt(hist)).toContain("desatualizado");
    expect(txt(hist)).not.toMatch(/confirmad[ao] por pessoa|comprova/i);
  });
  it("CA-028: exceção humana não muda o estado", () => {
    const doc = VARIANTES_QUALIDADE.excecao!();
    montar(doc, Q);
    const tr = linha("CA-002");
    expect(txt(tr.querySelector("[data-excecao]"))).toBe("Liberado por exceção humana: não é comprovação de conformidade.");
    expect(tr.querySelector<HTMLElement>("[data-estado]")!.dataset.estado).toBe(doc.indicators.specification_compliance.items[1].state);
  });
  it("CA-029: histórico de Critical não resolvido", () => {
    const doc = simulado();
    montar(doc, Q);
    const li = $$("[data-historico-critical] li");
    expect(li).toHaveLength(doc.indicators.specification_compliance.critical_history.length);
    for (const l of li) {
      expect(txt(l)).toContain("CA-002");
      expect(txt(l)).toContain("não resolvido");
    }
  });
  it("CA-030: tabela acessível do gráfico com os seis estados na ordem", () => {
    montar(simulado(), Q);
    const t = $('[data-tabela-grafico="specification_compliance"]')!;
    const campos = Array.from(t.querySelectorAll<HTMLElement>("[data-campo]")).map((e) => e.dataset.campo!.split("/").pop());
    expect(campos).toEqual(["conforme", "indicio_conformidade", "conforme_parcial", "nao_conforme_confirmado", "falha_em_investigacao", "nao_verificado"]);
    expect($("#grafico-qualidade-sc")).not.toBeNull();
  });
});

describe("Code Mutation (RF-004)", () => {
  beforeEach(() => montar(demoPythonV11(), Q));
  it("CA-031: valor, razão e contagens", () => {
    const s = sec("code_mutation_score");
    expect(txt(s.querySelector('[data-campo$="/metric/display"]'))).toBe("75,0%");
    expect(txt(s.querySelector('[data-campo$="/metric/numerator"]'))).toBe("6");
    expect(txt(s.querySelector('[data-campo$="/metric/denominator"]'))).toBe("8");
    const esperado = { killed: 6, survived: 2, invalid: 0, equivalent: 0, indeterminate: 0, not_measured: 0, unclassified: 0, total: 8 };
    for (const [k, v] of Object.entries(esperado)) expect(txt(contagem("code_mutation_score", k)!.querySelector("[data-campo]"))).toBe(String(v));
  });
  it("CA-032: estados por operador", () => {
    const cel = (op: string, k: string) => txt($(`#tabela-operadores tr[data-operador="${op}"] [data-campo$="/${k}"]`));
    expect($$("#tabela-operadores tbody tr").map((t) => t.dataset.operador)).toEqual(["comparador", "limite_numerico", "logico"]);
    expect([cel("comparador", "killed"), cel("comparador", "survived"), cel("comparador", "total")]).toEqual(["2", "1", "3"]);
    expect([cel("limite_numerico", "killed"), cel("limite_numerico", "survived"), cel("limite_numerico", "total")]).toEqual(["2", "1", "3"]);
    expect([cel("logico", "killed"), cel("logico", "survived"), cel("logico", "total")]).toEqual(["2", "0", "2"]);
    expect(cel("logico", "invalid")).toBe("0");
  });
  it("CA-033: mutante sobrevivente", () => {
    const tr = linha(MUTANTE_SOBREVIVENTE);
    expect(col(tr, "operador")).toBe("comparador");
    expect(col(tr, "local")).toBe("app/estoque.py linha 5 · coluna 23");
    expect(col(tr, "original")).toBe(">");
    expect(col(tr, "mutado")).toBe(">=");
    expect(txt(tr.querySelector("[data-estado]"))).toBe("Survived");
    expect(col(tr, "testes")).toBe("lista vazia na fonte");
    expect(txt(tr.querySelector("[data-lacuna]"))).toBe("Possível lacuna nos testes — requer investigação");
  });
  it("CA-034: testes que detectaram na ordem do documento", () => {
    const doc = demoPythonV11();
    const id = "app/estoque.py:9:23:logico:and->or";
    const kt = doc.indicators.code_mutation_score.items.find((x: Doc) => x.id === id).detail.killing_tests;
    expect(kt).toHaveLength(2);
    expect(Array.from(linha(id).querySelectorAll('[data-coluna="testes"] > div')).map(txt)).toEqual(kt);
  });
  it("CA-038: tabela acessível do gráfico com os sete estados", () => {
    const t = $('[data-tabela-grafico="code_mutation_score"]')!;
    expect(Array.from(t.querySelectorAll<HTMLElement>("[data-campo]")).map((e) => e.dataset.campo!.split("/").pop())).toEqual([
      "killed",
      "survived",
      "invalid",
      "equivalent",
      "indeterminate",
      "not_measured",
      "unclassified",
    ]);
  });
});

describe("Code Mutation: 1.0 e estados", () => {
  it("CA-035: 1.0 sem operador separado", () => {
    montar(simulado(), Q);
    expect(txt($('[data-aviso="operador-10"]'))).toBe("O documento não traz o operador de cada mutante; o identificador é mostrado como gravado pelo núcleo.");
    expect($('[data-filtro="operador"]')).toBeNull();
    expect(txt($('[data-bloco="operadores"] .card-body'))).toBe("Detalhe não disponibilizado no documento (contrato 1.0).");
  });
  it("CA-036: simulado desatualizado com app_sha256", () => {
    montar(simulado(), Q);
    const s = sec("code_mutation_score");
    expect(txt(s)).toContain("Desatualizado");
    expect(txt(s.querySelector("[data-divergentes]"))).toContain("app_sha256");
  });
  it("CA-037 e CA-042: estados do M3", () => {
    montar(VALIDAS.estados!(), Q);
    const sq = sec("specification_quality");
    expect(txt(sq.querySelector('[data-campo$="/metric/display"]'))).toBe("N/A");
    expect(txt(sq)).toContain("Não se aplica");
    const cm = sec("code_mutation_score");
    expect(txt(cm)).toContain("Incompleto");
    expect(cm.querySelector('[data-campo$="/metric/display"].sdqe-inferido')).not.toBeNull();
    expect(txt(cm.querySelector("[data-bounds]"))).toBe("intervalo 66.7–77.8");
  });
  it("CA-039 e CA-040: revisão do M1 sem conformidade nem mutação", () => {
    const doc = revisaoM1();
    montar(doc, Q);
    for (const s of ["specification_compliance", "code_mutation_score"]) {
      const el = sec(s);
      expect(txt(el.querySelector('[data-campo$="/metric/display"]'))).toBe("N/A");
      expect(txt(el)).toContain("Sem dados");
      const r = doc.indicators[s].availability_reason;
      expect(txt(el)).toContain(r.message);
      expect(txt(el)).toContain(r.code);
      expect(txt(el.querySelector("[data-resumo]"))).not.toMatch(/\b0(,0)?%/);
    }
    expect(txt($('[data-bloco="criterios"] [data-texto-vazio]'))).toBe("O documento não traz itens para este indicador.");
  });
  it("CA-041: valor null sem motivo", () => {
    const doc = demoPythonV11();
    const ind = doc.indicators.specification_quality;
    ind.availability = "ausente";
    ind.classification = null;
    ind.freshness = null;
    ind.metric = { ...ind.metric, value: null, numerator: null, denominator: null, display: "N/A", evidence: [], inferred: false, bounds: null };
    ind.availability_reason = null;
    montar(doc, Q);
    const s = sec("specification_quality");
    expect(txt(s.querySelector('[data-campo$="/metric/display"]'))).toBe("N/A");
    expect(txt(s)).toContain("motivo não disponibilizado no documento");
  });
  it("CA-043: evidência quebrada do M3 só na seção de mutação", () => {
    const doc = VALIDAS["evidencia-quebrada"]!();
    montar(doc, Q);
    const r = sec("code_mutation_score").querySelector<HTMLElement>("[data-resumo]")!;
    expect(txt(r)).toContain("Integridade da evidência não confirmada.");
    expect(r.dataset.estado).toBe(String(doc.indicators.code_mutation_score.classification));
    for (const s of ["specification_quality", "specification_compliance"]) expect(sec(s).querySelector("[data-integridade]")).toBeNull();
  });
  it("CA-044: ev-inexistente em detail.sources conta como referência do item", () => {
    const doc = VARIANTES_QUALIDADE["ev-inexistente"]!();
    montar(doc, Q);
    const r = sec("code_mutation_score").querySelector<HTMLElement>("[data-resumo]")!;
    expect(txt(r)).toContain("Integridade da evidência não confirmada.");
    expect(r.dataset.estado).toBe(String(doc.indicators.code_mutation_score.classification));
  });
  it("CA-045: desatualizado com latest_attempt", () => {
    const doc = VARIANTES_QUALIDADE["cm-desatualizado"]!();
    montar(doc, Q);
    const s = sec("code_mutation_score");
    expect(txt(s)).toContain("Desatualizado");
    expect(txt(s.querySelector("[data-divergentes]"))).toContain("app_sha256");
    const la = txt(s.querySelector("[data-ultima-tentativa]"));
    for (const v of Object.values(doc.indicators.code_mutation_score.latest_attempt)) expect(la).toContain(String(v));
  });
});

describe("filtros no hash (RF-005)", () => {
  it("CA-046: só a seção pedida", () => {
    montar(demoPythonV11(), `${Q}?indicador=specification_compliance`);
    expect($$("[data-secao]").map((s) => s.dataset.secao)).toEqual(["specification_compliance"]);
  });
  it("CA-047: estados de não conformidade", () => {
    montar(simulado(), `${Q}?indicador=specification_compliance&estado=nao_conforme_confirmado,falha_em_investigacao,nao_verificado`);
    expect(ids("tabela-criterios")).toEqual(["CA-002", "CA-004", "CA-005"]);
  });
  it("CA-048: sobreviventes", () => {
    montar(demoPythonV11(), `${Q}?indicador=code_mutation_score&estado=Survived`);
    expect(ids("tabela-mutantes")).toEqual([MUTANTE_SOBREVIVENTE, "app/estoque.py:5:25:limite_numerico:0->1"]);
  });
  it("CA-049: alertas Critical", () => {
    montar(revisaoM1(), `${Q}?indicador=specification_quality&tipo=alerta&severidade=Critical`);
    expect(ids("tabela-alertas")).toEqual(["AL-001", "AL-002", "AL-003"]);
    expect($('[data-bloco="bloqueados"]')).toBeNull();
  });
  it("CA-050: código", () => {
    montar(revisaoM1(), `${Q}?indicador=specification_quality&codigo=DETALHE_EM_ABERTO`);
    expect(ids("tabela-alertas")).toEqual(["AL-005", "AL-011", "AL-012"]);
  });
  it("CA-051: operador", () => {
    const doc = demoPythonV11();
    montar(doc, `${Q}?indicador=code_mutation_score&operador=limite_numerico`);
    const esperado = doc.indicators.code_mutation_score.items.filter((x: Doc) => x.detail.operator === "limite_numerico").map((x: Doc) => x.id);
    expect(esperado).toHaveLength(3);
    expect(ids("tabela-mutantes")).toEqual(esperado);
  });
  it("CA-052: busca sem diferença de maiúsculas", () => {
    montar(revisaoM1(), `${Q}?indicador=specification_quality&busca=FRONTEIRA`);
    expect(ids("tabela-alertas")).toEqual(["AL-013"]);
  });
  it("CA-053: ordem -id com comparação numérica", () => {
    montar(demoPythonV11(), `${Q}?indicador=code_mutation_score&ordem=-id`);
    const l = ids("tabela-mutantes");
    expect(l[0]).toBe("app/estoque.py:9:36:limite_numerico:100->101");
    expect(l.at(-1)).toBe(MUTANTE_SOBREVIVENTE);
  });
  it("CA-054: filtros desconhecidos e filtros de detalhe em 1.0 viram ignorados", () => {
    montar(demoPythonV11(), `${Q}?indicador=xyz&cor=azul`);
    expect($$("[data-secao]")).toHaveLength(3);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado).sort()).toEqual(["cor=azul", "indicador=xyz"]);
    montar(simulado(), `${Q}?operador=logico`);
    expect($$("#filtros-ignorados [data-ignorado]").map((e) => e.dataset.ignorado)).toEqual(["operador=logico"]);
  });
  it("CA-055: nenhum item e Limpar filtros", () => {
    montar(demoPythonV11(), `${Q}?indicador=specification_compliance&estado=conforme_parcial`);
    const v = $('[data-bloco="criterios"] [data-vazio]')!;
    expect(txt(v.querySelector("[data-texto-vazio]"))).toBe("Nenhum item corresponde aos filtros.");
    expect(v.querySelector("a[data-limpar]")!.getAttribute("href")).toBe("#/qualidade");
  });
  it("CA-056: escolher estado muda o hash e filtra", () => {
    const p = montar(simulado(), Q);
    const sel = $("#filtro-estado-sc") as HTMLSelectElement;
    sel.value = "falha_em_investigacao";
    sel.dispatchEvent(new Event("change"));
    expect(window.location.hash).toContain("estado=falha_em_investigacao");
    p.render(false);
    expect(ids("tabela-criterios")).toEqual(["CA-004"]);
  });
  it("CA-057: busca com marcação aparece literal", () => {
    montar(demoPythonV11(), `${Q}?busca=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E`);
    expect(($("#busca-sc") as HTMLInputElement).value).toBe("<img src=x onerror=alert(1)>");
    expect($("#conteudo img")).toBeNull();
  });
});

describe("painel lateral (RF-006)", () => {
  it("CA-058: fontes do item 001", () => {
    const doc = demoPythonV11();
    montar(doc, Q);
    detalhe("CA-001").click();
    const p = painel()!;
    const req = p.querySelector('[data-fonte="requisito"]')!;
    expect(txt(req.querySelector('[data-detalhe="requirement_id"]'))).toBe("RF-001");
    expect(txt(req.querySelector('[data-detalhe="requirement_title"]'))).toBe("Reserva limitada ao estoque");
    expect(req.querySelector('[data-evidencia="ev-a7b077397633"]')).not.toBeNull();
    const cri = p.querySelector('[data-fonte="criterio"]')!;
    const fields = doc.indicators.specification_compliance.items[0].detail.sources[1].fields;
    expect(Array.from(cri.querySelectorAll<HTMLElement>("[data-detalhe]")).map((e) => e.dataset.detalhe)).toEqual(fields);
    expect(cri.querySelector('[data-evidencia="ev-174311396d02"]')).not.toBeNull();
    expect(divergencias(doc)).toEqual([]);
  });
  it("CA-059 e CA-064: evidência com artifact, pointer, excerpt e aviso de hash", () => {
    const doc = demoPythonV11();
    montar(doc, Q);
    detalhe("CA-001").click();
    const ev = painel()!.querySelector<HTMLElement>('[data-fonte="criterio"] [data-evidencia="ev-174311396d02"]')!;
    expect(txt(ev.querySelector('[data-campo$="/artifact"]'))).toBe("20261206T204351Z-b41e68/coverage");
    expect(txt(ev.querySelector('[data-campo$="/pointer"]'))).toBe("/requirements/0/criteria/0");
    expect(txt(ev.querySelector("pre"))).toBe("Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.");
    const a = doc.artifacts.find((x: Doc) => x.id === "20261206T204351Z-b41e68/coverage");
    expect(txt(ev.querySelector('[data-campo$="/path"]'))).toBe(a.path);
    expect(txt(ev.querySelector('[data-campo$="/sha256"]'))).toBe(a.sha256);
    expect(txt(painel())).toContain("Hash registrado pelo núcleo; o painel não verificou o arquivo.");
    expect(painel()!.querySelectorAll("a[href]")).toHaveLength(0);
  });
  it("CA-060: 1.0 mostra só as evidências do item", () => {
    const doc = simulado();
    montar(doc, Q);
    detalhe("CA-002").click();
    const p = painel()!;
    const it = doc.indicators.specification_compliance.items.find((x: Doc) => x.id === "CA-002");
    expect(p.querySelectorAll("[data-evidencia]")).toHaveLength(it.evidence.length);
    expect(it.evidence).toHaveLength(3);
    expect(txt(p)).toContain("Detalhe não disponibilizado no documento (contrato 1.0).");
    const semExcerpt = it.evidence.filter((id: string) => doc.evidence.find((e: Doc) => e.id === id)?.excerpt == null);
    if (semExcerpt.length) expect(txt(p)).toContain("trecho não disponibilizado no documento");
  });
  it("CA-061: artefato ausente e referência quebrada", () => {
    montar(VALIDAS["evidencia-quebrada"]!(), Q);
    detalhe("app/estoque.py:9:36:limite_numerico:100->99").click();
    const ev = painel()!.querySelector('[data-evidencia="ev-0e2219133ce5"]')!;
    expect(txt(ev)).toContain("Artefato não encontrado no documento");
    fecharPainel(false);
    montar(VARIANTES_QUALIDADE["ev-inexistente"]!(), Q);
    detalhe("CA-001").click();
    const q = painel()!.querySelector('[data-evidencia="ev-inexistente"]')!;
    expect(txt(q)).toBe("Referência quebrada: ev-inexistente");
  });
  it("CA-062: Esc fecha e devolve o foco", () => {
    montar(demoPythonV11(), Q);
    const b = detalhe("CA-001");
    b.focus();
    b.click();
    expect(document.activeElement?.id).toBe("painel-fechar");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(painel()).toBeNull();
    expect(document.activeElement).toBe(b);
  });
  it("CA-063: item no hash abre o painel", () => {
    montar(demoPythonV11(), `${Q}?indicador=specification_compliance&item=CA-004`);
    expect(txt($("#painel-titulo"))).toBe("Detalhe de CA-004");
  });
  it("CA-073 (unidade): textos com marcação ficam literais", () => {
    montar(VARIANTES_QUALIDADE.xss!(), Q);
    expect(col(linha("AL-001"), "mensagem")).toBe(XSS);
    expect(col(linha(MUTANTE_SOBREVIVENTE), "original")).toBe(XSS);
    detalhe("CA-001").click();
    expect(txt(painel()!.querySelector("pre"))).toBe(XSS);
    expect(document.querySelector("#conteudo img, #painel-lateral img")).toBeNull();
  });
});

describe("navegação (RF-007)", () => {
  it("CA-069 (atualizado no M4.6): #/quality-gate abre o relatório do gate, não este", () => {
    montar(demoPythonV11(), "#/quality-gate");
    expect($('[data-secao="specification_quality"]')).toBeNull();
    expect($("#relatorio-quality-gate")).not.toBeNull();
  });
  it("CA-070: barra lateral marca o Quality Report", () => {
    montar(demoPythonV11(), Q);
    expect($('#navigation a[data-rota="qualidade"]')!.getAttribute("aria-current")).toBe("page");
  });
});
