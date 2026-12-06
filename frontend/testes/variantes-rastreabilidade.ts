// M4.2: variantes da demo Python (contrato 1.1) para os critérios da Traceability Matrix. Cada uma
// muda só os campos que o critério cita e continua válida no schema.
import { demoPythonV11, type Doc } from "./variantes";

const rc = (d: Doc) => d.indicators.requirement_coverage;
const sc = (d: Doc) => d.indicators.specification_compliance;
const item = (ind: Doc, id: string) => ind.items.find((x: Doc) => x.id === id);

export const XSS = "<img src=x onerror=alert(1)>";

export const VARIANTES_RASTREABILIDADE: Record<string, () => Doc> = {
  /** CA-016: parcial com partes em aberto, bloqueado, manual com roteiro e exceção humana. */
  "estados-cobertura": () => {
    const d = demoPythonV11();
    const i4 = item(rc(d), "CA-004");
    i4.state = "coberto_parcial";
    i4.detail.status = "coberto_parcial";
    i4.detail.open_parts = ["valor exato do limite"];
    i4.detail.extent = "parcial";
    const i6 = item(rc(d), "CA-006");
    i6.state = "bloqueado_critical";
    i6.detail.status = "bloqueado_critical";
    i6.detail.tests = [];
    i6.origin = null;
    i6.evidence_level = null;
    const i5 = item(rc(d), "CA-005");
    i5.state = "avaliacao_humana";
    i5.detail.status = "avaliacao_humana";
    i5.detail.kind = "manual";
    i5.detail.manual_result = { criterion_id: "CA-005", path: "manual/roteiro-005.md", status: "pendente", observed: null, evidence: null, environment: null, executed_by: null, executed_at: null };
    item(rc(d), "CA-002").detail.exception = true;
    return d;
  },
  /** CA-020: um teste sem critério. */
  "teste-sem-criterio": () => {
    const d = demoPythonV11();
    const t = d.indicators.test_pass_rate;
    t.items[4].detail.criterion_ids = [];
    t.items[4].detail.file = "tests/test_extra.py";
    t.counts.without_criterion = 1;
    return d;
  },
  /** CA-022 a CA-023: registro humano usado no estado e outro só de histórico. */
  "rastreabilidade-humana": () => {
    const d = demoPythonV11();
    const it = item(sc(d), "CA-002");
    const ev = it.evidence[0];
    it.detail.traceability = [
      { evidence: [ev], used_for_state: true, test: "tests.sdqe.test_sdqe_rf_001::test_ca_002_aceita_reserva_igual_ao_estoque", criteria: ["CA-002"], coverage: "integral", origin: "terminal_interativo", author: "pessoa-revisora", valid: true, invalid_reasons: [] },
      { evidence: [ev], used_for_state: false, test: "tests.sdqe.test_sdqe_rf_001::test_antigo", criteria: ["CA-002"], coverage: "parcial", origin: "terminal_interativo", author: "pessoa-revisora", valid: false, invalid_reasons: ["desatualizado"] },
    ];
    return d;
  },
  /** CA-036: evidência do item 001 trocada por um id inexistente. */
  "evidencia-quebrada-cobertura": () => {
    const d = demoPythonV11();
    const it = item(rc(d), "CA-001");
    it.evidence = ["ev-inexistente"];
    it.detail.sources[1].evidence = ["ev-inexistente"];
    return d;
  },
  /** CA-018: critério sem item de mesmo id em specification_compliance. */
  "sem-conformidade": () => {
    const d = demoPythonV11();
    sc(d).items = sc(d).items.filter((x: Doc) => x.id !== "CA-003");
    return d;
  },
  /** CA-042: texto com marcação no critério e no título do requisito. */
  xss: () => {
    const d = demoPythonV11();
    const it = item(rc(d), "CA-001");
    it.detail.text = XSS;
    it.detail.requirement_title = XSS;
    return d;
  },
  /** CA-043: texto de 2.000 caracteres sem espaços. */
  "texto-longo": () => {
    const d = demoPythonV11();
    item(rc(d), "CA-001").detail.text = "x".repeat(2000);
    return d;
  },
};
