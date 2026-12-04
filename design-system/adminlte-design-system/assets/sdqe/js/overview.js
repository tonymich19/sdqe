// Proposta M2 (tema do gráfico em chart-tema.js, preset do AdminLTE): desenha só os gráficos de estados dos mutantes a partir de dados/dados.js.
// Usa as contagens do documento como estão (counts.*); não soma, não divide, não reclassifica.
(() => {
  'use strict';
  const doc = window.SDQE_INDICADORES;
  if (!doc || doc.kind !== 'indicators' || doc.schema_version !== '1.0' || doc.indicators_version !== 'indicators.v1') {
    console.error('SDQE: documento ausente ou de outro contrato; gráficos não desenhados');
    return;
  }
  const css = getComputedStyle(document.documentElement);
  const cor = (v) => css.getPropertyValue(v).trim();
  // Estados na ordem do contrato (STATUS_KEYS do núcleo) com rótulo em texto
  const estados = [
    ['killed', 'Killed', '--bs-success'],
    ['survived', 'Survived', '--bs-warning'],
    ['equivalent', 'Equivalent', '--bs-info'],
    ['invalid', 'Invalid', '--bs-secondary'],
    ['indeterminate', 'Indeterminado', '--bs-gray-500'],
    ['not_measured', 'Não medido', '--bs-gray-400'],
    ['unclassified', 'Sem classificação', '--bs-gray-300'],
  ];
  const desenhar = (id, indicador) => {
    const el = document.getElementById(id);
    const counts = doc.indicators[indicador]?.counts;
    if (!el || !counts || !window.Chart) return;
    new window.Chart(el, {
      type: 'bar',
      data: {
        labels: ['Mutantes'],
        datasets: estados
          .filter(([k]) => counts[k] !== undefined)
          .map(([k, rotulo, v]) => ({ label: `${rotulo}: ${counts[k]}`, data: [counts[k]], backgroundColor: cor(v) })),
      },
      options: {
        indexAxis: 'y',
        maintainAspectRatio: false,
        animation: false,
        scales: { x: { stacked: true, ticks: { precision: 0 } }, y: { stacked: true, display: false } },
        plugins: { legend: { labels: { padding: 8, font: { size: 11 } } } },
      },
    });
  };
  desenhar('grafico-code', 'code_mutation_score');
  desenhar('grafico-spec', 'specification_mutation_score');
})();
