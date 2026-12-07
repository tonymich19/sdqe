# Change Impact Report do dashboard do SDQE (M4.5, sobre o contrato indicators 1.1)

## RF-000 — Regras comuns do relatório

### Descrição
O Change Impact Report é a rota #/impacto do painel em frontend/ (o mesmo dos marcos anteriores, um script clássico que abre por file:// sem servidor e sem rede). A única fonte de dados é o documento indicators já carregado e validado pelo painel. O relatório usa o bloco change_impact do contrato 1.1 (o impacto entre duas versões das entradas, gravado por `sdqe impacto`) e, para o estado atual dos critérios afetados, os itens de mesmo id em specification_compliance e requirement_coverage. change_impact não é um indicador: não tem métrica, contagens nem classificação, e o relatório não cria nenhuma (não conta requisitos, critérios nem testes). O relatório copia campos do documento. Todo número exibido fica num elemento com o JSON Pointer do campo em data-campo. Todo texto do documento entra como texto, nunca como HTML. Valor ausente aparece como N/A, nunca como 0 nem como "Nenhum". Os componentes são os do módulo comum dos relatórios (frontend/src/telas/relatorio.ts: barra de filtros, tabela, selo de conformidade, bloco de evidência e painel lateral), sem cópia.

Relação inferida. O núcleo liga um arquivo de teste a um critério quando o id do critério aparece no texto do arquivo de teste; os testes de tests_to_review são, portanto, testes potencialmente impactados, não dependências comprovadas. O relatório chama esses testes de "Testes potencialmente impactados" e mostra, junto da lista, o texto fixo "Associação inferida pelo SDQE: o arquivo de teste cita o id do critério. Não é dependência comprovada.".

Em documento 1.0, ou em documento 1.1 sem change_impact, o relatório mostra só "O documento não traz impacto de mudança (contrato 1.0)." ou, no 1.1, o motivo do documento.

Documentos usados nos critérios: o "documento simulado do M2" (design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json, contrato 1.0), o "documento da demo Python" (frontend/testes/dados/demo-python-1.1.json, contrato 1.1: um critério alterado, o item 006, com um arquivo de teste a revisar) e o "documento da revisão do M1" (docs/dashboard/m4/m4.0/exemplos/revisao-m1-indicators-1.1.json, contrato 1.1, impacto sem mudanças). Um critério é citado pelo número do seu id com a palavra "item" ("item 006" é o critério cujo id é CA- seguido de 006). Uma "variante" é um desses documentos com os campos citados trocados por um teste e registrados em frontend/testes/variantes-impacto.ts; a variante continua válida no schema e segue as regras do núcleo (coverage_gap só em critério adicionado sem teste; criteria_to_revalidate com os critérios não removidos).

### Critérios de aceite
- CA-001: Dado o documento simulado do M2, o documento da demo Python, o documento da revisão do M1 e as variantes, quando o Change Impact Report é exibido sem filtros, então cada número exibido é igual, como texto, ao campo do documento indicado no data-campo do elemento que o mostra, e nenhum texto com dígito fica fora de um data-campo ou de um texto fixo marcado (elemento com o atributo data-fixo, usado só nos textos fixos escritos nesta spec).
- CA-002: Dado o código-fonte de frontend/src/telas depois do M4.5, quando ele é inspecionado por um teste, então o arquivo da rota de impacto importa a barra de filtros, a tabela, o selo de conformidade e o bloco de evidência do módulo comum e não declara funções com os mesmos nomes.
- CA-003: Dado o documento simulado do M2 (contrato 1.0), quando o relatório é exibido, então ele mostra "O documento não traz impacto de mudança (contrato 1.0)." e nenhuma tabela de mudanças.
- CA-004: Dado a variante ausente (change_impact com availability "ausente", availability_reason com code "sem_impacto" e message "nenhuma execução gravou impact.json"), quando o relatório é exibido, então ele mostra "Sem dados", o código "sem_impacto" e a mensagem do documento, e nenhuma tabela de mudanças.

## RF-001 — Resumo do impacto

### Descrição
O bloco "Resumo do impacto" mostra: a disponibilidade (availability), a atualidade (freshness, com mismatched_inputs quando desatualizado), a execução (run_id), o resultado da comparação (detail.unchanged true: "Nenhuma mudança entre as versões comparadas."; false: "Há mudanças entre as versões comparadas."), o botão Evidência que abre o painel com as evidências de detail.sources, e o aviso "Integridade da evidência não confirmada." quando uma evidência citada pelo bloco não existe no documento. O bloco "Versões comparadas" mostra, para cada campo de detail.previous e detail.current que não é null em pelo menos um dos dois, o valor anterior e o atual, copiados; o relatório não compara os valores.

### Critérios de aceite
- CA-005: Dado o documento da demo Python, quando o resumo é exibido, então ele mostra "Disponível", "Atual", o run_id copiado de change_impact.run_id e "Há mudanças entre as versões comparadas.".
- CA-006: Dado o documento da revisão do M1 (detail.unchanged true), quando o resumo é exibido, então ele mostra "Nenhuma mudança entre as versões comparadas." e as tabelas de requisitos e critérios mostram "lista vazia na fonte".
- CA-007: Dado o documento da demo Python, quando o bloco "Versões comparadas" é exibido, então ele tem as linhas spec_path, spec_sha256, app_sha256, tests_sha256 e config_sha256, cada uma com o valor anterior e o atual copiados com data-campo, e nenhuma linha para campos null nos dois lados.
- CA-008: Dado a variante desatualizado (freshness "desatualizado" e mismatched_inputs ["tests_sha256"]), quando o resumo é exibido, então ele mostra "Desatualizado" e "tests_sha256".
- CA-009: Dado a variante evidencia-quebrada-impacto (a evidência de detail.sources trocada pelo id "ev-inexistente"), quando o resumo é exibido, então ele mostra "Integridade da evidência não confirmada."; e quando a pessoa aciona Evidência, o painel mostra "Referência quebrada" com "ev-inexistente".
- CA-010: Dado o documento da demo Python, quando a pessoa aciona Evidência no resumo, então o painel mostra a evidência de detail.sources com o artefato impact e o ponteiro do documento; e Esc fecha o painel e devolve o foco ao botão.

## RF-002 — Requisitos afetados

### Descrição
A tabela "Requisitos afetados" tem uma linha por entrada de detail.requirements, na ordem do documento, com: Requisito (requirement_id), Mudança (change, com rótulo e ícone: adicionado "Adicionado", alterado "Alterado", removido "Removido"), Campos alterados (fields_changed) e Testes potencialmente impactados (tests_to_review). Lista vazia mostra "lista vazia na fonte".

### Critérios de aceite
- CA-011: Dado o documento da demo Python (detail.requirements vazio), quando a tabela é exibida, então ela é trocada por "lista vazia na fonte".
- CA-012: Dado a variante mudancas (detail.requirements com RF-003 alterado em fields_changed ["title"] e um teste a revisar, e RF-004 adicionado sem testes), quando a tabela é exibida, então ela tem as linhas RF-003 com "Alterado", "title" e o teste, e RF-004 com "Adicionado" e "lista vazia na fonte".

## RF-003 — Critérios afetados

### Descrição
A tabela "Critérios afetados" tem uma linha por entrada de detail.criteria, na ordem do documento, com: Critério (criterion_id; com link para #/rastreabilidade?item= seguido do id quando o critério existe em requirement_coverage, e sem link quando foi removido), Requisito (requirement_id), Mudança, Texto anterior (before) e Texto atual (after) inteiros, com quebra de linha (null aparece como N/A), Testes potencialmente impactados (tests_to_review), Lacuna (coverage_gap true: "Critério sem teste associado: lacuna de cobertura") e Revalidação ("Revalidar" quando o id está em detail.criteria_to_revalidate, com o selo atual de conformidade do item de mesmo id em specification_compliance e link para o Quality Report; "—" quando não está). O aviso de relação inferida (RF-000) aparece acima da tabela.

### Critérios de aceite
- CA-013: Dado o documento da demo Python, quando a tabela é exibida, então ela tem a linha do item 006 com o requisito "RF-002", "Alterado", o texto anterior "Dado um cliente cadastrado, quando o pedido vale 99, então o frete é cobrado.", o texto atual "Dado um cliente cadastrado, quando o pedido vale 99,90, então o frete é cobrado.", o teste "tests/sdqe/test_sdqe_rf_002.py" e "Revalidar" com o selo de conformidade do item 006.
- CA-014: Dado o documento da demo Python, quando a tabela é exibida, então o aviso "Associação inferida pelo SDQE: o arquivo de teste cita o id do critério. Não é dependência comprovada." aparece acima dela, e a coluna de testes se chama "Testes potencialmente impactados".
- CA-015: Dado a variante mudancas (item 007 adicionado em RF-004 sem testes e com coverage_gap true; item 005 removido com before preenchido e after null), quando a tabela é exibida, então o item 007 mostra "Adicionado", "Critério sem teste associado: lacuna de cobertura" e "Revalidar"; e o item 005 mostra "Removido", o texto anterior, "N/A" no texto atual, "—" em Revalidação e nenhum link para a matriz.
- CA-016: Dado o documento da demo Python, quando a linha do item 006 é exibida, então o critério tem link para #/rastreabilidade?item= seguido do id do item 006.

## RF-004 — Testes potencialmente impactados, critérios a revalidar e regras do PRD

### Descrição
O bloco "Testes potencialmente impactados" lista detail.tests_to_review, na ordem do documento, com o aviso de relação inferida. O bloco "Critérios a revalidar" lista detail.criteria_to_revalidate, na ordem do documento, cada um com link para a matriz e o selo atual de conformidade. O bloco "Regras do PRD alteradas" lista detail.prd_rules_changed. Lista vazia mostra "lista vazia na fonte".

### Critérios de aceite
- CA-017: Dado o documento da demo Python, quando os blocos são exibidos, então "Testes potencialmente impactados" lista "tests/sdqe/test_sdqe_rf_002.py" com o aviso de relação inferida, "Critérios a revalidar" lista o item 006 com o selo de conformidade dele, e "Regras do PRD alteradas" mostra "lista vazia na fonte".
- CA-018: Dado a variante prd (detail.prd_rules_changed ["R-01"]), quando o bloco é exibido, então "Regras do PRD alteradas" lista "R-01".

## RF-005 — Filtros e pesquisa

### Descrição
Os filtros ficam no hash (#/impacto?chave=v1,v2). Chaves reconhecidas: mudanca (adicionado, alterado, removido), requisito (texto: requirement_id, por igualdade) e busca (texto livre). Os filtros valem para as tabelas de requisitos e de critérios. A busca compara, sem diferença de maiúsculas, os ids, before, after e os testes. As opções do filtro de requisito são os ids distintos presentes em detail.requirements e detail.criteria. "Limpar filtros" volta para #/impacto. Tabela sem linhas depois dos filtros mostra "Nenhum item corresponde aos filtros.". Em documento sem change_impact.detail os filtros aparecem como ignorados.

### Critérios de aceite
- CA-019: Dado a variante mudancas e o hash #/impacto?mudanca=adicionado, quando o relatório é exibido, então a tabela de requisitos tem só RF-004 e a de critérios só o item 007.
- CA-020: Dado a variante mudancas e o hash #/impacto?requisito=RF-002, quando o relatório é exibido, então a tabela de critérios tem só o item 006 e a de requisitos mostra "Nenhum item corresponde aos filtros.".
- CA-021: Dado o documento da demo Python e o hash #/impacto?busca=99,90, quando o relatório é exibido, então a tabela de critérios tem a linha do item 006.
- CA-022: Dado o hash #/impacto?mudanca=renomeado&cor=azul, quando o relatório é exibido, então o aviso de filtros ignorados lista "mudanca=renomeado" e "cor=azul"; e dado o documento simulado do M2 e o hash #/impacto?mudanca=alterado, o aviso lista "mudanca=alterado".
- CA-023: Dado o documento da demo Python, quando a pessoa escolhe "Removido" no filtro de mudança, então o hash passa a conter mudanca=removido, a tabela de critérios mostra "Nenhum item corresponde aos filtros." e o botão "Limpar filtros" leva a #/impacto.

## RF-006 — Navegação

### Descrição
A barra lateral marca "Change Impact" como ativa. O cabeçalho tem "Voltar ao Overview" e os links "Traceability Matrix" e "Quality Report". A rota #/quality-gate continua com a página provisória do M3 até o M4.6; os testes dos marcos anteriores que usavam #/impacto como exemplo de página provisória passam a usar #/quality-gate.

### Critérios de aceite
- CA-024: Dado o documento da demo Python e o hash #/impacto, quando o relatório é exibido, então a barra lateral marca "Change Impact" com aria-current="page" e o cabeçalho tem os links para #/rastreabilidade e #/qualidade.
- CA-025: Dado o hash #/quality-gate, quando a página é exibida depois do M4.5, então ela continua mostrando a página provisória do M3.

## RF-007 — Tema, acessibilidade, offline e segurança

### Descrição
Os mesmos requisitos dos marcos anteriores: axe-core sem violações nos temas claro e escuro, com e sem o painel aberto; nenhuma requisição fora de file://; nenhum erro de console nem violação de CSP; texto hostil literal; texto longo não alarga a página; referências visuais próprias do M4.5 no ambiente local e no job visual do CI, com tolerância de 1% dos pixels; roteiro @compat no Firefox e no WebKit do CI.

### Critérios de aceite
- CA-026: Dado o documento simulado do M2, o da demo Python, o da revisão do M1 e a variante mudancas, quando o relatório é exibido nos temas claro e escuro, então o axe-core não acha violações, inclusive com o painel de evidência aberto.
- CA-027: Dado o contexto do Chromium offline com toda requisição que não é file:// abortada, quando o relatório é exibido com o documento da demo Python, então a lista de requisições externas fica vazia.
- CA-028: Dado uma variante da demo Python com "<img src=x onerror=alert(1)>" em after do primeiro critério e no primeiro teste a revisar, quando o relatório é exibido, então o texto aparece literal, nenhum script é executado e não há erro de console nem violação de CSP.
- CA-029: Dado uma variante da demo Python com after de 2.000 caracteres sem espaços no primeiro critério, quando o relatório é exibido em 1440 × 900, então a largura da página não passa da largura da janela.
- CA-030: Dado o documento da demo Python e a variante mudancas, quando o relatório é capturado em 1440 × 900 nos temas claro e escuro, então as capturas batem com as referências do M4.5 com tolerância de 1% dos pixels, no ambiente local e no job visual do CI.
- CA-031: Dado o roteiro @compat, quando ele roda no Firefox e no WebKit do CI, então o relatório abre offline, filtra pelo hash e abre o painel de evidência sem erros.
