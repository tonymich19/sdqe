// Integridade das referências de evidência (RF-003): confere que cada id citado existe no
// próprio documento. Não muda indicador nenhum e não recusa o documento.
import type { Indicator1, IndicatorsDocument } from "./gerado/contrato";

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
    (ind.items ?? []).forEach((it, i) => ev(`${base}/items/${i}/evidence`, it.evidence));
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
  return quebras;
}
