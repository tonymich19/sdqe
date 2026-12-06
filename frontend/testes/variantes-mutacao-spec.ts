// M4.4: variantes da demo Python (contrato 1.1) para o Specification Mutation Report. Cada uma
// muda só os campos que o critério cita; contagens, breakdown e métrica seguem a regra do núcleo
// (calculos.mutation_score) para os estados da variante, e o documento continua válido no schema.
import { demoPythonV11, type Doc } from "./variantes";

export const XSS = "<img src=x onerror=alert(1)>";
const smut = (d: Doc) => d.indicators.specification_mutation_score;

const CHAVE: Record<string, string> = {
  Killed: "killed",
  Survived: "survived",
  Invalid: "invalid",
  Equivalent: "equivalent",
  Indeterminado: "indeterminate",
  "Não medido": "not_measured",
  sem_classificacao: "unclassified",
};

const pct = (n: number, d: number) => Math.round((n * 1000) / d) / 10;
const exibir = (v: number) => `${v.toFixed(1).replace(".", ",")}%`;

/** Recalcula, como o núcleo grava, as contagens, o breakdown e as métricas de uma variante. */
function regravar(d: Doc): void {
  const ind = smut(d);
  const zero = () => Object.fromEntries([...Object.values(CHAVE), "total"].map((k) => [k, 0]));
  const counts: Record<string, number> = zero();
  const ops: Record<string, Record<string, number>> = {};
  for (const it of ind.items) {
    const k = CHAVE[it.state]!;
    counts[k]!++;
    counts.total!++;
    const o = (ops[it.detail.operator] ??= zero());
    o[k]!++;
    o.total!++;
  }
  ind.counts = counts;
  ind.breakdown = { by_operator: Object.fromEntries(Object.entries(ops).sort(([a], [b]) => a.localeCompare(b))) };
  const { killed: k, survived: s, unclassified: u, total: t } = counts as Record<string, number>;
  const ev = ind.secondary_metrics[0].evidence;
  ind.secondary_metrics[0] = { ...ind.secondary_metrics[0], numerator: t! - u!, denominator: t, value: pct(t! - u!, t!), display: exibir(pct(t! - u!, t!)) };
  ind.secondary_metrics[1] = { ...ind.secondary_metrics[1], numerator: k! + s!, denominator: t, value: pct(k! + s!, t!), display: exibir(pct(k! + s!, t!)) };
  ind.reasons = ind.reasons.filter((r: Doc) => r.code !== "sobreviventes");
  if (s) ind.reasons.push({ code: "sobreviventes", evidence: [], items: ind.items.filter((x: Doc) => x.state === "Survived").map((x: Doc) => x.id), message: "mutante sobrevivente" });
  if (k! + s! === 0) return;
  ind.metric = {
    ...ind.metric,
    numerator: k,
    denominator: k! + s!,
    value: pct(k!, k! + s!),
    display: exibir(pct(k!, k! + s!)),
    evidence: ev,
    bounds: u ? { low: pct(k!, k! + s! + u!), high: pct(k! + u!, k! + s! + u!) } : null,
  };
  ind.availability = u ? "incompleto" : "disponivel";
  ind.availability_reason = u ? { code: "mutantes_sem_classificacao", evidence: [], items: [], message: `${u} mutante(s) sem classificação` } : null;
  ind.classification = "atencao";
}

export const VARIANTES_MUTACAO_SPEC: Record<string, () => Doc> = {
  /** CA-009, CA-016, CA-017, CA-024: um mutante em cada estado adicional. */
  "estados-mutacao": () => {
    const d = demoPythonV11();
    const its = smut(d).items;
    const testes = d.indicators.test_pass_rate.items;
    const muda = (i: number, estado: string, extra: Record<string, unknown> = {}) => {
      its[i].state = estado;
      its[i].detail.invalid_reason = null;
      Object.assign(its[i].detail, extra);
    };
    muda(0, "Killed", { killing_tests: [testes[0].id], relevant_tests: [testes[0].id] });
    muda(1, "Survived", { ai_equivalence_claim: "a regra mutada produz o mesmo comportamento observável" });
    its[1].equivalence_claim_pending = true;
    muda(2, "Equivalent", { equivalence_justification: "pessoa-revisora: o texto mutado não muda o comportamento" });
    muda(3, "Indeterminado");
    muda(4, "sem_classificacao", { needs_human_review: true });
    regravar(d);
    return d;
  },
  /** CA-030: evidência do primeiro mutante trocada por um id inexistente. */
  "evidencia-quebrada-mutacao": () => {
    const d = demoPythonV11();
    const it = smut(d).items[0];
    it.evidence = ["ev-inexistente"];
    it.detail.sources[0].evidence = ["ev-inexistente"];
    return d;
  },
  /** CA-036: texto com marcação no texto mutado e na justificativa. */
  xss: () => {
    const d = demoPythonV11();
    const it = smut(d).items[0];
    it.detail.mutated_text = XSS;
    it.detail.rationale = XSS;
    return d;
  },
  /** CA-037: texto mutado de 2.000 caracteres sem espaços. */
  "texto-longo": () => {
    const d = demoPythonV11();
    smut(d).items[0].detail.mutated_text = "x".repeat(2000);
    return d;
  },
};
