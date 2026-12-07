# Specification Mutation Report do dashboard do SDQE (M4.4, sobre o contrato indicators 1.1)

## RF-000 — Regras comuns do relatório

### Descrição
O Specification Mutation Report é a rota #/mutacao-spec do painel em frontend/ (o mesmo dos marcos anteriores, um script clássico que abre por file:// sem servidor e sem rede). A única fonte de dados é o documento indicators já carregado e validado pelo painel, nas versões 1.0 e 1.1. O relatório usa o indicador specification_mutation_score. Ele copia campos do documento e não calcula score, proporções, contagens por estado ou por operador, classificações nem decisões do Quality Gate. Todo número exibido fica num elemento com o JSON Pointer do campo em data-campo. Todo texto do documento entra como texto, nunca como HTML. Valor ausente aparece como N/A com o motivo do documento, nunca como 0 nem como "Nenhum". Os componentes são os do módulo comum dos relatórios (frontend/src/telas/relatorio.ts: resumo, contagens, gráfico por estado, estados por operador, motivos, barra de filtros, tabela, painel lateral e bloco de evidência), sem cópia; a tabela de estados por operador do Quality Report passa a ser um bloco comum usado pelas duas mutações.

As regras de campo do detalhe são as do M4.1: campo em detail.unavailable_fields aparece como "não disponibilizado pela fonte"; campo null aparece como "N/A"; lista vazia aparece como "lista vazia na fonte"; em documento 1.0 cada coluna que depende de detail mostra "Detalhe não disponibilizado no documento (contrato 1.0).".

Estados. Os estados de mutante são os que o núcleo grava: Killed, Survived, Invalid, Equivalent, Indeterminado, "Não medido" (com espaço e acento) e sem_classificacao (mutante sem estado). O relatório nunca troca um estado: Survived com alegação de equivalência da IA (equivalence_claim_pending true) continua Survived e mostra "Equivalência alegada pela IA, pendente de decisão humana: não conta como Equivalent."; Survived mostra também "Possível lacuna nos testes — requer investigação", o mesmo texto do M3.

Documentos usados nos critérios: o "documento simulado do M2" (design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json, contrato 1.0), o "documento da demo Python" (frontend/testes/dados/demo-python-1.1.json, contrato 1.1, 10 mutantes: 9 Invalid e 1 "Não medido") e o "documento da revisão do M1" (docs/dashboard/m4/m4.0/exemplos/revisao-m1-indicators-1.1.json, contrato 1.1, sem execução). Um critério é citado pelo número do seu id com a palavra "item" ("item 005" é o critério cujo id é CA- seguido de 005); um mutante é citado pela posição na lista do documento ("o primeiro mutante"), porque o id do mutante contém o id do critério. Uma "variante" é um desses documentos com os campos citados trocados por um teste e registrados em frontend/testes/variantes-mutacao-spec.ts; a variante continua válida no schema e as contagens, o breakdown e a métrica da variante são os que o núcleo gravaria para os estados dela.

### Critérios de aceite
- CA-001: Dado o documento simulado do M2, o documento da demo Python, o documento da revisão do M1 e as variantes, quando o Specification Mutation Report é exibido sem filtros, então cada número exibido é igual, como texto, ao campo do documento indicado no data-campo do elemento que o mostra, e nenhum texto com dígito fica fora de um data-campo ou de um texto fixo marcado (elemento com o atributo data-fixo, usado só nos textos fixos escritos nesta spec).
- CA-002: Dado o código-fonte de frontend/src/telas depois do M4.4, quando ele é inspecionado por um teste, então o arquivo da rota de mutação da spec importa o resumo, as contagens, os estados por operador, os motivos, a barra de filtros, a tabela e o painel do item do módulo comum e não declara funções com os mesmos nomes; e o Quality Report usa o mesmo bloco de estados por operador.
- CA-003: Dado o documento da demo Python (project.data_origin "simulado"), quando o relatório é exibido, então a faixa de dados simulados do M3 aparece no topo e o resumo mostra o marcador de origem do indicador specification_mutation_score.

## RF-001 — Mutação de código e mutação de especificação

### Descrição
No topo do relatório, um bloco fixo "Mutação de código × mutação de especificação" explica a diferença, com textos fixos: "Mutação de código altera o programa e verifica se os testes percebem a mudança." e "Mutação de especificação altera o texto de um critério, aplica uma implementação experimental que obedece à regra mutada e roda os mesmos testes, sem mudar nenhum resultado esperado." e a lista dos estados: Killed "um teste ligado ao critério, que passava, falhou"; Survived "todos os testes passaram com a regra mutada"; Invalid "a implementação mutante falta, foi recusada ou não compila, ou os testes do critério não executaram"; Equivalent "só por decisão humana"; Indeterminado "a spec original não decide o caso; só por pessoa"; "Não medido" "não há teste ligado ao critério"; sem_classificacao "mutante sem estado (por exemplo, tempo esgotado ou falha fora do critério); fica fora do score". O bloco diz que o score é calculado pelo núcleo, só com Killed e Survived, e é informativo, e tem um link para a mutação de código no Quality Report (#/qualidade?indicador=code_mutation_score).

### Critérios de aceite
- CA-004: Dado o documento da demo Python, quando o relatório é exibido, então o bloco "Mutação de código × mutação de especificação" mostra os dois textos de definição e os sete estados com as descrições do RF-001, e tem um link para #/qualidade?indicador=code_mutation_score.
- CA-005: Dado o documento da revisão do M1, quando o relatório é exibido, então o bloco de explicação continua visível.

## RF-002 — Resumo da mutação

### Descrição
O resumo mostra o indicador specification_mutation_score como no M4.1: classificação, disponibilidade, atualidade, origem, a métrica Specification Mutation Score (metric.display, numerator, denominator e bounds quando existem), as métricas secundárias "Proporção classificada" e "Proporção pontuável", os marcadores de incompleto, desatualizado (com mismatched_inputs) e inferido, a execução de origem, o motivo de disponibilidade, os motivos (reasons) e as limitações. As contagens mostradas são counts.killed, survived, invalid, equivalent, indeterminate, not_measured, unclassified e total, cada uma só quando existe no documento. Um gráfico de barras mostra os sete estados na ordem dessas contagens, com uma tabela de dados acessível. Indicador sem medida mostra N/A com availability_reason, e a tabela de mutantes é trocada pelo texto "O documento não traz itens para este indicador.".

### Critérios de aceite
- CA-006: Dado o documento da demo Python, quando o resumo é exibido, então ele mostra o valor "N/A", o motivo "sem_mutantes_pontuaveis" com a mensagem "nenhum mutante Killed ou Survived", o marcador de desatualizado com "spec_sha256", "Proporção classificada" "100,0%" e "Proporção pontuável" "0,0%", e as contagens killed 0, survived 0, invalid 9, equivalent 0, indeterminate 0, not_measured 1, unclassified 0 e total 10, cada número com o data-campo do seu campo.
- CA-007: Dado o documento da demo Python, quando o resumo é exibido, então o motivo "suite_experimental" aparece com a mensagem "mutação medida com suíte experimental".
- CA-008: Dado o documento da demo Python, quando o resumo é exibido, então o gráfico tem uma tabela acessível com killed, survived, invalid, equivalent, indeterminate, not_measured e unclassified, nessa ordem, cada número com data-campo.
- CA-009: Dado a variante estados-mutacao (o primeiro mutante Killed com detail.killing_tests com um teste, o segundo Survived com equivalence_claim_pending true e detail.ai_equivalence_claim preenchido, o terceiro Equivalent com detail.equivalence_justification preenchido, o quarto Indeterminado e o quinto sem_classificacao com detail.needs_human_review true; contagens, breakdown, métrica "50,0%" e o motivo "sobreviventes" como o núcleo gravaria), quando o resumo é exibido, então ele mostra "50,0%", o numerador 1, o denominador 2 e o motivo "sobreviventes" com o segundo mutante.
- CA-010: Dado o documento da revisão do M1 (specification_mutation_score com availability "ausente"), quando o relatório é exibido, então o resumo mostra "N/A", o rótulo "Sem dados", o código "sem_execucao" e a mensagem do availability_reason, e a tabela de mutantes é trocada por "O documento não traz itens para este indicador.".

## RF-003 — Estados por operador

### Descrição
O bloco "Estados por operador" mostra breakdown.by_operator do indicador (contrato 1.1): uma linha por operador, na ordem do documento, com as contagens de cada estado e o total, copiadas. Em documento 1.0 o bloco mostra "Detalhe não disponibilizado no documento (contrato 1.0).". O bloco é o mesmo componente da seção Code Mutation do Quality Report.

### Critérios de aceite
- CA-011: Dado o documento da demo Python, quando o bloco é exibido, então ele tem as linhas "inversao_booleana" (invalid 5, total 5) e "remocao_condicao" (invalid 4, not_measured 1, total 5), cada número com o data-campo do seu campo em /indicators/specification_mutation_score/breakdown/by_operator.
- CA-012: Dado o documento simulado do M2 (contrato 1.0), quando o bloco é exibido, então ele mostra "Detalhe não disponibilizado no documento (contrato 1.0).".
- CA-013: Dado o documento da demo Python, quando a seção Code Mutation do Quality Report é exibida depois do M4.4, então o bloco de estados por operador dela continua com as mesmas linhas e números de antes.

## RF-004 — Tabela de mutantes

### Descrição
A tabela tem uma linha por item de specification_mutation_score, na ordem do documento, com as colunas: Mutante (id), Requisito (detail.requirement_id), Critério (detail.criterion_id, com link para #/rastreabilidade?item= seguido do id), Operador (detail.operator), Alteração (detail.original_text como "Original" e detail.mutated_text como "Mutado", inteiros, com quebra de linha, e detail.rationale), Testes que detectaram (detail.killing_tests), Estado (o estado copiado, com os avisos do RF-000 para Survived), Observação (detail.invalid_reason para Invalid; "Revisão humana necessária" quando detail.needs_human_review é true; para Equivalent, detail.equivalence_justification) e Detalhe. Em documento 1.0 as colunas que dependem de detail mostram o texto do 1.0; Mutante e Estado continuam.

### Critérios de aceite
- CA-014: Dado o documento da demo Python, quando a tabela é exibida sem filtros, então ela tem 10 linhas na ordem do documento, nove com o estado "Invalid" e a última com "Não medido".
- CA-015: Dado o documento da demo Python, quando a linha do primeiro mutante é exibida, então ela mostra o requisito "RF-001", o critério item 001 com link para #/rastreabilidade?item= seguido do id do item 001, o operador "inversao_booleana", o texto original e o texto mutado copiados, a justificativa "'recusada' invertido para 'aceita'", "lista vazia na fonte" em Testes que detectaram e "sem_implementacao" em Observação.
- CA-016: Dado a variante estados-mutacao, quando a linha do segundo mutante (Survived com alegação da IA) é exibida, então ela mostra "Survived", "Possível lacuna nos testes — requer investigação" e "Equivalência alegada pela IA, pendente de decisão humana: não conta como Equivalent.", e não mostra "Equivalent" como estado.
- CA-017: Dado a mesma variante, quando as linhas são exibidas, então o primeiro mutante mostra "Killed" e o teste de detail.killing_tests, o terceiro mostra "Equivalent" e a justificativa humana, o quarto mostra "Indeterminado" e o quinto mostra "sem_classificacao" e "Revisão humana necessária".
- CA-018: Dado o documento simulado do M2 (contrato 1.0), quando a tabela é exibida, então ela tem 10 linhas com id e estado, as colunas Requisito, Critério, Operador, Alteração, Testes que detectaram e Observação mostram "Detalhe não disponibilizado no documento (contrato 1.0).", e nenhuma dessas células mostra N/A ou 0.

## RF-005 — Filtros, pesquisa, ordenação e painel

### Descrição
Os filtros ficam no hash (#/mutacao-spec?chave=v1,v2). Chaves reconhecidas: estado (os sete estados do RF-000, com "Não medido" escrito como o núcleo grava), operador, requisito e criterio (texto: detail.operator, detail.requirement_id e detail.criterion_id, por igualdade), busca (texto livre), ordem (id, -id, estado, -estado) e item (id do mutante). O valor "NaoMedido", que a rota do M3 aceitava mas não é estado do núcleo, passa a aparecer como ignorado (correção do achado do M3). As opções dos filtros de operador, requisito e critério são os valores distintos presentes no documento. Os filtros operador, requisito e criterio em documento 1.0 aparecem como ignorados. A busca compara, sem diferença de maiúsculas, o id, detail.original_text, detail.mutated_text e detail.rationale. A ordem "estado" segue a ordem do RF-002. "Limpar filtros" volta para #/mutacao-spec. Sem linhas, a tabela é trocada por "Nenhum item corresponde aos filtros.". O botão Detalhe abre o painel lateral do M4.1 com o item do mutante (campos por fonte, campos indisponíveis, evidências com artefato, ponteiro, trecho e o aviso de hash); o hash item=<id> abre o painel; Esc fecha e devolve o foco ao botão.

### Critérios de aceite
- CA-019: Dado o documento da demo Python e o hash #/mutacao-spec?estado=Não%20medido, quando o relatório é exibido, então a tabela tem exatamente a linha do último mutante.
- CA-020: Dado o hash #/mutacao-spec?estado=NaoMedido, quando o relatório é exibido, então o aviso de filtros ignorados lista "estado=NaoMedido".
- CA-021: Dado o documento da demo Python e o hash #/mutacao-spec?operador=remocao_condicao, quando o relatório é exibido, então a tabela tem exatamente os cinco mutantes com esse operador, na ordem do documento.
- CA-022: Dado o documento da demo Python e o hash #/mutacao-spec?requisito=RF-003, quando o relatório é exibido, então a tabela tem exatamente a linha do último mutante; e com o hash #/mutacao-spec?criterio= seguido do id do item 001, exatamente o primeiro e o terceiro mutantes.
- CA-023: Dado o documento da demo Python e o hash #/mutacao-spec?busca=FRETE, quando o relatório é exibido, então a tabela tem exatamente os mutantes cujo texto original, texto mutado ou justificativa contém "frete" sem diferença de maiúsculas (do quinto ao nono mutante).
- CA-024: Dado a variante estados-mutacao e o hash #/mutacao-spec?ordem=estado, quando o relatório é exibido, então as linhas seguem a ordem Killed, Survived, Invalid, Equivalent, Indeterminado, "Não medido", sem_classificacao.
- CA-025: Dado o documento simulado do M2 e o hash #/mutacao-spec?operador=inversao_booleana&requisito=RF-001, quando o relatório é exibido, então o aviso de filtros ignorados lista "operador=inversao_booleana" e "requisito=RF-001".
- CA-026: Dado o documento da demo Python, quando a pessoa escolhe "Invalid" no filtro de estado, então o hash passa a conter estado=Invalid e a tabela mostra as nove linhas Invalid; e o botão "Limpar filtros" leva a #/mutacao-spec.
- CA-027: Dado o documento da demo Python, quando a pessoa aciona Detalhe na linha do primeiro mutante, então o painel mostra a fonte "mutante" com operator, original_text e mutated_text e a evidência do item com o artefato spec_mutation e o ponteiro /mutants/0.
- CA-028: Dado o documento simulado do M2, quando a pessoa aciona Detalhe na linha de um mutante, então o painel mostra "Detalhe não disponibilizado no documento (contrato 1.0)." e as evidências do item.
- CA-029: Dado o documento da demo Python e o hash #/mutacao-spec?item= seguido do id do último mutante, quando o relatório é exibido, então o painel abre com o detalhe desse mutante; e quando a pessoa aperta Esc, o painel fecha e o foco volta ao botão Detalhe da linha.
- CA-030: Dado a variante evidencia-quebrada-mutacao (a evidência do primeiro mutante trocada pelo id "ev-inexistente"), quando o relatório é exibido, então o resumo mostra "Integridade da evidência não confirmada." com a classificação do documento, e o painel do mutante mostra "Referência quebrada" com "ev-inexistente".

## RF-006 — Navegação

### Descrição
A barra lateral marca "Specification Mutation" como ativa. O atalho "Abrir a mutação da spec" do Overview (#/mutacao-spec?estado=Survived) e o botão "Abrir relatório" do card Specification Mutation Score (#/mutacao-spec) abrem o relatório. O cabeçalho tem "Voltar ao Overview" e os links "Quality Report" e "Traceability Matrix". As rotas #/impacto e #/quality-gate continuam com a página provisória do M3 até os seus marcos; os testes dos marcos anteriores que usavam #/mutacao-spec como exemplo de página provisória passam a usar #/impacto.

### Critérios de aceite
- CA-031: Dado o documento simulado do M2, quando a pessoa clica no atalho "Abrir a mutação da spec" do Overview, então o relatório abre com o hash #/mutacao-spec?estado=Survived e mostra "Nenhum item corresponde aos filtros." (o documento não tem Survived).
- CA-032: Dado o documento da demo Python, quando a pessoa clica em "Abrir relatório" no card Specification Mutation Score, então o relatório abre sem filtros e a barra lateral marca "Specification Mutation" com aria-current="page".
- CA-033: Dado o hash #/impacto, quando a página é exibida depois do M4.4, então ela continua mostrando a página provisória do M3.

## RF-007 — Tema, acessibilidade, offline e segurança

### Descrição
Os mesmos requisitos dos marcos anteriores: axe-core (wcag2a, wcag2aa, wcag21a, wcag21aa) sem violações nos temas claro e escuro, com e sem o painel aberto; nenhuma requisição fora de file://; nenhum erro de console nem violação de CSP; texto hostil do documento aparece literal; texto longo não alarga a página; regressão visual com referências próprias do M4.4 no ambiente local e no job visual do CI, com tolerância de 1% dos pixels; roteiro @compat no Firefox e no WebKit do CI; e, com o documento de volume do M4.0 na escala 1, o relatório fica pronto sem erro no console e o tempo até a primeira tabela é registrado na entrega.

### Critérios de aceite
- CA-034: Dado o documento simulado do M2, o da demo Python, o da revisão do M1 e a variante estados-mutacao, quando o relatório é exibido nos temas claro e escuro, então o axe-core não acha violações, inclusive com o painel aberto.
- CA-035: Dado o contexto do Chromium offline com toda requisição que não é file:// abortada, quando o relatório é exibido com o documento da demo Python, então a lista de requisições externas fica vazia e o gráfico está desenhado.
- CA-036: Dado uma variante da demo Python com "<img src=x onerror=alert(1)>" em detail.mutated_text e detail.rationale do primeiro mutante, quando o relatório e o painel são exibidos, então o texto aparece literal, nenhum script é executado e não há erro de console nem violação de CSP.
- CA-037: Dado uma variante da demo Python com detail.mutated_text de 2.000 caracteres sem espaços no primeiro mutante, quando o relatório é exibido em 1440 × 900, então a largura da página não passa da largura da janela.
- CA-038: Dado o documento da demo Python e o documento simulado do M2, quando o relatório é capturado em 1440 × 900 nos temas claro e escuro, então as capturas batem com as referências do M4.4 com tolerância de 1% dos pixels, no ambiente local e no job visual do CI.
- CA-039: Dado o roteiro @compat, quando ele roda no Firefox e no WebKit do CI, então o relatório abre offline, filtra pelo hash e abre o painel sem erros.
- CA-040: Dado o documento de volume do M4.0 na escala 1, quando o relatório é aberto no Chromium por file://, então ele fica pronto sem erro no console e o tempo até a primeira tabela é registrado em docs/dashboard/m4/m4.4/entrega.md.
- CA-041: Dado o Overview e o Quality Report do documento simulado do M2 e do documento da demo Python depois do M4.4, quando as regiões são capturadas, então batem com as referências do M3 e do M4.1 com tolerância de 1% dos pixels.
