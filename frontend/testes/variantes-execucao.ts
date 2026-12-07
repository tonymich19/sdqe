// M4.3: variantes para os critérios do Test Execution Report. Cada uma muda só os campos que o
// critério cita e continua válida no schema.
import { demoPythonV11, simulado, type Doc } from "./variantes";
import { VARIANTES_RASTREABILIDADE } from "./variantes-rastreabilidade";

export const XSS = "<img src=x onerror=alert(1)>";
const tpr = (d: Doc) => d.indicators.test_pass_rate;
const sc = (d: Doc) => d.indicators.specification_compliance;
const item = (ind: Doc, id: string) => ind.items.find((x: Doc) => x.id === id);

/** CA-011, CA-015: um teste reprovado (item 002) e um não executado (item 004). */
function falhas(): Doc {
  const d = demoPythonV11();
  const t = tpr(d);
  const r = t.items[1];
  r.state = "falhou";
  r.detail.outcome = "falhou";
  r.detail.message = "AssertionError: reserva recusada";
  r.detail.duration_s = 0.0123;
  r.detail.file = "tests/sdqe/test_sdqe_rf_001.py";
  const n = t.items[3];
  n.state = "nao_executou";
  n.detail.outcome = "nao_executou";
  n.detail.message = "erro de coleta";
  t.counts.passou = 3;
  t.counts.falhou = 1;
  t.counts.nao_executou = 1;
  t.metric.numerator = 3;
  t.metric.value = 60.0;
  t.metric.display = "60,0%";
  t.classification = "critico";
  t.reasons.push(
    { code: "testes_falharam", evidence: [], items: [r.id], message: "teste automático falhou" },
    { code: "testes_nao_executaram", evidence: [], items: [n.id], message: "teste automático não executou" },
  );
  const c = item(sc(d), "CA-002");
  c.state = "falha_em_investigacao";
  c.reasons = [];
  c.probable_origin = "codigo";
  c.inferred_fields = ["probable_origin"];
  return d;
}

export const VARIANTES_EXECUCAO: Record<string, () => Doc> = {
  falhas,
  /** CA-016, CA-017: revisão humana usada no estado (origem teste) e outra só de histórico. */
  "falha-confirmada": () => {
    const d = falhas();
    const c = item(sc(d), "CA-002");
    const teste = tpr(d).items[1].id;
    const ev = c.evidence[0];
    c.state = "nao_verificado";
    c.reasons = ["teste_com_defeito"];
    c.confirmed_origin = "teste";
    c.detail.failure_reviews = [
      { evidence: [ev], used_for_state: true, item: teste, kind: "automatico", confirmed_origin: "teste", reviewed_by: "pessoa-revisora", reviewed_at: "2026-12-06T20:00:00Z", valid: true, invalid_reasons: [] },
      { evidence: [ev], used_for_state: false, item: teste, kind: "automatico", confirmed_origin: "codigo", reviewed_by: "pessoa-revisora", reviewed_at: "2026-12-05T20:00:00Z", valid: false, invalid_reasons: ["teste_alterado"] },
    ];
    return d;
  },
  /** CA-018: reprovado sem origem provável nem confirmada. */
  "sem-origem": () => {
    const d = falhas();
    const c = item(sc(d), "CA-002");
    c.probable_origin = null;
    c.inferred_fields = [];
    return d;
  },
  /** CA-013: qualidade do teste vinda do `sdqe qualificar`. */
  "qualidade-teste": () => {
    const d = demoPythonV11();
    const it = tpr(d).items[0];
    it.detail.quality = { level: "qualificado", defects: [{ code: "instavel", detail: "resultado mudou entre repetições" }], detects_violation: true };
    it.detail.sources.push({ role: "qualidade", evidence: [it.evidence[0]], fields: ["quality"] });
    it.detail.unavailable_fields = [];
    return d;
  },
  /** CA-014: um teste sem critério (a mesma variante do M4.2). */
  "teste-sem-criterio": VARIANTES_RASTREABILIDADE["teste-sem-criterio"]!,
  /** CA-023: primeira entrada do histórico de críticos resolvida. */
  "historico-resolvido": () => {
    const d = simulado();
    const t = tpr(d);
    const h0 = t.critical_history[0];
    h0.resolved = true;
    h0.resolution = { kind: "revalidado", run_id: t.source.run_id, items: [h0.items[0]], evidence: [] };
    return d;
  },
  /** CA-034: evidência do primeiro teste trocada por um id inexistente. */
  "evidencia-quebrada-execucao": () => {
    const d = demoPythonV11();
    const it = tpr(d).items[0];
    it.evidence = ["ev-inexistente"];
    it.detail.sources[0].evidence = ["ev-inexistente"];
    return d;
  },
  /** CA-040: texto com marcação no nome e na mensagem do primeiro teste. */
  xss: () => {
    const d = demoPythonV11();
    const it = tpr(d).items[0];
    it.detail.name = XSS;
    it.detail.message = XSS;
    return d;
  },
  /** CA-041: mensagem de 2.000 caracteres sem espaços. */
  "texto-longo": () => {
    const d = demoPythonV11();
    tpr(d).items[0].detail.message = "x".repeat(2000);
    return d;
  },
};
