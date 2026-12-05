#!/bin/sh
# Rode na raiz do repositório: sh docs/dashboard/m4/m4.1/proposta-visual/gerar.sh
set -e
P=docs/dashboard/m4/m4.1/proposta-visual
S=design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json
R=docs/dashboard/m4/m4.1/dados/indicators.v1-revisao-m1-alertas.json
python3 -I $P/gerar_proposta.py $S $P/1-simulado-completo.html "documento simulado do M2"
python3 -I $P/gerar_proposta.py $S $P/2-simulado-painel-evidencias.html "painel de evidências do CA-002" /indicators/specification_compliance/items/1 sc "indicador=specification_compliance&item=CA-002"
python3 -I $P/gerar_proposta.py $S $P/3-simulado-sobreviventes.html "atalho Ver sobreviventes" "" cm "indicador=code_mutation_score&estado=Survived"
python3 -I $P/gerar_proposta.py $R $P/4-revisao-m1-alertas.html "documento da revisão do M1"
python3 -I $P/gerar_proposta.py $R $P/5-revisao-m1-critical-evidencia.html "alertas Critical e evidência do AL-001" /indicators/specification_quality/items/0 sq "indicador=specification_quality&tipo=alerta&severidade=Critical&item=AL-001"
