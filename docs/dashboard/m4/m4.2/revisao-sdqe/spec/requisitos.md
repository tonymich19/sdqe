# Traceability Matrix do dashboard do SDQE (M4.2, sobre o contrato indicators 1.1)

## RF-000 — Regras comuns do relatório

### Descrição
A Traceability Matrix é a rota #/rastreabilidade do painel em frontend/ (o mesmo do M3 e do M4.1, um script clássico que abre por file:// sem servidor e sem rede). A única fonte de dados é o documento indicators já carregado e validado pelo painel, nas versões 1.0 e 1.1. O relatório usa três indicadores do documento: requirement_coverage (a matriz e o resumo), test_pass_rate (testes sem critério) e specification_compliance (estado de conformidade e rastreabilidade humana do mesmo critério, por igualdade de id). O relatório copia campos do documento e não calcula indicadores, percentuais, classificações, contagens nem decisões do Quality Gate; agrupar linhas por requisito não mostra número de grupo. Todo número exibido fica num elemento com o JSON Pointer do campo em data-campo. Todo texto do documento entra como texto, nunca como HTML. Valor ausente aparece como N/A com o motivo do documento, nunca como 0 nem como "Nenhum". Os componentes são os do Design System do M2, os do painel do M3 e os do grupo "Tabelas, filtros e painel lateral" do M4.1, reaproveitados do código do M4.1 (resumo do indicador, contagens, gráfico por estado, motivos, barra de filtros, tabela, painel lateral e bloco de evidência), sem cópia.

As regras de campo do detalhe são as do M4.1: campo em detail.unavailable_fields aparece como "não disponibilizado pela fonte"; campo null aparece como "N/A"; lista vazia aparece como "lista vazia na fonte"; em documento 1.0 cada coluna que depende de detail mostra "Detalhe não disponibilizado no documento (contrato 1.0).". Códigos de motivo aparecem como código, com a mensagem de glossary.reasons quando existe e "mensagem não disponibilizada no documento" quando não existe.

Teste associado a um critério não é comprovação de conformidade. O relatório mostra, acima da matriz, o aviso "Teste associado não comprova conformidade: o estado de conformidade de cada critério está na coluna Conformidade e no Quality Report." e a coluna Conformidade copia o state do item de mesmo id em specification_compliance, com o mesmo selo do M4.1 e um link para o detalhe desse item no Quality Report.

Documentos usados nos critérios: o "documento simulado do M2" (design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json, contrato 1.0), o "documento da demo Python" (frontend/testes/dados/demo-python-1.1.json, contrato 1.1) e o "documento da revisão do M1" (docs/dashboard/m4/m4.0/exemplos/revisao-m1-indicators-1.1.json, contrato 1.1, sem cobertura medida). Um item de critério é citado pelo número do seu id com a palavra "item" ("item 001" é o item cujo id é CA- seguido de 001), para que o id do dado não se confunda com os critérios desta especificação. Uma "variante" é um desses documentos com os campos citados trocados por um teste e registrados em frontend/testes/variantes-rastreabilidade.ts; a variante continua válida no schema.

### Critérios de aceite
- CA-001: Dado o documento simulado do M2, o documento da demo Python e o documento da revisão do M1, quando a Traceability Matrix é exibida sem filtros, então cada número exibido é igual, como texto, ao campo do documento indicado no data-campo do elemento que o mostra, e nenhum texto com dígito fica fora de um data-campo ou de um texto fixo marcado (elemento com o atributo data-fixo, usado só nos textos fixos escritos nesta spec).
- CA-002: Dado o código-fonte de frontend/src/telas depois do M4.2, quando ele é inspecionado por um teste, então o arquivo da rota de rastreabilidade importa o resumo, as contagens, a barra de filtros, a tabela e o painel do item do módulo comum do M4.1 e não declara funções com os mesmos nomes.
- CA-003: Dado o documento da demo Python, quando a matriz é exibida, então o aviso "Teste associado não comprova conformidade: o estado de conformidade de cada critério está na coluna Conformidade e no Quality Report." aparece acima da tabela.
- CA-004: Dado o documento da demo Python (project.data_origin "simulado"), quando a matriz é exibida, então a faixa de dados simulados do M3 aparece no topo e o resumo mostra o marcador de origem do indicador requirement_coverage.

## RF-001 — Resumo da cobertura

### Descrição
O resumo mostra o indicador requirement_coverage como no M4.1: classificação, disponibilidade, atualidade, origem, a métrica Requirement Coverage (metric.display, numerator e denominator), a métrica secundária Reviewed Coverage, os marcadores de incompleto, desatualizado e inferido, os motivos (reasons) e as limitações. As contagens mostradas são counts.covered, counts.partial, counts.without_test, counts.blocked, counts.manual, counts.not_measured, counts.reviewed, counts.exception e counts.eligible, cada uma só quando existe no documento. Um gráfico de barras mostra covered, partial, without_test, blocked, manual e not_measured, nesta ordem, com uma tabela de dados acessível com os mesmos números. Ao lado, o bloco "Testes sem critério" mostra counts.without_criterion de test_pass_rate. Indicador sem medida mostra N/A com availability_reason (message e code) e a matriz é trocada pelo texto "O documento não traz itens para este indicador.".

### Critérios de aceite
- CA-005: Dado o documento simulado do M2, quando o resumo é exibido, então ele mostra a classificação "Crítico", o valor "83,3%", o numerador 5, o denominador 6, Reviewed Coverage "33,3%" e as contagens covered 5, partial 0, without_test 1, blocked 0, manual 0, not_measured 0, reviewed 2 e eligible 6, cada número com o data-campo do seu campo.
- CA-006: Dado o documento simulado do M2 (sem counts.exception), quando o resumo é exibido, então não aparece contagem de exceção, nem 0 nem N/A.
- CA-007: Dado o documento da demo Python, quando o resumo é exibido, então os motivos "criterio_sem_teste" (com o item 005) e "evidencia_experimental" (com os itens 001, 002, 003, 004 e 006) aparecem com as mensagens do documento.
- CA-008: Dado o documento simulado do M2, quando o resumo é exibido, então o gráfico de barras tem uma tabela acessível com covered, partial, without_test, blocked, manual e not_measured, nessa ordem, cada número com data-campo.
- CA-009: Dado o documento da demo Python, quando o resumo é exibido, então o bloco "Testes sem critério" mostra 0 com o data-campo /indicators/test_pass_rate/counts/without_criterion.
- CA-010: Dado o documento da revisão do M1 (requirement_coverage com availability "ausente"), quando a matriz é exibida, então o resumo mostra "N/A", o rótulo "Sem dados", o código "sem_execucao" e a mensagem do availability_reason, e a matriz é trocada por "O documento não traz itens para este indicador.".

## RF-002 — Matriz requisito, critério e teste

### Descrição
A matriz tem uma linha por item de requirement_coverage, na ordem do documento, agrupada por requisito no contrato 1.1: antes da primeira linha de cada requisito (detail.requirement_id) há uma linha de grupo com o id e o título do requisito (detail.requirement_title), sem número. As colunas são: Critério (id), Texto (detail.text, inteiro, com quebra de linha), Estado de cobertura (state, com rótulo e ícone próprios: coberto "Coberto", coberto_parcial "Parcialmente coberto", sem_teste "Sem teste", bloqueado_critical "Bloqueado por Critical", avaliacao_humana "Avaliação humana", nao_medido "Não medido", nao_aplicavel "Não se aplica"), Testes (detail.tests[]: nome e resultado de cada teste, na ordem do documento; para critério manual, o resultado do roteiro em detail.manual_result.status com o caminho do roteiro), Relação (origin e evidence_level do item: "experimental" e "qualificada" aparecem como relação inferida pelo SDQE, "aprovado_humano" e "oficial" como relação confirmada por pessoa; o valor copiado aparece junto), Extensão (detail.extent), Partes em aberto (detail.open_parts), Exceção (detail.exception true mostra "Liberado por exceção humana: não é comprovação de conformidade."), Conformidade (RF-000) e Detalhe. Em documento 1.0 não há agrupamento e as colunas que dependem de detail mostram o texto do 1.0; a coluna Relação continua, porque origin e evidence_level existem no 1.0.

### Critérios de aceite
- CA-011: Dado o documento da demo Python, quando a matriz é exibida sem filtros, então ela tem 6 linhas de critério na ordem do documento e as linhas de grupo RF-001, RF-002 e RF-003, cada uma com o título copiado de detail.requirement_title, e nenhuma linha de grupo mostra número.
- CA-012: Dado o documento da demo Python, quando a linha do item 001 é exibida, então ela mostra o texto "Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.", o estado "Coberto", o teste "test_ca_001_recusa_reserva_acima_do_estoque" com o resultado "passou" e a extensão "integral".
- CA-013: Dado o documento da demo Python, quando a linha do item 005 é exibida, então o estado é "Sem teste", a coluna Testes mostra "lista vazia na fonte" e a coluna Relação mostra "N/A".
- CA-014: Dado o documento simulado do M2, quando as linhas do item 001 e do item 003 são exibidas, então a do item 001 mostra a relação confirmada por pessoa com "aprovado_humano" e "revisada", e a do item 003 mostra a relação inferida com "experimental".
- CA-015: Dado o documento simulado do M2 (contrato 1.0), quando a matriz é exibida, então não há linhas de grupo, as colunas Texto, Testes, Extensão, Partes em aberto e Exceção mostram "Detalhe não disponibilizado no documento (contrato 1.0).", e nenhuma dessas células mostra N/A ou 0.
- CA-016: Dado a variante estados-cobertura (item 004 coberto_parcial com open_parts ["valor exato do limite"], item 006 bloqueado_critical, item 005 avaliacao_humana com detail.kind "manual" e manual_result com status "pendente" e path "manual/roteiro-005.md", item 002 com detail.exception true), quando a matriz é exibida, então o item 004 mostra "Parcialmente coberto" e a parte "valor exato do limite", o item 006 mostra "Bloqueado por Critical", o item 005 mostra "Avaliação humana" e o roteiro "manual/roteiro-005.md" com "pendente", e o item 002 mostra "Liberado por exceção humana: não é comprovação de conformidade." sem trocar o estado.
- CA-017: Dado o documento simulado do M2, quando a coluna Conformidade é exibida, então o item 002 mostra "Não conformidade confirmada" e o item 004 mostra "Falha em investigação", copiados de specification_compliance, e cada selo tem um link para #/qualidade?indicador=specification_compliance&item= seguido do id.
- CA-018: Dado um documento em que um item de requirement_coverage não tem item de mesmo id em specification_compliance, quando a linha é exibida, então a coluna Conformidade mostra "—" e nenhum estado inventado.

## RF-003 — Testes sem critério

### Descrição
O bloco "Testes sem critério" lista os itens de test_pass_rate com kind "teste" cujo detail.criterion_ids é uma lista vazia, na ordem do documento, com o id do teste, o nome (detail.name), o arquivo (detail.file) e o resultado (state), e o botão Detalhe. A contagem exibida é counts.without_criterion do documento; o painel não conta as linhas. Em documento 1.0 o bloco mostra counts.without_criterion e o aviso "O documento não traz os critérios de cada teste (contrato 1.0); a lista está no artefato de execução.".

### Critérios de aceite
- CA-019: Dado o documento da demo Python, quando o bloco é exibido, então ele mostra 0 copiado de counts.without_criterion e o texto "O documento não traz testes sem critério.".
- CA-020: Dado a variante teste-sem-criterio (um teste de test_pass_rate com detail.criterion_ids [] e counts.without_criterion 1), quando o bloco é exibido, então ele lista exatamente esse teste, com nome, arquivo e resultado copiados do detail.
- CA-021: Dado o documento simulado do M2 (contrato 1.0), quando o bloco é exibido, então ele mostra counts.without_criterion e o aviso "O documento não traz os critérios de cada teste (contrato 1.0); a lista está no artefato de execução.".

## RF-004 — Rastreabilidade humana

### Descrição
Os registros humanos de rastreabilidade teste–critério são as entradas de detail.traceability do item de mesmo id em specification_compliance (contrato 1.1). A linha da matriz mostra, na coluna Relação, o marcador "registro humano usado no estado" quando alguma entrada tem used_for_state true. O painel lateral do critério (RF-006) mostra, depois dos campos do item de requirement_coverage, o bloco "Rastreabilidade humana" com as entradas usadas no estado ("usada no estado") e, separadas, as demais em "Histórico (não usado no estado)", como no M4.1. Entrada inválida ou desatualizada aparece só no histórico e nunca como confirmação.

### Critérios de aceite
- CA-022: Dado a variante rastreabilidade-humana (item 002 de specification_compliance com uma entrada de traceability usada no estado, autor "pessoa-revisora" e valid true, e outra não usada, valid false e invalid_reasons ["desatualizado"]), quando a linha do item 002 é exibida, então a coluna Relação mostra "registro humano usado no estado".
- CA-023: Dado a mesma variante, quando o detalhe do item 002 é aberto, então o bloco "Rastreabilidade humana" mostra uma entrada em "usada no estado" com "pessoa-revisora" e uma entrada em "Histórico (não usado no estado)" com "desatualizado".
- CA-024: Dado o documento da demo Python (detail.traceability vazio), quando o detalhe do item 001 é aberto, então o bloco "Rastreabilidade humana" mostra "lista vazia na fonte".

## RF-005 — Filtros, pesquisa e ordenação

### Descrição
Os filtros ficam no hash, no formato do M3 e do M4.1 (#/rastreabilidade?chave=v1,v2). Chaves reconhecidas: estado (coberto, coberto_parcial, sem_teste, bloqueado_critical, avaliacao_humana, nao_medido, nao_aplicavel), requisito (texto: detail.requirement_id, por igualdade), relacao (inferida, confirmada), busca (texto livre), ordem (id, -id, estado, -estado) e item (id). Os valores "bloqueado" e "manual" que a rota do M3 aceitava não são estados do núcleo e passam a aparecer como ignorados (correção do achado do M3). As opções do filtro de requisito são os valores distintos presentes no documento. relacao=inferida mantém os itens com origin experimental ou qualificada; relacao=confirmada mantém os itens com origin aprovado_humano ou oficial. A busca compara, sem diferença de maiúsculas, o id, os códigos de reasons, detail.text, detail.requirement_id e os nomes dos testes. A ordem "estado" segue a ordem da descrição do RF-002. Filtros de requisito em documento 1.0 aparecem como ignorados. "Limpar filtros" volta para #/rastreabilidade. Sem linhas, a matriz é trocada por "Nenhum item corresponde aos filtros.". O hash item=<id> abre o painel do critério.

### Critérios de aceite
- CA-025: Dado o documento simulado do M2 e o hash #/rastreabilidade?estado=sem_teste (o href do atalho do Overview), quando a matriz é exibida, então ela tem exatamente a linha item 005.
- CA-026: Dado o documento da demo Python e o hash #/rastreabilidade?requisito=RF-002, quando a matriz é exibida, então ela tem exatamente as linhas item 003, item 004 e item 006, sob a linha de grupo RF-002.
- CA-027: Dado o documento simulado do M2 e o hash #/rastreabilidade?relacao=confirmada, quando a matriz é exibida, então ela tem exatamente as linhas item 001 e item 002.
- CA-028: Dado o documento da demo Python e o hash #/rastreabilidade?busca=FRETE, quando a matriz é exibida, então ela tem exatamente as linhas cujo detail.text contém "frete" sem diferença de maiúsculas.
- CA-029: Dado o documento da demo Python e o hash #/rastreabilidade?ordem=-id, quando a matriz é exibida, então a primeira linha de critério é item 006 e a última é item 001.
- CA-030: Dado o hash #/rastreabilidade?estado=bloqueado,manual&cor=azul, quando a matriz é exibida, então o aviso de filtros ignorados lista "estado=bloqueado", "estado=manual" e "cor=azul"; e dado o documento simulado do M2 e o hash #/rastreabilidade?requisito=RF-001, então o aviso lista "requisito=RF-001".
- CA-031: Dado o documento da demo Python e o hash #/rastreabilidade?estado=bloqueado_critical, quando a matriz é exibida, então ela é trocada por "Nenhum item corresponde aos filtros." e o botão "Limpar filtros" leva a #/rastreabilidade.
- CA-032: Dado o documento da demo Python, quando a pessoa escolhe "Sem teste" no filtro de estado, então o hash passa a conter estado=sem_teste e a matriz mostra só a linha item 005.

## RF-006 — Painel lateral

### Descrição
O botão Detalhe de cada linha abre o painel lateral do M4.1 com o item de requirement_coverage (campos por fonte, campos indisponíveis, evidências com artefato, ponteiro, trecho e o aviso de hash), seguido do bloco do RF-004. Em documento 1.0 o painel mostra as evidências do item e o texto do 1.0. A evidência quebrada aparece como no M4.1 e conta para o aviso "Integridade da evidência não confirmada." do resumo, sem mudar a classificação recebida.

### Critérios de aceite
- CA-033: Dado o documento da demo Python, quando a pessoa aciona Detalhe na linha do item 001, então o painel mostra a fonte "requisito" com requirement_id "RF-001" e a fonte "criterio" com a evidência ev-174311396d02, cujo trecho é o texto do critério.
- CA-034: Dado o documento simulado do M2, quando a pessoa aciona Detalhe na linha do item 002, então o painel mostra "Detalhe não disponibilizado no documento (contrato 1.0)." e as evidências do item.
- CA-035: Dado o documento da demo Python e o hash #/rastreabilidade?item= seguido do id do item 003, quando a matriz é exibida, então o painel abre com o detalhe do item 003; e quando a pessoa aperta Esc, o painel fecha e o foco volta ao botão Detalhe do item 003.
- CA-036: Dado a variante evidencia-quebrada-cobertura (a evidência do item 001 de requirement_coverage é trocada pelo id "ev-inexistente"), quando a matriz é exibida, então o resumo mostra "Integridade da evidência não confirmada." com a classificação do documento, e o painel do item 001 mostra "Referência quebrada" com "ev-inexistente".

## RF-007 — Navegação

### Descrição
A barra lateral marca "Traceability Matrix" como ativa. O atalho "Abrir a matriz filtrada" do Overview (#/rastreabilidade?estado=sem_teste) e o botão "Abrir a matriz" do card Requirement Coverage (#/rastreabilidade) abrem a matriz. O cabeçalho tem "Voltar ao Overview" e o link "Quality Report". As rotas #/execucao, #/mutacao-spec, #/impacto e #/quality-gate continuam com a página provisória do M3 até os seus marcos; o critério de número 069 do M4.1, que citava #/rastreabilidade, passa a citar #/execucao.

### Critérios de aceite
- CA-037: Dado o documento simulado do M2, quando a pessoa clica no atalho "Abrir a matriz filtrada" do Overview, então a matriz abre com o hash #/rastreabilidade?estado=sem_teste e só a linha item 005.
- CA-038: Dado o documento da demo Python, quando a pessoa clica em "Abrir a matriz" no card Requirement Coverage, então a matriz abre sem filtros e a barra lateral marca "Traceability Matrix" com aria-current="page".
- CA-039: Dado o hash #/execucao, quando a página é exibida depois do M4.2, então ela continua mostrando a página provisória do M3.

## RF-008 — Tema, acessibilidade, offline e segurança

### Descrição
Os mesmos requisitos do M4.1 valem para a matriz: axe-core (wcag2a, wcag2aa, wcag21a, wcag21aa) sem violações nos temas claro e escuro, com e sem o painel aberto; nenhuma requisição fora de file://; nenhum erro de console nem violação de CSP; texto hostil do documento aparece literal; texto longo não alarga a página; regressão visual com referências próprias do M4.2 no ambiente local e no job visual do CI, com tolerância de 1% dos pixels; roteiro @compat no Firefox e no WebKit do CI; e, com o documento de volume do M4.0 na escala 1, a matriz fica pronta sem erro no console e o tempo até a primeira tabela é registrado na entrega.

### Critérios de aceite
- CA-040: Dado o documento simulado do M2, o da demo Python e o da revisão do M1, quando a matriz é exibida nos temas claro e escuro, então o axe-core não acha violações, inclusive com o painel aberto.
- CA-041: Dado o contexto do Chromium offline com toda requisição que não é file:// abortada, quando a matriz é exibida com o documento da demo Python, então a lista de requisições externas fica vazia e o gráfico está desenhado.
- CA-042: Dado uma variante da demo Python com "<img src=x onerror=alert(1)>" em detail.text e detail.requirement_title do item 001 de requirement_coverage, quando a matriz e o painel são exibidos, então o texto aparece literal, nenhum script é executado e não há erro de console nem violação de CSP.
- CA-043: Dado uma variante da demo Python com detail.text de 2.000 caracteres sem espaços no item 001, quando a matriz é exibida em 1440 × 900, então a largura da página não passa da largura da janela.
- CA-044: Dado o documento da demo Python e o documento simulado do M2, quando a matriz é capturada em 1440 × 900 nos temas claro e escuro, então as capturas batem com as referências do M4.2 com tolerância de 1% dos pixels, no ambiente local e no job visual do CI.
- CA-045: Dado o roteiro @compat, quando ele roda no Firefox e no WebKit do CI, então a matriz abre offline, filtra pelo hash e abre o painel sem erros.
- CA-046: Dado o documento de volume do M4.0 na escala 1, quando a matriz é aberta no Chromium por file://, então ela fica pronta sem erro no console e o tempo até a primeira tabela é registrado em docs/dashboard/m4/m4.2/entrega.md.
- CA-047: Dado o Overview do documento simulado do M2 e do documento da demo Python depois do M4.2, quando as regiões são capturadas, então batem com as referências do M3 com tolerância de 1% dos pixels.
