#!/bin/sh
# Proposta visual do M4.1 v2. Rode na raiz do repositório: sh docs/dashboard/m4/m4.1/proposta-visual/gerar.sh
set -e
P=docs/dashboard/m4/m4.1/proposta-visual
S=design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json
D=frontend/testes/dados/demo-python-1.1.json
R=docs/dashboard/m4/m4.0/exemplos/revisao-m1-indicators-1.1.json
V=$P/variantes
rm -f $P/*.html
python3 -I $P/variantes_proposta.py $D $R $V
g() { python3 -I $P/gerar_proposta.py "$@"; }
g $D $P/1-demo-python-completo.html "demo Python (1.1)"
g $D $P/2-demo-python-detalhe-criterio.html "detalhe do critério 001" /indicators/specification_compliance/items/0 sc "indicador=specification_compliance&item=CA-001"
g $D $P/3-demo-python-sobreviventes.html "atalho Ver sobreviventes e detalhe do mutante" /indicators/code_mutation_score/items/0 cm "indicador=code_mutation_score&estado=Survived&item=app/estoque.py:5:23:comparador:>->>="
g $R $P/4-revisao-m1-alertas.html "revisão do M1 (1.1)"
g $R $P/5-revisao-m1-critical-detalhe.html "alertas Critical e detalhe do AL-001" /indicators/specification_quality/items/0 sq "indicador=specification_quality&tipo=alerta&severidade=Critical&item=AL-001"
g $V/variante-reclassificacao.json $P/6-variante-reclassificacao.html "variante: reclassificação humana do AL-004" "" sq "indicador=specification_quality"
g $V/variante-historico-excecao.json $P/7-variante-historico.html "variante: revisão usada, histórico e exceção" /indicators/specification_compliance/items/0 sc "indicador=specification_compliance&item=CA-001"
g $S $P/8-simulado-m2-contrato-1.0.html "simulado do M2 (contrato 1.0)" /indicators/specification_compliance/items/1
python3 -I $P/conferir_campos.py \
  $P/1-demo-python-completo.html=$D $P/2-demo-python-detalhe-criterio.html=$D $P/3-demo-python-sobreviventes.html=$D \
  $P/4-revisao-m1-alertas.html=$R $P/5-revisao-m1-critical-detalhe.html=$R \
  $P/6-variante-reclassificacao.html=$V/variante-reclassificacao.json $P/7-variante-historico.html=$V/variante-historico-excecao.json \
  $P/8-simulado-m2-contrato-1.0.html=$S
