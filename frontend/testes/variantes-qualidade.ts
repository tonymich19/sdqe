// M4.1: variantes dos documentos 1.1 para os critérios do Quality Report. Cada variante muda só o
// campo que o critério cita; todas continuam válidas no schema (detail aceita campos do tipo).
import { demoPythonV11, revisaoM1, type Doc } from "./variantes";

const sc = (d: Doc) => d.indicators.specification_compliance;
const sq = (d: Doc) => d.indicators.specification_quality;
const cm = (d: Doc) => d.indicators.code_mutation_score;
const item = (ind: Doc, id: string) => ind.items.find((x: Doc) => x.id === id);

export const MUTANTE_SOBREVIVENTE = "app/estoque.py:5:23:comparador:>->>=";
export const XSS = "<img src=x onerror=alert(1)>";

export const VARIANTES_QUALIDADE: Record<string, () => Doc> = {
  /** CA-008: motivo sem mensagem no glossário. */
  "codigo-novo": () => {
    const d = demoPythonV11();
    item(sc(d), "CA-005").reasons = ["codigo_novo"];
    d.glossary.undefined = ["codigo_novo"];
    return d;
  },
  /** CA-009 e CA-013: sugestão indisponível na fonte, termo null e lista vazia. */
  "detalhe-tres-casos": () => {
    const d = revisaoM1();
    const a = item(sq(d), "AL-001").detail;
    delete a.suggestion;
    a.unavailable_fields = [...a.unavailable_fields, "suggestion"];
    a.term = null;
    item(sq(d), "AL-002").detail.related = [];
    return d;
  },
  /** CA-014: reclassificação humana do AL-004 (Warning → Critical). */
  reclassificacao: () => {
    const d = revisaoM1();
    const a = item(sq(d), "AL-004");
    a.state = "Warning";
    a.detail.unavailable_fields = a.detail.unavailable_fields.filter((x: string) => x !== "reclassification");
    a.detail.reclassification = { original: "Warning", to: "Critical", by: "pessoa-revisora", on: "2026-12-05", origin: "terminal_interativo", confirmed_by: null };
    return d;
  },
  /** CA-017: item de problema do motor. */
  problema: () => {
    const d = revisaoM1();
    const ev = sq(d).items[0].evidence[0];
    sq(d).items.push({
      ...structuredClone(sq(d).items[0]),
      id: "PB-001",
      state: "Critical",
      detail: {
        type: "problema",
        code: "OBRIGACAO_SEM_RESULTADO",
        criterion_id: "CA-020",
        obligation_id: "OB-001",
        message: "obrigação sem resultado",
        sources: [{ role: "problema", evidence: [ev], fields: ["code", "criterion_id", "obligation_id", "message"] }],
        unavailable_fields: [],
      },
    });
    return d;
  },
  /** CA-027: revisão de falha usada no estado e outra só de histórico. */
  "revisoes-falha": () => {
    const d = demoPythonV11();
    const it = item(sc(d), "CA-001");
    const ev = it.evidence[0];
    it.detail.failure_reviews = [
      { evidence: [ev], used_for_state: true, item: "CA-001", kind: "falha", confirmed_origin: "teste", reviewed_by: "pessoa-revisora", reviewed_at: "2026-12-05", valid: true, invalid_reasons: [] },
      { evidence: [ev], used_for_state: false, item: "CA-001", kind: "falha", confirmed_origin: "codigo", reviewed_by: "pessoa-revisora", reviewed_at: "2026-12-01", valid: false, invalid_reasons: ["desatualizado"] },
    ];
    return d;
  },
  /** CA-028: exceção humana no item 002. */
  excecao: () => {
    const d = demoPythonV11();
    item(sc(d), "CA-002").detail.exception = true;
    return d;
  },
  /** CA-044 e CA-061: evidência inexistente citada em detail.sources e no item. */
  "ev-inexistente": () => {
    const d = demoPythonV11();
    item(cm(d), MUTANTE_SOBREVIVENTE).detail.sources[0].evidence = ["ev-inexistente"];
    item(sc(d), "CA-001").evidence = ["ev-inexistente"];
    return d;
  },
  /** CA-045: Code Mutation desatualizado com a última tentativa. */
  "cm-desatualizado": () => {
    const d = demoPythonV11();
    const ind = cm(d);
    ind.freshness = "desatualizado";
    ind.mismatched_inputs = ["app_sha256"];
    ind.latest_attempt = { run_id: "20261206T230000Z-abcdef", finished_at: "2026-12-06T23:00:00Z", run_status: "incompleta", artifact_availability: "ausente" };
    return d;
  },
  /** CA-073: textos com marcação em detail.message, detail.original e excerpt. */
  xss: () => {
    const d = revisaoM1();
    item(sq(d), "AL-001").detail.message = XSS;
    const p = demoPythonV11();
    item(cm(p), MUTANTE_SOBREVIVENTE).detail.original = XSS;
    const evId = item(sc(p), "CA-001").detail.sources[1].evidence[0];
    p.evidence.find((e: Doc) => e.id === evId).excerpt = XSS;
    p.indicators.specification_quality = sq(d);
    p.evidence.push(...d.evidence.filter((e: Doc) => !p.evidence.some((x: Doc) => x.id === e.id)));
    p.artifacts.push(...d.artifacts.filter((a: Doc) => !p.artifacts.some((x: Doc) => x.id === a.id)));
    return p;
  },
  /** CA-077: mensagem de 2.000 caracteres sem espaços. */
  "mensagem-longa": () => {
    const d = revisaoM1();
    item(sq(d), "AL-001").detail.message = "x".repeat(2000);
    return d;
  },
};
