// Integridade das referências de evidência (RF-003): confere que cada id citado existe no
// próprio documento. Não muda indicador nenhum e não recusa o documento.
import type { Detail, Indicator1, IndicatorsDocument } from "./gerado/contrato";

const ENTRADAS = ["traceability", "failure_reviews"] as const;

/** Referências de evidência dentro de um detail 1.1: fontes e entradas de registros humanos. */
export function referenciasDetalhe(base: string, d: Detail | null | undefined): [caminho: string, ids: string[]][] {
  if (!d) return [];
  const out: [string, string[]][] = (d.sources ?? []).map((s, i) => [`${base}/sources/${i}/evidence`, s.evidence ?? []]);
  for (const nome of ENTRADAS) {
    const lista = d[nome];
    if (!Array.isArray(lista)) continue;
    lista.forEach((e, i) => {
      const ids = (e as { evidence?: unknown }).evidence;
      if (Array.isArray(ids)) out.push([`${base}/${nome}/${i}/evidence`, ids.filter((x): x is string => typeof x === "string")]);
    });
  }
  return out;
}

export interface Quebra {
  /** JSON Pointer de onde sai a referência */
  caminho: string;
  /** id que não foi achado */
  id: string;
  /** onde deveria existir */
  alvo: "evidence" | "artifacts";
}

export function conferirReferencias(doc: IndicatorsDocument): Quebra[] {
  const evidencias = new Set(doc.evidence.map((e) => e.id));
  const artefatos = new Set(doc.artifacts.map((a) => a.id));
  const quebras: Quebra[] = [];
  const ev = (caminho: string, ids: string[] | undefined) =>
    (ids ?? []).forEach((id, i) => {
      if (!evidencias.has(id)) quebras.push({ caminho: `${caminho}/${i}`, id, alvo: "evidence" });
    });
  const art = (caminho: string, id: string) => {
    if (!artefatos.has(id)) quebras.push({ caminho, id, alvo: "artifacts" });
  };
  doc.evidence.forEach((e, i) => art(`/evidence/${i}/artifact`, e.artifact));
  for (const [nome, ind] of Object.entries(doc.indicators) as [string, Indicator1][]) {
    const base = `/indicators/${nome}`;
    ev(`${base}/metric/evidence`, ind.metric.evidence);
    (ind.secondary_metrics ?? []).forEach((m, i) => ev(`${base}/secondary_metrics/${i}/evidence`, m.evidence));
    (ind.reasons ?? []).forEach((r, i) => ev(`${base}/reasons/${i}/evidence`, r.evidence));
    if (ind.availability_reason) ev(`${base}/availability_reason/evidence`, ind.availability_reason.evidence);
    (ind.items ?? []).forEach((it, i) => {
      ev(`${base}/items/${i}/evidence`, it.evidence);
      for (const [c, ids] of referenciasDetalhe(`${base}/items/${i}/detail`, it.detail)) ev(c, ids);
    });
    for (const [c, ids] of referenciasDetalhe(`${base}/gate_context`, ind.gate_context)) ev(c, ids);
    if (ind.source) {
      ind.source.artifacts.forEach((a, i) => art(`${base}/source/artifacts/${i}`, a));
      (ind.source.complementary ?? []).forEach((c, i) => {
        art(`${base}/source/complementary/${i}/artifact`, c.artifact);
        ev(`${base}/source/complementary/${i}/evidence`, c.evidence);
      });
    }
    (ind.critical_history ?? []).forEach((c, i) => {
      if (c.resolution) ev(`${base}/critical_history/${i}/resolution/evidence`, c.resolution.evidence);
    });
  }
  // M4.5 (D-45-04): o bloco change_impact do 1.1 também cita evidências
  const ci = doc.change_impact;
  if (ci) {
    if (ci.availability_reason) ev("/change_impact/availability_reason/evidence", ci.availability_reason.evidence);
    for (const [c, ids] of referenciasDetalhe("/change_impact/detail", ci.detail)) ev(c, ids);
  }
  return quebras;
}

/**
 * Indicadores afetados por referências quebradas: a quebra sai do próprio indicador
 * (/indicators/<nome>/...) ou de uma evidência citada por ele cujo artifact não existe.
 * Só agrupa as quebras; não muda classificação nem valor de nenhum indicador.
 */
export function quebrasPorIndicador(doc: IndicatorsDocument, quebras: readonly Quebra[]): Map<string, Quebra[]> {
  const mapa = new Map<string, Quebra[]>();
  const somar = (nome: string, q: Quebra) => {
    const lista = mapa.get(nome) ?? [];
    if (!lista.includes(q)) lista.push(q);
    mapa.set(nome, lista);
  };
  const evidenciaSemArtefato = new Map<string, Quebra>();
  for (const q of quebras) {
    const m = /^\/indicators\/([^/]+)\//.exec(q.caminho);
    if (m) somar(m[1]!, q);
    const e = /^\/evidence\/(\d+)\/artifact$/.exec(q.caminho);
    const ev = e ? doc.evidence[Number(e[1])] : undefined;
    if (ev) evidenciaSemArtefato.set(ev.id, q);
  }
  if (evidenciaSemArtefato.size) {
    for (const [nome, ind] of Object.entries(doc.indicators) as [string, Indicator1][]) {
      const citadas = [
        ...(ind.metric.evidence ?? []),
        ...(ind.secondary_metrics ?? []).flatMap((m) => m.evidence ?? []),
        ...(ind.reasons ?? []).flatMap((r) => r.evidence ?? []),
        ...(ind.availability_reason?.evidence ?? []),
        ...(ind.items ?? []).flatMap((it) => [...(it.evidence ?? []), ...referenciasDetalhe("", it.detail).flatMap(([, ids]) => ids)]),
        ...referenciasDetalhe("", ind.gate_context).flatMap(([, ids]) => ids),
        ...(ind.source?.complementary ?? []).flatMap((c) => c.evidence ?? []),
        ...(ind.critical_history ?? []).flatMap((c) => c.resolution?.evidence ?? []),
      ];
      for (const id of citadas) {
        const q = evidenciaSemArtefato.get(id);
        if (q) somar(nome, q);
      }
    }
  }
  return mapa;
}
