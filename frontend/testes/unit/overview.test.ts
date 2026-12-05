// RF-000 e RF-004 a RF-008: o Overview mostra campos do documento, sem calcular nada.
import { describe, expect, it } from "vitest";
import { REAIS, VALIDAS } from "../variantes";
import { $, $$, divergencias, montar, numerosSemCampo, texto } from "./apoio";

const atalhoTxt = (ind: string) => texto(`[data-atalho="${ind}"]`);
const card = (ind: string) => $(`[data-indicador="${ind}"]`)!;

describe("CA-001 e CA-066: todo número exibido é campo do documento", () => {
  for (const [nome, f] of Object.entries({ ...REAIS, ...VALIDAS })) {
    it(nome, () => {
      const doc = f();
      montar(doc);
      expect($("#estado-invalido")).toBeNull();
      expect(divergencias(doc)).toEqual([]);
      expect(numerosSemCampo($("#conteudo")!)).toEqual([]);
    });
  }
});

describe("Quality Gate (RF-004)", () => {
  it("CA-022: reprovado com perfil, código, run_id e três motivos", () => {
    const doc = REAIS.simulado!();
    montar(doc);
    const g = $("#gate")!;
    expect(g.className).toContain("callout-danger");
    expect(g.querySelector(".bi-shield-x")).not.toBeNull();
    expect(texto("#gate .sdqe-gate-status")).toBe("Reprovado");
    expect(texto("#gate")).toContain("perfil padrao · código de saída 1 · execução 20261204T220143Z-03a533");
    expect(g.querySelectorAll("ul > li")).toHaveLength(3);
    expect(texto("#gate")).toContain("criterio_sem_teste em coverage.json: CA-005");
  });
  it("CA-023: incompleto", () => {
    montar(VALIDAS["gate-incompleto"]!());
    expect($("#gate")!.className).toMatch(/callout-warning.*sdqe-gate-incompleto/);
    expect(texto("#gate .sdqe-gate-status")).toBe("Incompleto");
  });
  it("CA-024: aprovado sem motivos", () => {
    montar(VALIDAS["gate-aprovado"]!());
    expect($("#gate")!.className).toContain("callout-success");
    expect(texto("#gate")).toContain("Aprovado");
    expect(texto("#gate")).toContain("nenhum motivo");
  });
  it("Human Override CA-037/CA-045: aprovado com exceções é estado próprio, nunca 'Aprovado'", () => {
    montar(VALIDAS["gate-aprovado-com-excecoes"]!());
    const g = $("#gate")!;
    expect(g.dataset.estado).toBe("aprovado_com_excecoes");
    expect(texto("#gate .sdqe-gate-status")).toBe("Aprovado com exceções");
    expect(g.className).toContain("callout-info");
    expect(g.className).not.toContain("callout-success");
    expect(g.querySelector(".bi-shield-fill-exclamation")).not.toBeNull();
    expect(g.querySelector(".bi-shield-check")).toBeNull();
    expect(texto("#gate")).toContain("excecao_humana em analysis.json: CA-001");
  });
  it("CA-025: gate nulo mostra N/A e o motivo", () => {
    montar(VALIDAS["gate-nulo"]!());
    const g = $("#gate")!;
    expect(g.className).not.toMatch(/callout-(success|danger|warning)/);
    expect(texto("#gate")).toContain("N/A");
    expect(texto("#gate")).toContain("nenhuma execução gravou o gate (gate_nao_gravado)");
  });
  it("CA-026: 12 itens, 10 visíveis e 2 recolhidos", () => {
    montar(VALIDAS["gate-12-itens"]!());
    const li = $("#gate ul > li")!;
    expect(li.querySelectorAll(".badge")).toHaveLength(12);
    const det = li.querySelector("details")!;
    expect(det.querySelector("summary")!.textContent).toBe("Ver todos os itens");
    expect(det.querySelectorAll(".badge")).toHaveLength(2);
  });
});

describe("atalhos (RF-005)", () => {
  it("CA-027: seis atalhos na ordem com os números do documento", () => {
    montar(REAIS.simulado!());
    const boxes = $$("#atalhos .small-box");
    expect(boxes.map((b) => b.querySelector("p")!.textContent)).toEqual([
      "Problemas na especificação",
      "Critérios sem cobertura",
      "Problemas de conformidade",
      "Falhas na execução de testes",
      "Mutantes de código sobreviventes",
      "Mutantes de especificação sobreviventes",
    ]);
    expect(boxes.map((b) => b.querySelector("h3 > span")!.textContent)).toEqual(["0", "1", "1", "2", "2", "N/A"]);
  });
  it("CA-028: fundo e selo seguem a classificação", () => {
    montar(REAIS.simulado!());
    const esperado: Record<string, [string, string]> = {
      critico: ["text-bg-danger", "Crítico"],
      atencao: ["text-bg-warning", "Atenção"],
      adequado: ["text-bg-success", "Adequado"],
      null: ["text-bg-secondary", "Sem classificação"],
    };
    for (const b of $$("#atalhos .small-box")) {
      const [fundo, rot] = esperado[b.dataset.estado!]!;
      expect(b.classList.contains(fundo)).toBe(true);
      expect(b.querySelector(".sdqe-selo")!.textContent).toBe(rot);
    }
    montar(VALIDAS["gate-aprovado"]!());
    const d = REAIS["demo-python"]!();
    montar(d);
    expect($('[data-atalho="test_pass_rate"]')!.className).toContain("text-bg-success");
  });
  it("CA-029: conformidade separa confirmada, em investigação e não verificado", () => {
    montar(REAIS.simulado!());
    const t = atalhoTxt("specification_compliance");
    expect(t).toContain("1 confirmada por pessoa");
    const apoio = $$('[data-atalho="specification_compliance"] .sdqe-apoio').map((e) => e.textContent!.trim());
    expect(apoio).toEqual(["Em investigação (não confirmada): 1", "Não verificado: 1"]);
    expect(t).toContain("não conformidade confirmada por pessoa: CA-002");
  });
  it("CA-030: mutação da spec sem medida é N/A, nunca 0", () => {
    montar(REAIS.simulado!());
    const b = $('[data-atalho="specification_mutation_score"]')!;
    expect(b.querySelector("h3")!.textContent).toBe("N/A");
    expect(b.textContent).toContain("nenhum mutante Killed ou Survived");
    expect(b.querySelector('[data-campo$="/counts/survived"]')).toBeNull();
  });
  it("CA-031: cobertura ausente é N/A com o motivo e fundo secundário", () => {
    montar(VALIDAS["cobertura-ausente"]!());
    const b = $('[data-atalho="requirement_coverage"]')!;
    expect(b.className).toContain("text-bg-secondary");
    expect(b.querySelector("h3")!.textContent).toBe("N/A");
    expect(b.textContent).toContain("cobertura não medida: nenhum teste executado");
  });
  it("CA-032: mutante sobrevivente é possível lacuna, nunca defeito confirmado", () => {
    montar(REAIS.simulado!());
    expect(atalhoTxt("code_mutation_score")).toContain("Possível lacuna nos testes — requer investigação");
    expect(texto("#conteudo")).not.toContain("Lacuna nos testes, não defeito confirmado");
    expect(atalhoTxt("test_pass_rate")).toContain("falha de teste ainda não é defeito confirmado");
    for (const b of $$("#atalhos .small-box")) {
      const sem = (b.textContent ?? "").replace(/não é defeito confirmado|não defeito confirmado/g, "");
      expect(sem).not.toContain("defeito confirmado");
    }
  });
  it("CA-033: rodapés com os filtros dos atalhos", () => {
    montar(REAIS.simulado!());
    expect($$("#atalhos .small-box-footer").map((a) => a.getAttribute("href"))).toEqual([
      "#/qualidade?indicador=specification_quality&tipo=alerta",
      "#/rastreabilidade?estado=sem_teste",
      "#/qualidade?indicador=specification_compliance&estado=nao_conforme_confirmado,falha_em_investigacao,nao_verificado",
      "#/execucao?estado=falhou",
      "#/qualidade?indicador=code_mutation_score&estado=Survived",
      "#/mutacao-spec?estado=Survived",
    ]);
  });
  it("CA-005 e CA-078: sem motivo, N/A com o aviso; motivo fora da lista preferida usa o primeiro", () => {
    const d = VALIDAS.estados!();
    montar(d);
    expect(atalhoTxt("specification_compliance")).toContain("N/A");
    expect(atalhoTxt("specification_compliance")).toContain("motivo não disponibilizado no documento");
    const d2 = REAIS.simulado!();
    d2.indicators.requirement_coverage.reasons = [{ code: "outro", message: "motivo qualquer", items: [], evidence: [] }];
    d2.indicators.test_pass_rate.counts = { passou: 3, total: 5 };
    montar(d2);
    expect(atalhoTxt("requirement_coverage")).toContain("motivo qualquer");
    expect(atalhoTxt("test_pass_rate")).toContain("N/A");
    const d3 = REAIS.simulado!();
    d3.indicators.test_pass_rate.counts = { falhou: 2 };
    d3.indicators.specification_quality.reasons = [];
    d3.indicators.requirement_coverage.reasons[0].items = ["A", "B", "C", "D", "E", "F"];
    montar(d3);
    expect(atalhoTxt("test_pass_rate")).toContain("Não executaram: N/A");
    expect(atalhoTxt("requirement_coverage")).toContain("(lista completa no relatório)");
  });
});

describe("cards (RF-006)", () => {
  it("CA-034: seis cards com os labels do documento e o gate", () => {
    const d = REAIS.simulado!();
    montar(d);
    const cards = $$("#indicadores .sdqe-indicador");
    expect(cards).toHaveLength(6);
    expect(cards.map((c) => c.querySelector(".card-title")!.textContent)).toEqual(
      ["specification_quality", "requirement_coverage", "specification_compliance", "test_pass_rate", "code_mutation_score", "specification_mutation_score"].map((n) => d.indicators[n].label),
    );
    expect($("#gate")).not.toBeNull();
  });
  it("CA-035: Test Pass Rate com a secundária N/A sem motivo no contrato", () => {
    montar(REAIS.simulado!());
    const t = card("test_pass_rate").textContent!.replace(/\s+/g, " ");
    expect(t).toContain("60,0%");
    expect(t).toContain("3 de 5 testes passaram");
    expect(t).toContain("Manual Pass Rate: N/A");
    expect(t).toContain("motivo não disponibilizado no documento");
  });
  it("CA-036 e CA-037: disponibilidade muda a forma; inválido nunca vermelho", () => {
    montar(VALIDAS.estados!());
    expect(card("code_mutation_score").className).toContain("sdqe-disp-incompleto");
    expect(card("code_mutation_score").textContent).toContain("Incompleto");
    const inv = card("test_pass_rate");
    expect(inv.className).toContain("sdqe-disp-invalido");
    expect(inv.className).not.toMatch(/card-(danger|warning|success)/);
    expect(inv.textContent).toContain("Inválido");
    expect(inv.textContent).toContain("artefato_invalido");
    expect(card("specification_quality").textContent).toContain("Não se aplica");
    montar(VALIDAS["cobertura-ausente"]!());
    expect(card("requirement_coverage").className).toContain("sdqe-disp-ausente");
    expect(card("requirement_coverage").textContent).toContain("Sem dados");
  });
  it("CA-004 e CA-005: card sem medida mostra metric.display, a mensagem e o código do motivo", () => {
    montar(REAIS.simulado!());
    const c = card("specification_mutation_score");
    expect(c.querySelector(".sdqe-valor")!.textContent).toBe("N/A");
    expect(c.textContent!.replace(/\s+/g, " ")).toContain("Motivo: nenhum mutante Killed ou Survived (sem_mutantes_pontuaveis)");
    montar(VALIDAS.estados!());
    expect(card("specification_compliance").textContent).toContain("Motivo: motivo não disponibilizado no documento");
  });
  it("CA-038: inferência com bounds", () => {
    montar(VALIDAS.estados!());
    const c = card("code_mutation_score");
    expect(c.querySelector(".sdqe-valor .sdqe-inferido")).not.toBeNull();
    expect(c.textContent).toContain("Inferido");
    expect(c.textContent!.replace(/\s+/g, " ")).toContain("entre 66,7% e 77,8%");
  });
  it("CA-039: mutação desatualizada com mismatched_inputs", () => {
    montar(REAIS.simulado!());
    expect(card("code_mutation_score").textContent).toContain("Desatualizado");
    expect(card("code_mutation_score").textContent).toContain("Entrada que mudou desde a medição: app_sha256");
    expect(card("specification_mutation_score").textContent!.replace(/\s+/g, " ")).toContain("Entradas que mudaram desde a medição: app_sha256, traceability_sha256");
  });
  it("CA-040: origem real sem faixa de simulado", () => {
    montar(VALIDAS.real!());
    expect($(".ribbon")).toBeNull();
    expect($("#faixa-simulado")).toBeNull();
    for (const c of $$("#indicadores .sdqe-indicador")) expect(c.textContent).toContain("Real");
  });
  it("CA-041: simulado com faixa em cada card e na página", () => {
    montar(REAIS.simulado!());
    expect($$("#indicadores .ribbon").map((r) => r.textContent)).toEqual(Array(6).fill("Simulado"));
    expect(texto("#faixa-simulado")).toContain("Dados simulados.");
  });
  it("CA-042: origem não declarada e não informada", () => {
    montar(VALIDAS.estados!());
    expect(card("test_pass_rate").textContent).toContain("Origem não declarada");
    expect(card("test_pass_rate").querySelector(".ribbon")).toBeNull();
    expect(card("specification_quality").textContent).toContain("Origem não informada");
  });
  it("anotações por tipo de motivo", () => {
    montar(REAIS.simulado!());
    expect(card("code_mutation_score").textContent).toContain("(possível lacuna nos testes — requer investigação)");
    expect($('[data-motivos="specification_compliance"] [data-code="nao_conforme_confirmado"]')!.textContent).toContain("Revisada");
    expect($('[data-motivos="requirement_coverage"] [data-code="evidencia_experimental"]')!.textContent).toContain("Experimental");
    expect($('[data-motivos="specification_compliance"] [data-code="falha_em_investigacao"] .bi-search')).not.toBeNull();
  });
});

describe("gráficos: listas em texto (RF-007)", () => {
  it("CA-043 e CA-070: cinco gráficos com as partes na ordem", () => {
    montar(REAIS.simulado!());
    expect($$("canvas[data-grafico]")).toHaveLength(5);
    const lista = (id: string) => $$(`[data-legenda="${id}"] li`).map((l) => l.textContent);
    expect(lista("grafico-testes")).toEqual(["Passou: 3", "Falhou: 2", "Não executou: 0"]);
    expect(lista("grafico-cobertura")).toEqual(["Cobertos: 5", "Parciais: 0", "Sem teste: 1", "Bloqueados: 0", "Manuais: 0", "Não medidos: 0"]);
    expect(lista("grafico-code").slice(0, 2)).toEqual(["Killed: 6", "Survived: 2"]);
  });
  it("CA-044: counts vazio tira só aquele gráfico", () => {
    montar(VALIDAS["cobertura-ausente"]!());
    expect($("#grafico-cobertura")).toBeNull();
    expect($$("canvas[data-grafico]")).toHaveLength(4);
  });
});

describe("situação dos dados (RF-008)", () => {
  it("CA-046 e CA-019: simulado", () => {
    montar(REAIS.simulado!());
    const t = texto("#situacao");
    expect(t).toContain("Consistência temporal: false. Desatualizados: code_mutation_score, specification_mutation_score");
    expect(t).toContain("Completude: true. missing: vazia; incomplete: vazia; invalid: vazia.");
    expect(t).toContain("crítico 4 · atenção 2 · adequado 0 · sem classificação 1");
    expect(t).toContain("todas as referências de evidência do documento existem");
  });
  it("CA-047 e CA-048: as_of nulo e completude falsa", () => {
    montar(VALIDAS.desatualizado!());
    expect(texto(".app-content-header")).toContain("data não informada no documento");
    expect(texto("#situacao")).toContain("Completude: false. missing: coverage; incomplete: mutation; invalid: vazia.");
    expect(card("requirement_coverage").textContent).toContain("tests_sha256");
  });
  it("CA-049: origem não declarada na barra, sem faixa", () => {
    montar(VALIDAS["nao-declarada"]!());
    expect($("#faixa-simulado")).toBeNull();
    expect(texto("#origem-dados")).toBe("Origem dos dados: Origem não declarada");
  });
  it("CA-020: referência quebrada listada sem mudar o indicador", () => {
    const d = VALIDAS["evidencia-quebrada"]!();
    montar(d);
    expect($('[data-quebra="/indicators/test_pass_rate/metric/evidence/0"]')!.textContent).toContain("ev-inexistente");
    expect($('[data-quebra="/evidence/0/artifact"]')).not.toBeNull();
    expect(card("test_pass_rate").querySelector(".sdqe-valor")!.textContent).toBe("60,0%");
    expect(card("test_pass_rate").dataset.estado).toBe("critico");
  });
  it("CA-080: aviso de integridade no card afetado, com a classificação preservada", () => {
    const d = VALIDAS["evidencia-quebrada"]!();
    montar(d);
    const aviso = card("test_pass_rate").querySelector('[data-integridade="nao-confirmada"]')!;
    expect(aviso.textContent).toContain("Integridade da evidência não confirmada.");
    expect(aviso.textContent).toContain("A classificação mostrada é a recebida do núcleo, sem alteração");
    expect(aviso.textContent).toContain("não deve ser tratada como plenamente confiável");
    expect(card("test_pass_rate").dataset.estado).toBe("critico");
    expect(card("test_pass_rate").textContent).toContain("Crítico");
    // a evidência citada por code_mutation_score aponta para um artifact inexistente: afeta por tabela
    expect(card("code_mutation_score").querySelector('[data-integridade="nao-confirmada"]')).not.toBeNull();
    expect(card("code_mutation_score").dataset.estado).toBe(String(d.indicators.code_mutation_score.classification));
    expect(card("requirement_coverage").querySelector("[data-integridade]")).toBeNull();
    expect(atalhoTxt("test_pass_rate")).toContain("Evidência não confirmada");
    expect($('[data-atalho="requirement_coverage"] [data-integridade]')).toBeNull();
  });
  it("CA-081: documento íntegro não mostra aviso de integridade", () => {
    for (const f of Object.values(REAIS)) {
      montar(f());
      expect($$("[data-integridade], [data-aviso-gate]")).toHaveLength(0);
    }
  });
  it("CA-082: Quality Gate com aviso e decisão do núcleo preservada", () => {
    const d = VALIDAS["evidencia-quebrada"]!();
    montar(d);
    const aviso = $('#gate [data-aviso-gate="integridade"]')!;
    expect(aviso.textContent).toContain("O documento tem referências de evidência quebradas");
    expect(aviso.textContent).toContain("não foi recalculada pelo painel");
    expect(aviso.textContent).not.toContain("ligadas ao próprio Quality Gate");
    expect(texto("#gate .sdqe-gate-status")).toBe("Reprovado");
    expect($("#gate")!.dataset.estado).toBe("reprovado");
    const g = VALIDAS["evidencia-quebrada"]!();
    g.indicators.quality_gate.metric.evidence = ["ev-gate-inexistente"];
    montar(g);
    expect(texto('#gate [data-aviso-gate="integridade"]')).toContain("inclusive ligadas ao próprio Quality Gate");
    const n = VALIDAS["gate-nulo"]!();
    n.indicators.test_pass_rate.metric.evidence = ["ev-inexistente"];
    montar(n);
    expect($('#gate [data-aviso-gate="integridade"]')).not.toBeNull();
  });
  it("CA-083: integridade referencial não se apresenta como verificação de hash", () => {
    for (const d of [REAIS.simulado!(), VALIDAS["evidencia-quebrada"]!()]) {
      montar(d);
      expect(texto("#integridade")).toContain("Integridade referencial");
      expect(texto("#sem-verificacao-hash")).toContain("não verificou criptograficamente os hashes (sha256)");
      expect(texto("#conteudo")).not.toMatch(/hash(es)? (verificad|conferid)|verificamos|integridade (criptográfica )?confirmada/i);
    }
  });
  it("classificações ausentes no snapshot", () => {
    const d = REAIS.simulado!();
    d.snapshot.quality.counts = {};
    montar(d);
    expect(texto("#situacao")).toContain("Classificações: não informadas no documento");
  });
});

describe("CA-075: nenhum estado só por cor", () => {
  for (const nome of ["simulado", "estados", "gate-nulo", "desatualizado"]) {
    it(nome, () => {
      montar((REAIS[nome] ?? VALIDAS[nome])!());
      const ROT: Record<string, string> = {
        critico: "Crítico", atencao: "Atenção", adequado: "Adequado", null: "Sem classificação",
        disponivel: "Disponível", incompleto: "Incompleto", invalido: "Inválido", ausente: "Sem dados", nao_aplicavel: "Não se aplica",
        atual: "Atual", desatualizado: "Desatualizado", aprovado: "Aprovado", reprovado: "Reprovado", true: "true", false: "false",
      };
      const DISP: Record<string, string> = { invalido: "Inválido", ausente: "Sem dados", nao_aplicavel: "Não se aplica" };
      const falhas: string[] = [];
      for (const e of $$("[data-estado-de]")) {
        const de = e.getAttribute("data-estado-de")!;
        const est = e.getAttribute("data-estado")!;
        const t = e.textContent ?? "";
        let esperado = ROT[est] ?? "";
        if (de.endsWith("/freshness") && est === "null") esperado = "Atualidade não informada";
        if (de.endsWith("/gate") && est === "null") esperado = "N/A";
        if (de.endsWith("/data_origin")) continue; // origem tem teste próprio (CA-040 a CA-042)
        if (de.endsWith("/metric/inferred")) esperado = "Inferido";
        if (de.endsWith("/classification") && e.classList.contains("card")) {
          const disp = e.querySelector('[data-estado-de$="/availability"]')?.getAttribute("data-estado") ?? "";
          if (DISP[disp]) esperado = DISP[disp]!;
        }
        if (!esperado || !t.includes(esperado)) falhas.push(`${de}=${est}: esperado "${esperado}"`);
      }
      expect(falhas).toEqual([]);
    });
  }
});

describe("CA-058: XSS no documento vira texto", () => {
  it("nenhum elemento criado a partir do texto", () => {
    const d = VALIDAS.xss!();
    montar(d);
    expect($$("#conteudo img")).toHaveLength(0);
    expect($$("#conteudo script")).toHaveLength(0);
    expect(texto(".app-content-header")).toContain('<img src=x onerror="window.__xss=1">');
    expect(texto("#gate")).toContain("</script><script>window.__xss=2</script>");
    expect($$("#conteudo a[href]").every((a) => a.getAttribute("href")!.startsWith("#/"))).toBe(true);
    expect(divergencias(d)).toEqual([]);
  });
});
