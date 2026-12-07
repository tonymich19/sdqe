# Test Execution Report do dashboard do SDQE (M4.3, sobre o contrato indicators 1.1)

## RF-000 — Regras comuns do relatório

### Descrição
O Test Execution Report é a rota #/execucao do painel em frontend/ (o mesmo do M3, do M4.1 e do M4.2, um script clássico que abre por file:// sem servidor e sem rede). A única fonte de dados é o documento indicators já carregado e validado pelo painel, nas versões 1.0 e 1.1. O relatório usa o indicador test_pass_rate (resumo, testes, histórico de críticos) e, para a origem da falha e as revisões humanas, o item de specification_compliance cujo id está em detail.criterion_ids do teste. O relatório copia campos do documento e não calcula indicadores, percentuais, classificações, contagens, durações somadas nem decisões do Quality Gate. Todo número exibido fica num elemento com o JSON Pointer do campo em data-campo. Todo texto do documento entra como texto, nunca como HTML. Valor ausente aparece como N/A com o motivo do documento, nunca como 0 nem como "Nenhum". Os componentes são os do módulo comum dos relatórios (frontend/src/telas/relatorio.ts: resumo, contagens, gráfico por estado, motivos, barra de filtros, tabela, painel lateral e bloco de evidência), sem cópia.

As regras de campo do detalhe são as do M4.1: campo em detail.unavailable_fields aparece como "não disponibilizado pela fonte"; campo null aparece como "N/A"; lista vazia aparece como "lista vazia na fonte"; em documento 1.0 cada coluna que depende de detail mostra "Detalhe não disponibilizado no documento (contrato 1.0).". Códigos de motivo aparecem como código, com a mensagem do documento.

Origem da falha. O núcleo registra a origem de uma falha em três valores: codigo (falha de produto), teste (defeito do teste) e spec (especificação). A origem provável é inferida pelo SDQE (probable_origin do critério, com "probable_origin" em inferred_fields) e aparece sempre com o marcador "inferida pelo SDQE", nunca como confirmada. A origem confirmada é a de uma revisão humana de falha (detail.failure_reviews do critério) cujo item é o id do teste e que tem used_for_state true; revisão inválida ou não usada no estado aparece só no histórico do painel. O núcleo não classifica falha de ambiente; o relatório não mostra essa categoria e diz isso na legenda.

Documentos usados nos critérios: o "documento simulado do M2" (design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json, contrato 1.0, dois testes reprovados), o "documento da demo Python" (frontend/testes/dados/demo-python-1.1.json, contrato 1.1, cinco testes aprovados) e o "documento da revisão do M1" (docs/dashboard/m4/m4.0/exemplos/revisao-m1-indicators-1.1.json, contrato 1.1, sem execução). Um item de critério é citado pelo número do seu id com a palavra "item" ("item 002" é o critério cujo id é CA- seguido de 002). Um teste é citado pelo nome da função (por exemplo test_ca_002_aceita_reserva_igual_ao_estoque). Uma "variante" é um desses documentos com os campos citados trocados por um teste e registrados em frontend/testes/variantes-execucao.ts; a variante continua válida no schema.

### Critérios de aceite
- CA-001: Dado o documento simulado do M2, o documento da demo Python e o documento da revisão do M1, quando o Test Execution Report é exibido sem filtros, então cada número exibido é igual, como texto, ao campo do documento indicado no data-campo do elemento que o mostra, e nenhum texto com dígito fica fora de um data-campo ou de um texto fixo marcado (elemento com o atributo data-fixo, usado só nos textos fixos escritos nesta spec).
- CA-002: Dado o código-fonte de frontend/src/telas depois do M4.3, quando ele é inspecionado por um teste, então o arquivo da rota de execução importa o resumo, as contagens, os motivos, a barra de filtros, a tabela e o painel do item do módulo comum e não declara funções com os mesmos nomes.
- CA-003: Dado o documento da demo Python (project.data_origin "simulado"), quando o relatório é exibido, então a faixa de dados simulados do M3 aparece no topo e o resumo mostra o marcador de origem do indicador test_pass_rate.

## RF-001 — Resumo da execução

### Descrição
O resumo mostra o indicador test_pass_rate como no M4.1: classificação, disponibilidade, atualidade, origem, a métrica Test Pass Rate (metric.display, numerator e denominator), a métrica secundária Manual Pass Rate, os marcadores de incompleto, desatualizado e inferido, a execução de origem, os motivos (reasons) e as limitações. As contagens mostradas são counts.passou, counts.falhou, counts.nao_executou, counts.total, counts.without_criterion, counts.manual_passou, counts.manual_falhou e counts.manual_pendente, cada uma só quando existe no documento. Um gráfico de barras mostra passou, falhou e nao_executou, nesta ordem, com uma tabela de dados acessível com os mesmos números. A limitação "tpr_nao_mede_cobertura" aparece com a mensagem do glossário quando o documento a traz. Indicador sem medida mostra N/A com availability_reason (message e code) e a tabela de testes é trocada pelo texto "O documento não traz itens para este indicador.".

### Critérios de aceite
- CA-004: Dado o documento simulado do M2, quando o resumo é exibido, então ele mostra a classificação "Crítico", o valor "60,0%", o numerador 3, o denominador 5 e as contagens passou 3, falhou 2, nao_executou 0, total 5, without_criterion 0, manual_passou 0, manual_falhou 0 e manual_pendente 0, cada número com o data-campo do seu campo.
- CA-005: Dado o documento da demo Python, quando o resumo é exibido, então ele mostra "Adequado", "100,0%", a métrica secundária Manual Pass Rate "N/A" e o motivo "sem_roteiros_executados" com a mensagem do documento.
- CA-006: Dado o documento simulado do M2, quando o resumo é exibido, então o motivo "testes_falharam" aparece com os dois testes reprovados citados no motivo.
- CA-007: Dado o documento simulado do M2, quando o resumo é exibido, então o gráfico de barras tem uma tabela acessível com passou, falhou e nao_executou, nessa ordem, cada número com data-campo.
- CA-008: Dado o documento da revisão do M1 (test_pass_rate com availability "ausente"), quando o relatório é exibido, então o resumo mostra "N/A", o rótulo "Sem dados", o código "sem_execucao" e a mensagem do availability_reason, e a tabela de testes é trocada por "O documento não traz itens para este indicador.".

## RF-002 — Tabela de testes

### Descrição
A tabela tem uma linha por item de test_pass_rate, na ordem do documento, com as colunas: Teste (id), Nome (detail.name), Arquivo (detail.file), Resultado (state, com rótulo e ícone próprios: passou "Aprovado", falhou "Reprovado", nao_executou "Não executado"), Duração (detail.duration_s, copiado como está, com a unidade "s"), Mensagem (detail.message, inteira, com quebra de linha), Critérios (detail.criterion_ids; cada id é um link para #/rastreabilidade?item= seguido do id), Qualidade (detail.quality.level e os códigos de detail.quality.defects; campo indisponível mostra "não disponibilizado pela fonte"), Origem da falha (RF-003) e Detalhe. Em documento 1.0 as colunas que dependem de detail mostram o texto do 1.0; Teste e Resultado continuam.

### Critérios de aceite
- CA-009: Dado o documento da demo Python, quando a tabela é exibida sem filtros, então ela tem 5 linhas na ordem do documento, todas com o resultado "Aprovado".
- CA-010: Dado o documento da demo Python, quando a linha do teste test_ca_001_recusa_reserva_acima_do_estoque é exibida, então ela mostra o nome copiado de detail.name, o arquivo "N/A", a duração "N/A", a mensagem "N/A", o critério item 001 com link para #/rastreabilidade?item= seguido do id do item 001 e a qualidade "não disponibilizado pela fonte".
- CA-011: Dado a variante falhas (o teste test_ca_002_aceita_reserva_igual_ao_estoque reprovado com detail.message "AssertionError: reserva recusada", detail.duration_s 0.0123 e detail.file "tests/sdqe/test_sdqe_rf_001.py"; o teste test_ca_004_nao_cadastrado_pedido_150_frete_cobrado não executado com detail.message "erro de coleta"), quando a tabela é exibida, então a linha do primeiro mostra "Reprovado", a mensagem, "0.0123 s" e o arquivo, e a linha do segundo mostra "Não executado" e "erro de coleta".
- CA-012: Dado o documento simulado do M2 (contrato 1.0), quando a tabela é exibida, então ela tem 5 linhas com id e resultado, as colunas Nome, Arquivo, Duração, Mensagem, Critérios, Qualidade e Origem da falha mostram "Detalhe não disponibilizado no documento (contrato 1.0).", e nenhuma dessas células mostra N/A ou 0.
- CA-013: Dado a variante qualidade-teste (o teste test_ca_001_recusa_reserva_acima_do_estoque com detail.quality {level "qualificado", defects [{code "instavel", detail "resultado mudou entre repetições"}], detects_violation true} e a fonte "qualidade" em detail.sources), quando a tabela é exibida, então a coluna Qualidade mostra "qualificado" e o código "instavel"; e quando o detalhe é aberto, o painel mostra a fonte "qualidade" com detects_violation e o texto do defeito.
- CA-014: Dado a variante teste-sem-criterio do M4.2 (um teste com detail.criterion_ids []), quando a linha é exibida, então a coluna Critérios mostra "lista vazia na fonte".

## RF-003 — Origem da falha e revisões humanas

### Descrição
Para um teste reprovado (state falhou), a coluna Origem da falha mostra, para cada critério de detail.criterion_ids que tem item de mesmo id em specification_compliance: (a) "confirmada por pessoa" e o valor de confirmed_origin da revisão humana usada no estado cujo item é o id do teste; senão (b) "provável, inferida pelo SDQE" e o valor de probable_origin do critério, com o estilo de valor inferido; senão (c) "sem classificação". Os valores aparecem com rótulo e código: codigo "Produto (código)", teste "Teste", spec "Especificação". Para teste aprovado ou não executado a coluna mostra "—". A legenda acima da tabela diz: "Origem confirmada só por revisão humana usada no estado; origem provável é inferida pelo SDQE. O núcleo não classifica falha de ambiente.". O painel lateral do teste (RF-005) mostra, depois dos campos do teste, um bloco "Falha e revisões humanas" por critério do teste com o estado de conformidade (selo do M4.1 com link para o Quality Report), probable_origin com o marcador de inferido, confirmed_origin e as revisões de falha do critério separadas em "usada no estado" e "Histórico (não usado no estado)", como no M4.1.

### Critérios de aceite
- CA-015: Dado a variante falhas (item 002 de specification_compliance com state "falha_em_investigacao", probable_origin "codigo", inferred_fields ["probable_origin"] e failure_reviews vazio), quando a linha do teste test_ca_002_aceita_reserva_igual_ao_estoque é exibida, então a coluna Origem da falha mostra "provável, inferida pelo SDQE", "Produto (código)" e "codigo" com o estilo de valor inferido, e não mostra "confirmada por pessoa".
- CA-016: Dado a variante falha-confirmada (a variante falhas com o item 002 em "nao_verificado", reasons ["teste_com_defeito"], confirmed_origin "teste" e duas revisões em failure_reviews: uma do teste test_ca_002_aceita_reserva_igual_ao_estoque com confirmed_origin "teste", reviewed_by "pessoa-revisora", valid true e used_for_state true; outra com valid false, invalid_reasons ["teste_alterado"] e used_for_state false), quando a linha do teste é exibida, então a coluna mostra "confirmada por pessoa" e "Teste".
- CA-017: Dado a mesma variante, quando o detalhe do teste é aberto, então o bloco "Falha e revisões humanas" do item 002 mostra o selo "Não verificado" com link para o Quality Report, uma revisão em "usada no estado" com "pessoa-revisora" e uma em "Histórico (não usado no estado)" com "teste_alterado".
- CA-018: Dado a variante falhas com o probable_origin do item 002 trocado por null e inferred_fields [], quando a linha do teste é exibida, então a coluna mostra "sem classificação".
- CA-019: Dado o documento da demo Python, quando a tabela é exibida, então a coluna Origem da falha de todas as linhas mostra "—" e a legenda de origem aparece acima da tabela.
- CA-020: Dado a variante falhas, quando a linha do teste test_ca_004_nao_cadastrado_pedido_150_frete_cobrado (não executado) é exibida, então a coluna Origem da falha mostra "—".

## RF-004 — Histórico de testes críticos

### Descrição
O bloco "Histórico de testes críticos" lista critical_history de test_pass_rate, na ordem do documento, com a execução (run_id), o fim (finished_at), os testes (items), se foi resolvido (resolved: "Resolvido" ou "Não resolvido") e a resolução (resolution.kind e resolution.run_id, ou "—"). Lista vazia mostra "O documento não traz histórico de testes críticos.". O bloco não conta execuções nem testes.

### Critérios de aceite
- CA-021: Dado o documento simulado do M2, quando o bloco é exibido, então ele tem 3 linhas com os run_id do documento na ordem do documento, cada uma com os dois testes reprovados e "Não resolvido".
- CA-022: Dado o documento da demo Python (critical_history vazio), quando o bloco é exibido, então ele mostra "O documento não traz histórico de testes críticos.".
- CA-023: Dado a variante historico-resolvido (o documento simulado do M2 com a primeira entrada de critical_history com resolved true e resolution {kind "revalidado", run_id igual ao source.run_id do indicador, items com o primeiro teste}), quando o bloco é exibido, então a primeira linha mostra "Resolvido" e "revalidado".

## RF-005 — Filtros, pesquisa, ordenação e painel

### Descrição
Os filtros ficam no hash, no formato do M3 e do M4.1 (#/execucao?chave=v1,v2). Chaves reconhecidas: estado (passou, falhou, nao_executou), criterio (texto: um id de detail.criterion_ids), origem (codigo, teste, spec, sem_classificacao: a origem mostrada na coluna Origem da falha, confirmada ou provável), busca (texto livre), ordem (id, -id, estado, -estado) e item (id do teste). As opções do filtro de critério são os ids distintos presentes no documento. Os filtros criterio e origem em documento 1.0 aparecem como ignorados. A busca compara, sem diferença de maiúsculas, o id, os códigos de reasons, detail.name, detail.file e detail.message. A ordem "estado" segue a ordem falhou, nao_executou, passou. "Limpar filtros" volta para #/execucao. Sem linhas, a tabela é trocada por "Nenhum item corresponde aos filtros.". O botão Detalhe de cada linha abre o painel lateral do M4.1 com o item do teste (campos por fonte, campos indisponíveis, evidências com artefato, ponteiro, trecho e o aviso de hash) seguido do bloco do RF-003; o hash item=<id> abre o painel do teste; Esc fecha o painel e devolve o foco ao botão.

### Critérios de aceite
- CA-024: Dado o documento simulado do M2 e o hash #/execucao?estado=falhou (o href do atalho "Ver testes que falharam" do Overview), quando o relatório é exibido, então a tabela tem exatamente as linhas dos testes test_ca_002_aceita_reserva_igual_ao_estoque e test_ca_004_nao_cadastrado_pedido_150_frete_cobrado.
- CA-025: Dado o documento da demo Python e o hash #/execucao?criterio= seguido do id do item 003, quando o relatório é exibido, então a tabela tem exatamente a linha do teste test_ca_003_cadastrado_pedido_100_frete_gratis.
- CA-026: Dado a variante falhas e o hash #/execucao?origem=codigo, quando o relatório é exibido, então a tabela tem exatamente a linha do teste test_ca_002_aceita_reserva_igual_ao_estoque; e dado a variante falha-confirmada e o mesmo hash, então a tabela fica vazia e mostra "Nenhum item corresponde aos filtros." (a origem confirmada é teste).
- CA-027: Dado a variante falhas e o hash #/execucao?busca=COLETA, quando o relatório é exibido, então a tabela tem exatamente a linha do teste não executado.
- CA-028: Dado a variante falhas e o hash #/execucao?ordem=estado, quando o relatório é exibido, então a primeira linha é a do teste reprovado, a segunda a do não executado e as demais as dos aprovados.
- CA-029: Dado o hash #/execucao?estado=falhou,inexistente&cor=azul, quando o relatório é exibido, então o aviso de filtros ignorados lista "estado=inexistente" e "cor=azul"; e dado o documento simulado do M2 e o hash #/execucao?criterio= seguido do id do item 001 e &origem=codigo, então o aviso lista o par criterio com esse id e "origem=codigo".
- CA-030: Dado o documento da demo Python, quando a pessoa escolhe "Reprovado" no filtro de resultado, então o hash passa a conter estado=falhou, a tabela é trocada por "Nenhum item corresponde aos filtros." e o botão "Limpar filtros" leva a #/execucao.
- CA-031: Dado o documento da demo Python, quando a pessoa aciona Detalhe na linha do teste test_ca_001_recusa_reserva_acima_do_estoque, então o painel mostra a fonte "resultado" com name, outcome e criterion_ids, a evidência ev-d3ea972a8be7 com o artefato de execução e o ponteiro /results/0, e o campo quality em "Não disponibilizado pela fonte".
- CA-032: Dado o documento simulado do M2, quando a pessoa aciona Detalhe na linha de um teste, então o painel mostra "Detalhe não disponibilizado no documento (contrato 1.0)." e as evidências do item.
- CA-033: Dado a variante falhas e o hash #/execucao?item= seguido do id do teste test_ca_002_aceita_reserva_igual_ao_estoque, quando o relatório é exibido, então o painel abre com o detalhe desse teste; e quando a pessoa aperta Esc, o painel fecha e o foco volta ao botão Detalhe da linha.
- CA-034: Dado a variante evidencia-quebrada-execucao (a evidência do primeiro teste trocada pelo id "ev-inexistente"), quando o relatório é exibido, então o resumo mostra "Integridade da evidência não confirmada." com a classificação do documento, e o painel do teste mostra "Referência quebrada" com "ev-inexistente".

## RF-006 — Navegação

### Descrição
A barra lateral marca "Test Execution" como ativa. O atalho "Ver testes que falharam" do Overview (#/execucao?estado=falhou) e o botão "Abrir relatório" do card Test Pass Rate (#/execucao) abrem o relatório. O cabeçalho tem "Voltar ao Overview" e os links "Quality Report" e "Traceability Matrix". As rotas #/mutacao-spec, #/impacto e #/quality-gate continuam com a página provisória do M3 até os seus marcos; os testes dos marcos anteriores que usavam #/execucao como exemplo de página provisória passam a usar #/mutacao-spec.

### Critérios de aceite
- CA-035: Dado o documento simulado do M2, quando a pessoa clica no atalho "Ver testes que falharam" do Overview, então o relatório abre com o hash #/execucao?estado=falhou e só as linhas dos dois testes reprovados.
- CA-036: Dado o documento da demo Python, quando a pessoa clica em "Abrir relatório" no card Test Pass Rate, então o relatório abre sem filtros e a barra lateral marca "Test Execution" com aria-current="page".
- CA-037: Dado o hash #/mutacao-spec, quando a página é exibida depois do M4.3, então ela continua mostrando a página provisória do M3.

## RF-007 — Tema, acessibilidade, offline e segurança

### Descrição
Os mesmos requisitos do M4.1 e do M4.2 valem para o relatório: axe-core (wcag2a, wcag2aa, wcag21a, wcag21aa) sem violações nos temas claro e escuro, com e sem o painel aberto; nenhuma requisição fora de file://; nenhum erro de console nem violação de CSP; texto hostil do documento aparece literal; texto longo não alarga a página; regressão visual com referências próprias do M4.3 no ambiente local e no job visual do CI, com tolerância de 1% dos pixels; roteiro @compat no Firefox e no WebKit do CI; e, com o documento de volume do M4.0 na escala 1, o relatório fica pronto sem erro no console e o tempo até a primeira tabela é registrado na entrega.

### Critérios de aceite
- CA-038: Dado o documento simulado do M2, o da demo Python e o da revisão do M1, quando o relatório é exibido nos temas claro e escuro, então o axe-core não acha violações, inclusive com o painel aberto.
- CA-039: Dado o contexto do Chromium offline com toda requisição que não é file:// abortada, quando o relatório é exibido com o documento simulado do M2, então a lista de requisições externas fica vazia e o gráfico está desenhado.
- CA-040: Dado uma variante da demo Python com "<img src=x onerror=alert(1)>" em detail.message e detail.name do primeiro teste, quando o relatório e o painel são exibidos, então o texto aparece literal, nenhum script é executado e não há erro de console nem violação de CSP.
- CA-041: Dado uma variante da demo Python com detail.message de 2.000 caracteres sem espaços no primeiro teste, quando o relatório é exibido em 1440 × 900, então a largura da página não passa da largura da janela.
- CA-042: Dado o documento da demo Python e o documento simulado do M2, quando o relatório é capturado em 1440 × 900 nos temas claro e escuro, então as capturas batem com as referências do M4.3 com tolerância de 1% dos pixels, no ambiente local e no job visual do CI.
- CA-043: Dado o roteiro @compat, quando ele roda no Firefox e no WebKit do CI, então o relatório abre offline, filtra pelo hash e abre o painel sem erros.
- CA-044: Dado o documento de volume do M4.0 na escala 1, quando o relatório é aberto no Chromium por file://, então ele fica pronto sem erro no console e o tempo até a primeira tabela é registrado em docs/dashboard/m4/m4.3/entrega.md.
- CA-045: Dado o Overview do documento simulado do M2 e do documento da demo Python depois do M4.3, quando as regiões são capturadas, então batem com as referências do M3 com tolerância de 1% dos pixels.
