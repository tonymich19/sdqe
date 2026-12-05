// Proposta M4.1: desenha as barras a partir de data-proposta-grafico (valores copiados de counts).
(() => {
  const { Chart } = globalThis;
  if (!Chart) return;
  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  for (const c of document.querySelectorAll("canvas[data-proposta-grafico]")) {
    const d = JSON.parse(c.getAttribute("data-proposta-grafico"));
    new Chart(c, {
      type: "bar",
      data: { labels: d.rotulos, datasets: [{ data: d.valores, backgroundColor: css("--bs-secondary-color") || "#6c757d", borderRadius: 3 }] },
      options: { indexAxis: "y", maintainAspectRatio: false, animation: false, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { precision: 0 } }, y: { ticks: { autoSkip: false } } } },
    });
  }
})();
