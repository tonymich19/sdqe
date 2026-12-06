// M4.5: variantes da demo Python (contrato 1.1) para o Change Impact Report. Cada uma muda só os
// campos que o critério cita, segue as regras do núcleo (coverage_impact.impact) e continua
// válida no schema.
import { demoPythonV11, type Doc } from "./variantes";

export const XSS = "<img src=x onerror=alert(1)>";
const ci = (d: Doc) => d.change_impact;

export const VARIANTES_IMPACTO: Record<string, () => Doc> = {
  /** CA-004: nenhuma execução gravou impact.json. */
  ausente: () => {
    const d = demoPythonV11();
    d.change_impact = { availability: "ausente", availability_reason: { code: "sem_impacto", evidence: [], items: [], message: "nenhuma execução gravou impact.json" }, freshness: null, mismatched_inputs: [], run_id: null };
    return d;
  },
  /** CA-012, CA-015, CA-019, CA-020: requisitos alterado e adicionado, critérios adicionado e removido. */
  mudancas: () => {
    const d = demoPythonV11();
    const x = ci(d).detail;
    x.requirements = [
      { requirement_id: "RF-003", change: "alterado", fields_changed: ["title"], tests_to_review: ["tests/sdqe/test_sdqe_rf_003.py"] },
      { requirement_id: "RF-004", change: "adicionado", fields_changed: [], tests_to_review: [] },
    ];
    x.criteria.push(
      { criterion_id: "CA-007", requirement_id: "RF-004", change: "adicionado", before: null, after: "Ao cancelar o pedido, o estoque reservado deve ser liberado.", tests_to_review: [], coverage_gap: true },
      { criterion_id: "CA-005", requirement_id: "RF-003", change: "removido", before: "Ao confirmar o pedido, a entrega deve ocorrer em prazo razoável.", after: null, tests_to_review: [], coverage_gap: false },
    );
    x.criteria_to_revalidate = ["CA-006", "CA-007"];
    x.tests_to_review = ["tests/sdqe/test_sdqe_rf_002.py", "tests/sdqe/test_sdqe_rf_003.py"];
    return d;
  },
  /** CA-018: regra do PRD alterada. */
  prd: () => {
    const d = demoPythonV11();
    ci(d).detail.prd_rules_changed = ["R-01"];
    return d;
  },
  /** CA-008: impacto de uma execução com entradas diferentes das atuais. */
  desatualizado: () => {
    const d = demoPythonV11();
    ci(d).freshness = "desatualizado";
    ci(d).mismatched_inputs = ["tests_sha256"];
    return d;
  },
  /** CA-009: evidência do impacto trocada por um id inexistente. */
  "evidencia-quebrada-impacto": () => {
    const d = demoPythonV11();
    ci(d).detail.sources[0].evidence = ["ev-inexistente"];
    return d;
  },
  /** CA-028: texto com marcação no critério e no teste. */
  xss: () => {
    const d = demoPythonV11();
    ci(d).detail.criteria[0].after = XSS;
    ci(d).detail.tests_to_review = [XSS];
    return d;
  },
  /** CA-029: texto de 2.000 caracteres sem espaços. */
  "texto-longo": () => {
    const d = demoPythonV11();
    ci(d).detail.criteria[0].after = "x".repeat(2000);
    return d;
  },
};
