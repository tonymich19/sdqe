// Desenha os cinco gráficos do M2 com o Chart.js global (vendor/chart.js) e o preset de tema do
// AdminLTE (js/chart-tema.js). Usa counts como estão; não soma, não divide.
import type { IndicatorsDocument } from "./gerado/contrato";
import { CARDS, partesPresentes } from "./selecionar";
import { PARTES_GRAFICO, type NomeIndicador } from "./telas/relatorio";

interface ChartLike {
  destroy(): void;
}
type ChartCtor = new (el: HTMLCanvasElement, cfg: unknown) => ChartLike;

let desenhados: ChartLike[] = [];

export function destruirGraficos(): void {
  for (const g of desenhados) g.destroy();
  desenhados = [];
}

export function desenharGraficos(doc: IndicatorsDocument, raiz: ParentNode = document): number {
  destruirGraficos();
  const Chart = (globalThis as { Chart?: ChartCtor }).Chart;
  if (!Chart) return 0;
  const css = getComputedStyle(document.documentElement);
  const cor = (v: string) => css.getPropertyValue(v).trim();
  const legenda = { labels: { padding: 8, font: { size: 11 }, boxWidth: 12 } };
  for (const card of CARDS) {
    const g = card.grafico;
    if (!g) continue;
    const el = raiz.querySelector<HTMLCanvasElement>(`#${g.id}`);
    if (!el) continue;
    const partes = partesPresentes(doc.indicators[card.indicador], g);
    const rotulo = (p: (typeof partes)[number]) => `${p.rotulo}: ${p.valor}`;
    const cfg =
      g.tipo === "rosca"
        ? {
            type: "doughnut",
            data: { labels: partes.map(rotulo), datasets: [{ data: partes.map((p) => p.valor), backgroundColor: partes.map((p) => cor(p.cor)), borderWidth: 1 }] },
            options: { maintainAspectRatio: false, animation: false, cutout: "60%", plugins: { legend: { ...legenda, position: "right" } } },
          }
        : {
            type: "bar",
            data: { labels: [g.eixo], datasets: partes.map((p) => ({ label: rotulo(p), data: [p.valor], backgroundColor: cor(p.cor) })) },
            options: {
              indexAxis: "y",
              maintainAspectRatio: false,
              animation: false,
              scales: { x: { stacked: true, ticks: { precision: 0 } }, y: { stacked: true, display: false } },
              plugins: { legend: legenda },
            },
          };
    desenhados.push(new Chart(el, cfg));
  }
  return desenhados.length;
}

/**
 * Desenha os gráficos de barras do Quality Report (um por seção com canvas [data-grafico-qualidade]).
 * Usa counts do documento como estão, na ordem de PARTES_GRAFICO; não soma nem divide.
 */
export function desenharGraficosQualidade(doc: IndicatorsDocument, raiz: ParentNode = document): number {
  destruirGraficos();
  const Chart = (globalThis as { Chart?: ChartCtor }).Chart;
  if (!Chart) return 0;
  const css = getComputedStyle(document.documentElement);
  const cor = (v: string) => css.getPropertyValue(v).trim();
  for (const el of Array.from(raiz.querySelectorAll<HTMLCanvasElement>("canvas[data-grafico-relatorio]"))) {
    const nome = el.dataset.graficoRelatorio as NomeIndicador;
    const partes = PARTES_GRAFICO[nome];
    if (!partes) continue;
    const c = (doc.indicators[nome].counts ?? {}) as Record<string, unknown>;
    const pres = partes.filter(([k]) => typeof c[k] === "number");
    desenhados.push(
      new Chart(el, {
        type: "bar",
        data: { labels: pres.map(([k, r]) => `${r}: ${c[k] as number}`), datasets: [{ data: pres.map(([k]) => c[k] as number), backgroundColor: pres.map(([, , v]) => cor(v)) }] },
        options: {
          indexAxis: "y",
          maintainAspectRatio: false,
          animation: false,
          scales: { x: { ticks: { precision: 0 } }, y: { ticks: { autoSkip: false } } },
          plugins: { legend: { display: false } },
        },
      }),
    );
  }
  return desenhados.length;
}
