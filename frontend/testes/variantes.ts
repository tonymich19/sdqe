// Documentos de teste: os reais (simulado do M2 e demos Python e TypeScript gerados pelo núcleo)
// e variantes montadas a partir do simulado para exercitar estados que ele não tem. Variantes
// válidas precisam passar no schema; as inválidas são recusadas de propósito.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const aqui = dirname(fileURLToPath(import.meta.url));
export const REPO = join(aqui, "..", "..");
export const CAMINHO_SIMULADO = join(REPO, "design-system", "adminlte-design-system", "assets", "sdqe", "dados", "indicators.v1.simulado.json");
export const CAMINHO_DEMO_PY = join(aqui, "dados", "demo-python.json");
export const CAMINHO_DEMO_TS = join(aqui, "dados", "demo-ts.json");

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Doc = any;

const ler = (p: string): Doc => JSON.parse(readFileSync(p, "utf8"));
export const simulado = (): Doc => ler(CAMINHO_SIMULADO);
export const demoPython = (): Doc => ler(CAMINHO_DEMO_PY);
export const demoTs = (): Doc => ler(CAMINHO_DEMO_TS);
// M4.0: documentos 1.1 calculados pelo núcleo a partir das demos congeladas em
// tests/fixtures/indicadores-1.0/ e a projeção 1.0 de cada um (gerar_dados_painel.py).
const dado = (nome: string) => (): Doc => ler(join(aqui, "dados", `${nome}.json`));
// M4.1: revisão do M1 em contrato 1.1 (15 alertas reais, 3 bloqueados), gerada no M4.0.
export const CAMINHO_REVISAO_M1 = join(REPO, "docs", "dashboard", "m4", "m4.0", "exemplos", "revisao-m1-indicators-1.1.json");
export const revisaoM1 = (): Doc => ler(CAMINHO_REVISAO_M1);
export const demoPythonV11 = (): Doc => ler(join(aqui, "dados", "demo-python-1.1.json"));
export const PARES_1_1: Record<string, [() => Doc, () => Doc]> = {
  "demo-python": [dado("demo-python-1.1"), dado("demo-python-1.1-projecao-1.0")],
  "demo-ts": [dado("demo-ts-1.1"), dado("demo-ts-1.1-projecao-1.0")],
};

const XSS = ["<img src=x onerror=\"window.__xss=1\">", "</script><script>window.__xss=2</script>", "javascript:window.__xss=3", "\u2028&amp;"];

function semMedida(ind: Doc, disponibilidade: string, code: string, message: string): void {
  ind.availability = disponibilidade;
  ind.classification = null;
  if (disponibilidade === "ausente") ind.freshness = null;
  ind.metric = { ...ind.metric, value: null, numerator: null, denominator: null, display: "N/A", evidence: [], inferred: false, bounds: null };
  ind.availability_reason = { code, message, items: [], evidence: [] };
}

/** Variantes válidas no schema. */
export const VALIDAS: Record<string, () => Doc> = {
  "gate-incompleto": () => {
    const d = simulado();
    Object.assign(d.indicators.quality_gate.gate, { status: "incompleto", code: 2, reasons: [{ code: "etapa_incompleta", artifact: "manifest.json", items: ["execution"] }] });
    return d;
  },
  "gate-aprovado": () => {
    const d = simulado();
    Object.assign(d.indicators.quality_gate.gate, { status: "aprovado", code: 0, reasons: [] });
    return d;
  },
  "gate-aprovado-com-excecoes": () => {
    const d = simulado();
    Object.assign(d.indicators.quality_gate.gate, {
      status: "aprovado_com_excecoes",
      code: 0,
      reasons: [{ code: "excecao_humana", artifact: "analysis.json", items: ["CA-001"] }],
    });
    return d;
  },
  "gate-nulo": () => {
    const d = simulado();
    const g = d.indicators.quality_gate;
    g.gate = null;
    semMedida(g, "ausente", "gate_nao_gravado", "nenhuma execução gravou o gate");
    return d;
  },
  "gate-12-itens": () => {
    const d = simulado();
    d.indicators.quality_gate.gate.reasons[0].items = Array.from({ length: 12 }, (_, i) => `CA-${String(i + 1).padStart(3, "0")}`);
    return d;
  },
  "cobertura-ausente": () => {
    const d = simulado();
    const rc = d.indicators.requirement_coverage;
    semMedida(rc, "ausente", "cobertura_nao_medida", "cobertura não medida: nenhum teste executado");
    rc.counts = {};
    rc.secondary_metrics = [];
    rc.items = [];
    rc.reasons = [];
    return d;
  },
  estados: () => {
    // incompleto com inferência e bounds, inválido, não se aplica, origem real/não declarada/nula
    const d = simulado();
    const cm = d.indicators.code_mutation_score;
    cm.availability = "incompleto";
    cm.classification = "atencao";
    cm.metric.inferred = true;
    cm.metric.bounds = { low: 66.7, high: 77.8 };
    cm.data_origin = "real";
    const tpr = d.indicators.test_pass_rate;
    semMedida(tpr, "invalido", "artefato_invalido", "artefato inválido: não passa no contrato do formato detectado");
    tpr.data_origin = "nao_declarada";
    const sq = d.indicators.specification_quality;
    semMedida(sq, "nao_aplicavel", "nao_aplicavel", "não se aplica a este projeto");
    sq.data_origin = null;
    const sc = d.indicators.specification_compliance;
    sc.metric = { ...sc.metric, value: null, numerator: null, denominator: null, display: "N/A", evidence: [] };
    sc.availability_reason = null;
    return d;
  },
  real: () => {
    const d = simulado();
    d.project.data_origin = "real";
    for (const ind of Object.values(d.indicators) as Doc[]) ind.data_origin = "real";
    for (const r of d.runs) r.data_origin = "real";
    return d;
  },
  "nao-declarada": () => {
    const d = simulado();
    d.project.data_origin = "nao_declarada";
    for (const ind of Object.values(d.indicators) as Doc[]) ind.data_origin = "nao_declarada";
    return d;
  },
  desatualizado: () => {
    const d = simulado();
    d.as_of = null;
    d.snapshot.completeness = { complete: false, missing: ["coverage"], incomplete: ["mutation"], invalid: [] };
    for (const n of ["requirement_coverage", "test_pass_rate"]) {
      d.indicators[n].freshness = "desatualizado";
      d.indicators[n].mismatched_inputs = ["tests_sha256"];
    }
    d.snapshot.temporal = { consistent: false, stale: ["code_mutation_score", "specification_mutation_score", "requirement_coverage", "test_pass_rate"] };
    return d;
  },
  "evidencia-quebrada": () => {
    const d = simulado();
    d.indicators.test_pass_rate.metric.evidence = ["ev-inexistente"];
    d.evidence[0].artifact = "run-x/inexistente";
    return d;
  },
  xss: () => {
    const d = simulado();
    const [a, b, c, e] = XSS as [string, string, string, string];
    d.as_of = a;
    d.indicators.specification_quality.reasons[0].message = b;
    d.indicators.specification_quality.label = a;
    d.indicators.requirement_coverage.reasons[0].items = [c, a];
    d.indicators.quality_gate.gate.reasons[0].code = a;
    d.indicators.quality_gate.gate.reasons[0].items = [b, c];
    d.indicators.quality_gate.source.run_id = b;
    d.indicators.specification_mutation_score.availability_reason.message = a + e;
    d.indicators.test_pass_rate.secondary_metrics[0].label = b;
    d.snapshot.temporal.stale = [a];
    return d;
  },
};

/** Variantes recusadas pelo schema ou pelos identificadores. */
export const INVALIDAS: Record<string, () => Doc> = {
  "versao-errada": () => ({ ...simulado(), indicators_version: "1.0.0" }),
  "ausente-adequado": () => {
    const d = simulado();
    d.indicators.test_pass_rate.availability = "ausente";
    d.indicators.test_pass_rate.classification = "adequado";
    return d;
  },
  "sem-snapshot": () => {
    const d = simulado();
    delete d.snapshot;
    return d;
  },
  "incompleto-adequado": () => {
    const d = simulado();
    d.indicators.requirement_coverage.availability = "incompleto";
    d.indicators.requirement_coverage.classification = "adequado";
    return d;
  },
  "valor-sem-evidencia": () => {
    const d = simulado();
    d.indicators.test_pass_rate.metric.evidence = [];
    return d;
  },
  "nao-objeto": () => [1, 2, 3],
};

export const REAIS: Record<string, () => Doc> = {
  simulado,
  "demo-python": demoPython,
  "demo-ts": demoTs,
  "demo-python-1.1": PARES_1_1["demo-python"]![0],
  "demo-python-1.1-projecao": PARES_1_1["demo-python"]![1],
  "demo-ts-1.1": PARES_1_1["demo-ts"]![0],
  "demo-ts-1.1-projecao": PARES_1_1["demo-ts"]![1],
  "revisao-m1-1.1": revisaoM1,
};
