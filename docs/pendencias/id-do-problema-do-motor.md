# Pendência do núcleo: item de problema Critical do motor falha no `--verificar` (`id_inexistente`)

Status: **corrigida em 07/12/2026 (opção 2)**, porque bloqueou o dashboard num projeto real
(PricePulse-backend, spec S7: `sdqe painel` recusava o documento). A verificação aceita o id do
achado quando o ponteiro é de `semantic_problems` e o achado recalculado do mesmo `analysis.json`
tem esse id e esse ponteiro; o documento não muda. Teste: `test_ca_121_problema_do_motor`.

Histórico: Achada no M4.0 do dashboard (06/12/2026), ao escrever o teste
do CA-121. Existe desde a publicação dos problemas do motor como itens (DEF-ACH-001), portanto já
está no commit `92b7614` (indicators 1.0). O M4.0 não corrige: a restrição do M4.0 proíbe correções
não relacionadas ao enriquecimento do contrato (D-DASH-12).

## Sintoma

Quando o `analysis.json` tem um problema do motor com severidade Critical e `criterion_id`
(por exemplo `referencia_fabricada` ou `conflito_entre_fontes`), o item publicado em
`specification_quality` tem id `AC-xxx` (o id do achado) e evidência no ponteiro
`/semantic_problems/<j>`. O objeto apontado não contém `AC-xxx`, então a verificação do RF-008
acusa `id_inexistente`. Como `sdqe indicadores` roda a mesma verificação antes de gravar, o
documento **não é gravado** ("Documento não gravado: há violação de integridade ou de contrato").

## Reprodução

`tests/unit/test_indicadores_m40.py::test_ca_121_problema_do_motor` monta o cenário e confere que
a única violação é `id_inexistente`.

## Correções possíveis (pedem autorização)

1. Apontar a evidência do item para `/findings/<k>` (objeto que contém o id `AC-xxx`). Muda a
   evidência do item, portanto a projeção 1.0 deixaria de ser igual nesses casos.
2. Na verificação, aceitar o id do achado quando o ponteiro é de `semantic_problems` e o achado
   canônico recalculado tem o mesmo `ref`. Não muda o documento.

A opção 2 é a de menor impacto. As demos não têm problema Critical do motor (o Critical de CA-005
é alerta), por isso o defeito não aparece no roteiro do hackathon.
