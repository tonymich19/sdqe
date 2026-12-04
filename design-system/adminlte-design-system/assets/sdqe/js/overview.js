// Proposta M2 (tema do gráfico em chart-tema.js, preset do AdminLTE): desenha os gráficos dos cards a partir de dados/dados.js.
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
  // Cada gráfico mostra um conjunto de chaves de `counts` que se excluem entre si (cada item cai em uma só),
  // com rótulo em texto e o número na legenda. Chaves que se sobrepõem (reviewed, eligible, total) ficam de fora.
  const MUTACAO = [
    ['killed', 'Killed', '--bs-success'],
    ['survived', 'Survived', '--bs-warning'],
    ['equivalent', 'Equivalent', '--bs-info'],
    ['invalid', 'Invalid', '--bs-secondary'],
    ['indeterminate', 'Indeterminado', '--bs-gray-500'],
    ['not_measured', 'Não medido', '--bs-gray-400'],
    ['unclassified', 'Sem classificação', '--bs-gray-300'],
  ];
  const GRAFICOS = [
    ['grafico-cobertura', 'requirement_coverage', 'barra', 'Critérios', [
      ['covered', 'Cobertos', '--bs-success'],
      ['partial', 'Parciais', '--bs-warning'],
      ['without_test', 'Sem teste', '--bs-danger'],
      ['blocked', 'Bloqueados', '--bs-secondary'],
      ['manual', 'Manuais', '--bs-info'],
      ['not_measured', 'Não medidos', '--bs-gray-400'],
    ]],
    ['grafico-conformidade', 'specification_compliance', 'barra', 'Critérios', [
      ['conforme', 'Conforme', '--bs-success'],
      ['conforme_parcial', 'Conforme parcial', '--bs-teal'],
      ['indicio_conformidade', 'Indício de conformidade', '--bs-info'],
      ['falha_em_investigacao', 'Em investigação', '--bs-warning'],
      ['nao_conforme_confirmado', 'Não conforme confirmado', '--bs-danger'],
      ['nao_verificado', 'Não verificado', '--bs-gray-400'],
    ]],
    ['grafico-testes', 'test_pass_rate', 'rosca', 'Testes automáticos', [
      ['passou', 'Passou', '--bs-success'],
      ['falhou', 'Falhou', '--bs-danger'],
      ['nao_executou', 'Não executou', '--bs-gray-400'],
    ]],
    ['grafico-code', 'code_mutation_score', 'barra', 'Mutantes', MUTACAO],
    ['grafico-spec', 'specification_mutation_score', 'barra', 'Mutantes', MUTACAO],
  ];
  const legenda = { labels: { padding: 8, font: { size: 11 }, boxWidth: 12 } };
  for (const [id, indicador, tipo, rotuloEixo, estados] of GRAFICOS) {
    const el = document.getElementById(id);
    const counts = doc.indicators[indicador]?.counts;
    // Indicador sem medida tem counts {}: sem gráfico (o card já mostra N/A e o motivo)
    const presentes = estados.filter(([k]) => typeof counts?.[k] === 'number');
    if (!el || !window.Chart || !presentes.length) {
      if (el) el.parentElement.hidden = true;
      continue;
    }
    const rotulo = ([k, nome]) => `${nome}: ${counts[k]}`;
    if (tipo === 'rosca') {
      new window.Chart(el, {
        type: 'doughnut',
        data: {
          labels: presentes.map(rotulo),
          datasets: [{ data: presentes.map(([k]) => counts[k]), backgroundColor: presentes.map(([, , v]) => cor(v)), borderWidth: 1 }],
        },
        options: { maintainAspectRatio: false, animation: false, cutout: '60%', plugins: { legend: { ...legenda, position: 'right' } } },
      });
      continue;
    }
    new window.Chart(el, {
      type: 'bar',
      data: {
        labels: [rotuloEixo],
        datasets: presentes.map((e) => ({ label: rotulo(e), data: [counts[e[0]]], backgroundColor: cor(e[2]) })),
      },
      options: {
        indexAxis: 'y',
        maintainAspectRatio: false,
        animation: false,
        scales: { x: { stacked: true, ticks: { precision: 0 } }, y: { stacked: true, display: false } },
        plugins: { legend: legenda },
      },
    });
  }
})();
