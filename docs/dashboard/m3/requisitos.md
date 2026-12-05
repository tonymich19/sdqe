# Overview do dashboard do SDQE (M3)

## RF-000 — Regras comuns

### Descrição
O painel é o código em frontend/, compilado para um único script clássico (IIFE) que abre por file:// sem servidor e sem rede. A única fonte de dados é um documento do contrato indicators.v1 (docs/schemas/indicators.v1.schema.json, $id "sdqe/indicators/1.0"). O painel copia campos do documento e não calcula indicadores, percentuais, classificações, contagens nem o Quality Gate. Todo texto que vem do documento entra na página como texto (textContent ou atributo), nunca como HTML. Valor ausente de medida aparece como N/A com o motivo, nunca como 0 nem como "Nenhum". O painel não importa código do núcleo Python e o núcleo não importa código do painel. O "documento simulado do M2" é design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json. Cada número exibido fica num elemento próprio com o JSON Pointer do campo em data-campo; numa linha como "3 de 5", o 3 e o 5 ficam em elementos separados. Os documentos de teste que não são reais (variantes) ficam em frontend/testes/variantes.ts. As telas detalhadas dos relatórios (M4) e o comando sdqe painel (M5) estão fora deste escopo.

### Critérios de aceite
- CA-001: Dado o documento simulado do M2, quando o Overview é exibido, então cada número exibido (valores, contagens, numeradores e denominadores) é igual, como texto, a um campo do documento indicado no atributo data-campo do elemento que o mostra.
- CA-002: Dado o código-fonte em frontend/src, quando ele é inspecionado por um teste, então nenhum arquivo usa innerHTML, outerHTML, insertAdjacentHTML, document.write, eval ou new Function.
- CA-003: Dado o código-fonte em frontend/ e em src/sdqe, quando ele é inspecionado por um teste, então nenhum arquivo de frontend/src importa ou lê arquivos de src/sdqe e nenhum arquivo .py de src/sdqe contém a sequência de texto "frontend/" em lugar nenhum, comentários incluídos.
- CA-004: Dado um indicador com metric.value null, quando o card do indicador é exibido, então o valor mostrado é o texto de metric.display ("N/A") e o card mostra availability_reason.message e availability_reason.code.
- CA-005: Dado um indicador com metric.value null e availability_reason null (o schema aceita essa combinação), quando o card é exibido, então o valor é N/A e o card mostra o texto "motivo não disponibilizado no documento".

## RF-001 — Carregamento do documento

### Descrição
O painel tem dois caminhos de entrada. O primeiro é o arquivo dados.js na mesma pasta, que define window.SDQE_INDICADORES com o documento. O segundo é um seletor de arquivo na barra superior e na tela sem dados, que sugere arquivos .json (atributo accept) e aceita o arquivo escolhido pela pessoa sem conferir a extensão (o conteúdo decide), lido com FileReader, de até 20 MB, ou seja, até 20 × 1024 × 1024 = 20.971.520 bytes (um arquivo com exatamente 20.971.520 bytes é aceito). Enquanto o documento não foi lido e validado, a página mostra o estado de carregamento. Sem documento em dados.js, a página mostra o estado sem dados com o seletor. A barra superior diz de onde veio o documento: "dados.js" ou o nome do arquivo escolhido, mesmo quando o documento foi recusado. O build sempre grava dados.js; se a pessoa apagar o arquivo, o navegador registra a falta dele no console e o painel mostra a tela sem dados.

### Critérios de aceite
- CA-006: Dado o HTML do painel antes de o script rodar, quando a página é lida, então ela contém um elemento com role="status" e o texto "Carregando o documento".
- CA-007: Dado um dados.js que define window.SDQE_INDICADORES com um documento válido, quando o painel abre, então o Overview é exibido e a barra superior mostra a origem "dados.js".
- CA-008: Dado um dados.js que não define window.SDQE_INDICADORES, quando o painel abre, então a página mostra o título "Nenhum documento carregado", o seletor de arquivo e nenhum card de indicador.
- CA-009: Dado o painel aberto com o documento A, quando a pessoa escolhe no seletor um arquivo válido B, então o Overview passa a mostrar os campos de B e a barra superior mostra o nome do arquivo B.
- CA-010: Dado um arquivo escolhido que não é JSON, quando ele é lido, então a página mostra o estado de documento inválido com a mensagem "o arquivo não é um JSON válido" e nenhum card de indicador.
- CA-068: Dado um arquivo escolhido chamado documento.txt cujo conteúdo é um documento indicators.v1 válido, quando ele é lido, então o Overview é exibido e a barra superior mostra o nome documento.txt.
- CA-069: Dado o painel aberto com o documento válido A, quando a pessoa escolhe um arquivo B que não é JSON, então a página mostra o estado de documento inválido, a barra superior mostra o nome de B e nenhum card de A continua na página.
- CA-076: Dada uma pasta do painel sem o arquivo dados.js, quando o painel abre, então a página mostra o título "Nenhum documento carregado"; o erro de arquivo não encontrado que o navegador registra no console é esperado e não conta contra CA-062.
- CA-077: Dado um arquivo escolhido com exatamente 20.971.520 bytes cujo conteúdo é um documento válido (completado com espaços), quando ele é escolhido, então o Overview é exibido.
- CA-011: Dado um arquivo escolhido com 20.971.521 bytes, quando ele é escolhido, então a página mostra o estado de documento inválido com a mensagem "arquivo maior que 20 MB" e o arquivo não é lido.

## RF-002 — Validação do documento

### Descrição
Antes de mostrar qualquer indicador, o painel confere kind igual a "indicators", schema_version igual a "1.0" e indicators_version igual a "indicators.v1", e valida o documento inteiro contra o schema, inclusive as regras allOf. O validador é gerado no build pelo Ajv no modo standalone a partir do schema oficial e entra no script como código comum, sem eval e sem new Function. Os tipos TypeScript do documento são gerados do mesmo schema. As mensagens ficam em português: falta a propriedade obrigatória "x"; propriedade não prevista no contrato: "x"; deveria ser do tipo T; deveria ser V; deveria ser um destes valores: ...; não atende à regra condicional do contrato (then); valor proibido por uma regra do contrato; deveria ter pelo menos N item(ns); identificador errado: deveria ser V; o documento traz W. Outras palavras-chave do schema aparecem como "palavra: mensagem do Ajv". O script de geração é frontend/scripts/gerar-contrato.mjs (npm run gerar; npm run gerar:conferir só confere). Documento recusado mostra o estado de documento inválido: a lista de problemas, cada um com o caminho (JSON Pointer) e a mensagem, como texto, e nenhum indicador.

### Critérios de aceite
- CA-012: Dado um documento com indicators_version "1.0.0", quando ele é carregado, então a página mostra o estado de documento inválido com um problema no caminho /indicators_version com a mensagem 'deveria ser "indicators.v1"; o documento traz "1.0.0"' e nenhum card de indicador.
- CA-013: Dado um documento em que test_pass_rate tem availability "ausente" e classification "adequado", quando ele é carregado, então a página mostra o estado de documento inválido e a lista de problemas tem pelo menos um problema cujo caminho começa com /indicators/test_pass_rate.
- CA-014: Dado um documento sem o campo snapshot, quando ele é carregado, então o painel o recusa e a lista de problemas tem um problema no caminho / com a mensagem 'falta a propriedade obrigatória "snapshot"'.
- CA-015: Dado o validador gerado em frontend/src/gerado/validador.js, quando ele é inspecionado por um teste, então o arquivo não contém eval nem new Function e o resultado do script de geração rodado de novo é idêntico ao arquivo versionado.
- CA-016: Dados os tipos gerados em frontend/src/gerado/contrato.ts, quando o script de geração roda de novo a partir de docs/schemas/indicators.v1.schema.json, então o resultado é idêntico ao arquivo versionado.
- CA-017: Dados os documentos de exemplo (demo Python, demo TypeScript, simulado do M2) e os documentos inválidos dos testes, quando cada um é validado pelo validador standalone e pelo Ajv 2020 compilado em tempo de teste, então os dois dão o mesmo resultado (válido ou inválido) para todos.
- CA-018: Dada a página do painel aberta por file://, quando o documento é validado, então o console não registra nenhuma violação de Content-Security-Policy.

## RF-003 — Integridade das referências de evidência

### Descrição
O painel confere, sem recalcular nada, que as referências do documento apontam para registros que existem no próprio documento: cada id em metric.evidence, secondary_metrics[].evidence, reasons[].evidence e items[].evidence dos indicadores existe em evidence[].id; cada evidence[].artifact existe em artifacts[].id; cada source.artifacts[] e source.complementary[].artifact existe em artifacts[].id. O resultado aparece no quadro "Situação dos dados": a frase "todas as referências de evidência do documento existem" quando não há falha, ou a lista das referências quebradas com o caminho de onde saem e o id que falta. Referência quebrada não recusa o documento nem muda nenhum indicador.

### Critérios de aceite
- CA-019: Dado o documento simulado do M2, quando o Overview é exibido, então o quadro "Situação dos dados" mostra "todas as referências de evidência do documento existem".
- CA-020: Dado um documento válido em que metric.evidence de test_pass_rate cita o id "ev-inexistente", quando o Overview é exibido, então o quadro "Situação dos dados" lista a referência quebrada com o caminho /indicators/test_pass_rate/metric/evidence/0 e o id "ev-inexistente", e o card Test Pass Rate continua com o mesmo valor e a mesma classificação.
- CA-021: Dado um documento válido em que uma evidência cita um artifact que não existe em artifacts[], quando o Overview é exibido, então a lista de referências quebradas cita o caminho /evidence/N/artifact dessa evidência, em que N é o índice dela em evidence[].

## RF-004 — Quality Gate em destaque

### Descrição
O Quality Gate fica no topo do Overview, em largura total, com o callout aprovado no M2. Mostra quality_gate.gate.status, gate.profile, gate.code, quality_gate.source.run_id e cada motivo de gate.reasons (code, artifact e os items como selos em fonte mono). Status aprovado usa callout success com o ícone bi-shield-check; reprovado usa danger com bi-shield-x; incompleto usa warning com bi-shield-exclamation e borda tracejada. Quando um motivo tem mais de 10 itens, os 10 primeiros aparecem e os demais ficam num bloco recolhido "Ver todos os itens". Quando gate é null, o destaque mostra N/A com availability_reason do indicador quality_gate em cinza. O botão "Abrir o gate" leva à rota #/quality-gate.

### Critérios de aceite
- CA-022: Dado o documento simulado do M2 (gate reprovado, código 1, perfil padrao, 3 motivos), quando o Overview é exibido, então o destaque mostra "Reprovado", o ícone bi-shield-x, o perfil padrao, o código 1, o run_id da fonte e os 3 motivos com seus códigos e itens.
- CA-023: Dado um documento com gate.status "incompleto", quando o Overview é exibido, então o destaque usa a classe callout-warning, a classe sdqe-gate-incompleto e o texto "Incompleto".
- CA-024: Dado um documento com gate.status "aprovado" e gate.reasons vazio, quando o Overview é exibido, então o destaque usa callout-success, mostra "Aprovado" e o texto "nenhum motivo".
- CA-025: Dado um documento com quality_gate.gate null e availability "ausente" com availability_reason.code "gate_nao_gravado", quando o Overview é exibido, então o destaque mostra N/A, a mensagem e o código do motivo, e não usa as classes callout-success, callout-danger nem callout-warning.
- CA-026: Dado um motivo do gate com 12 itens, quando o Overview é exibido, então 10 itens aparecem visíveis e os 12 estão no documento da página, os 2 últimos dentro de um elemento details com o resumo "Ver todos os itens".

## RF-005 — Seis atalhos de investigação

### Descrição
Abaixo do gate ficam seis atalhos no small-box sólido original do AdminLTE, na ordem: Problemas na especificação (specification_quality, número counts.alerts, apoio counts.blocked), Critérios sem cobertura (requirement_coverage, número counts.without_test, apoio counts.partial), Problemas de conformidade (specification_compliance, número counts.nao_conforme_confirmado com o texto "confirmada por pessoa", apoio counts.falha_em_investigacao com o texto "Em investigação (não confirmada)" e counts.nao_verificado com o texto "Não verificado", cada um separado), Falhas na execução de testes (test_pass_rate, número counts.falhou, apoio counts.nao_executou e o texto "falha de teste ainda não é defeito confirmado"), Mutantes de código sobreviventes (code_mutation_score, número counts.survived) e Mutantes de especificação sobreviventes (specification_mutation_score, número counts.survived); os dois de mutação mostram o texto "Lacuna nos testes, não defeito confirmado" quando o número não é N/A. O fundo é a classificação do indicador: critico text-bg-danger, atencao text-bg-warning, adequado text-bg-success, null text-bg-secondary. Cada atalho tem o selo da classificação com ícone e texto, o selo de atualidade quando freshness é "desatualizado" e um motivo do indicador: o primeiro de reasons cujo code está na lista preferida do atalho (cobertura: criterio_sem_teste; conformidade: nao_conforme_confirmado, falha_em_investigacao, conformidade_nao_comprovada; testes: testes_falharam, testes_nao_executaram) ou, sem preferido, o primeiro de reasons; cobertura e conformidade mostram também os items desse motivo. Quando metric.value é null ou a chave do número não existe em counts, o número é N/A seguido de availability_reason.message, ou de "motivo não disponibilizado no documento" quando não há motivo. O rodapé leva à rota do relatório com o filtro do atalho.

### Critérios de aceite
- CA-027: Dado o documento simulado do M2, quando o Overview é exibido, então há exatamente seis atalhos small-box, na ordem Problemas na especificação, Critérios sem cobertura, Problemas de conformidade, Falhas na execução de testes, Mutantes de código sobreviventes e Mutantes de especificação sobreviventes, e os números são 0, 1, 1, 2, 2 e N/A, nessa ordem.
- CA-028: Dado um indicador com classification "critico", "atencao", "adequado" ou null, quando o atalho ligado a ele é exibido, então o fundo usa text-bg-danger, text-bg-warning, text-bg-success ou text-bg-secondary, e o selo mostra o texto "Crítico", "Atenção", "Adequado" ou "Sem classificação".
- CA-029: Dado o documento simulado do M2, quando o atalho Problemas de conformidade é exibido, então ele mostra 1 com "confirmada por pessoa", "Em investigação (não confirmada)" com 1 e "Não verificado" com 1, em elementos separados, e o motivo "não conformidade confirmada por pessoa" com o item CA-002.
- CA-078: Dado um documento em que requirement_coverage tem um único motivo, de code "outro" (diferente de criterio_sem_teste, o único code preferido do atalho de cobertura), quando o atalho Critérios sem cobertura é exibido, então ele mostra a mensagem desse motivo.
- CA-030: Dado o documento simulado do M2, em que specification_mutation_score tem metric.value null e counts.survived 0, quando o atalho Mutantes de especificação sobreviventes é exibido, então o elemento do número (h3) tem o texto N/A, o atalho mostra "nenhum mutante Killed ou Survived" e nenhum elemento do atalho aponta para counts/survived.
- CA-031: Dado um documento em que requirement_coverage tem availability "ausente", classification null (o contrato exige null com ausente) e counts vazio, quando o Overview é exibido, então o atalho Critérios sem cobertura mostra N/A e a mensagem do availability_reason, e o fundo é text-bg-secondary.
- CA-032: Dado o documento simulado do M2, quando os atalhos são exibidos, então o atalho Mutantes de código sobreviventes (número 2) mostra "Lacuna nos testes, não defeito confirmado" e, em todos os atalhos, cada ocorrência de "defeito confirmado" aparece dentro de "não defeito confirmado" ou de "não é defeito confirmado".
- CA-033: Dado o documento simulado do M2, quando os atalhos são exibidos, então os rodapés apontam para #/qualidade?indicador=specification_quality&tipo=alerta, #/rastreabilidade?estado=sem_teste, #/qualidade?indicador=specification_compliance&estado=nao_conforme_confirmado,falha_em_investigacao,nao_verificado, #/execucao?estado=falhou, #/qualidade?indicador=code_mutation_score&estado=Survived e #/mutacao-spec?estado=Survived.

## RF-006 — Sete indicadores

### Descrição
O Overview mostra os sete indicadores do M1: o Quality Gate no destaque (RF-004) e seis cards card-outline com fundo neutro e borda superior na cor da classificação, na ordem Specification Quality, Requirement Coverage, Specification Compliance, Test Pass Rate e, dentro do quadro "Mutação", Code Mutation Score e Specification Mutation Score. Cada card mostra label, o selo da classificação, metric.display, a linha "numerator de denominator" quando os dois não são null, cada métrica secundária como "label: display", os marcadores de disponibilidade, atualidade e origem, mismatched_inputs quando freshness é "desatualizado", a lista de reasons[].message e o link do relatório. Métrica secundária com value null mostra "N/A (motivo não disponibilizado no documento)", porque o contrato não liga a métrica secundária a um motivo. Disponibilidade incompleto, invalido e ausente usam as classes sdqe-disp-incompleto, sdqe-disp-invalido e sdqe-disp-ausente. Inferência (metric.inferred true) mostra o valor com a classe sdqe-inferido, o marcador "Inferido" e o intervalo de metric.bounds quando existe, no formato "entre L% e H%", com os números do documento escritos em pt-BR com uma casa decimal e vírgula. Card com data_origin "simulado" ganha a faixa "Simulado"; "real" ganha o marcador "Real"; "nao_declarada" ganha o marcador "Origem não declarada"; null ganha o marcador "Origem não informada". Os motivos com code sobreviventes ganham o texto "(lacuna de teste, não defeito)"; o motivo nao_conforme_confirmado ganha o selo "Revisada"; o motivo evidencia_experimental ganha o selo "Experimental"; o motivo falha_em_investigacao ganha o ícone bi-search.

### Critérios de aceite
- CA-034: Dado o documento simulado do M2, quando o Overview é exibido, então há exatamente seis cards de indicador e um destaque do Quality Gate, com os títulos iguais aos label do documento.
- CA-035: Dado o documento simulado do M2, quando o card Test Pass Rate é exibido, então ele mostra "60,0%", "3 de 5", "Manual Pass Rate: N/A" e "motivo não disponibilizado no documento".
- CA-036: Dado um indicador com availability "incompleto", "invalido" ou "ausente", quando o card é exibido, então ele tem a classe sdqe-disp-incompleto, sdqe-disp-invalido ou sdqe-disp-ausente e o marcador de disponibilidade "Incompleto", "Inválido" ou "Sem dados".
- CA-037: Dado um indicador com availability "invalido", quando o card é exibido, então o card não usa as classes card-danger, card-warning nem card-success.
- CA-038: Dado um indicador com metric.inferred true e metric.bounds {low: 66.7, high: 77.8}, quando o card é exibido, então o valor tem a classe sdqe-inferido, aparece o marcador "Inferido" e o texto "entre 66,7% e 77,8%".
- CA-039: Dado o documento simulado do M2, quando os cards de mutação são exibidos, então Code Mutation Score e Specification Mutation Score mostram o marcador "Desatualizado" e os mismatched_inputs do documento (app_sha256; app_sha256 e traceability_sha256).
- CA-040: Dado um documento com project.data_origin "real" e todos os indicadores com data_origin "real", quando o Overview é exibido, então nenhuma faixa "Simulado" aparece e cada card mostra o marcador "Real".
- CA-041: Dado o documento simulado do M2, quando o Overview é exibido, então cada um dos seis cards tem a faixa "Simulado" e a página tem a faixa listrada "Dados simulados".
- CA-042: Dado um indicador com data_origin "nao_declarada", quando o card é exibido, então ele mostra o marcador "Origem não declarada" e não mostra a faixa "Simulado".

## RF-007 — Cinco gráficos

### Descrição
Os gráficos aprovados no M2, com Chart.js e o tema do AdminLTE: Requirement Coverage em barra empilhada (covered, partial, without_test, blocked, manual, not_measured), Specification Compliance em barra empilhada (conforme, conforme_parcial, indicio_conformidade, falha_em_investigacao, nao_conforme_confirmado, nao_verificado), Test Pass Rate em rosca (passou, falhou, nao_executou), Code Mutation Score e Specification Mutation Score em barra empilhada (killed, survived, equivalent, invalid, indeterminate, not_measured, unclassified). Rótulos das partes, na ordem acima: Cobertos, Parciais, Sem teste, Bloqueados, Manuais, Não medidos; Conforme, Conforme parcial, Indício de conformidade, Em investigação, Não conforme confirmado, Não verificado; Passou, Falhou, Não executou; Killed, Survived, Equivalent, Invalid, Indeterminado, Não medido, Sem classificação. Cada parte usa o valor de counts como está, com o número na legenda ("rótulo: número"). Cada gráfico tem ao lado uma lista em texto, para leitores de tela, com um item "rótulo: número" por parte, na mesma ordem. Chave ausente em counts fica fora do gráfico; indicador sem nenhuma das chaves não tem gráfico.

### Critérios de aceite
- CA-043: Dado o documento simulado do M2, quando o Overview é exibido, então há cinco gráficos (cinco elementos canvas desenhados) e a lista em texto do gráfico de Test Pass Rate contém "Passou: 3", "Falhou: 2" e "Não executou: 0".
- CA-044: Dado um documento em que requirement_coverage tem counts vazio, quando o Overview é exibido, então o card Requirement Coverage não tem gráfico e os outros quatro gráficos aparecem.
- CA-070: Dado o documento simulado do M2, quando o Overview é exibido, então a lista em texto do gráfico de Requirement Coverage é, nesta ordem, "Cobertos: 5", "Parciais: 0", "Sem teste: 1", "Bloqueados: 0", "Manuais: 0" e "Não medidos: 0", e a do Code Mutation Score começa por "Killed: 6" e "Survived: 2".
- CA-045: Dado o documento simulado do M2, quando o gráfico de Requirement Coverage é exibido, então os dados dos conjuntos do Chart.js são iguais aos valores de counts das seis chaves, sem total, reviewed nem eligible.

## RF-008 — Situação dos dados

### Descrição
O quadro "Situação dos dados" mostra snapshot.temporal.consistent e a lista snapshot.temporal.stale; snapshot.completeness.complete e as listas missing, incomplete e invalid (cada lista vazia aparece como "vazia"); as contagens de snapshot.quality.counts com as chaves critico, atencao, adequado e sem_classificacao, rotuladas "crítico", "atenção", "adequado" e "sem classificação", cada uma só quando existe no documento; os booleanos aparecem como no documento (true ou false); e o resultado da integridade das referências (RF-003). A barra de título mostra as_of (ou "data não informada no documento" quando as_of é null), generator.name, generator.version e indicators_version. A faixa listrada "Dados simulados" aparece quando project.data_origin é "simulado"; o marcador "Origem não declarada" aparece na barra superior quando é "nao_declarada".

### Critérios de aceite
- CA-046: Dado o documento simulado do M2, quando o Overview é exibido, então o quadro mostra consistência temporal false com code_mutation_score e specification_mutation_score, completude true com as três listas vazias, e as contagens crítico 4, atenção 2, adequado 0 e sem classificação 1.
- CA-047: Dado um documento com as_of null, quando o Overview é exibido, então a barra de título mostra "data não informada no documento".
- CA-048: Dado um documento com snapshot.completeness.complete false e snapshot.completeness.missing ["coverage"], quando o Overview é exibido, então o quadro mostra completude false e o item coverage na lista missing.
- CA-049: Dado um documento com project.data_origin "nao_declarada", quando o Overview é exibido, então a faixa "Dados simulados" não aparece e a barra superior mostra "Origem não declarada".

## RF-009 — Tema claro e escuro

### Descrição
O seletor de tema do AdminLTE (Claro, Escuro, Automático) troca data-bs-theme do elemento html e guarda a escolha em localStorage na chave lte-theme. Automático segue a preferência do sistema (prefers-color-scheme). Os gráficos acompanham a troca pelo preset de tema do AdminLTE: a cor do texto das legendas passa a ser a do tema novo.

### Critérios de aceite
- CA-050: Dado o Overview no tema claro, quando a pessoa escolhe Escuro no seletor de tema, então o elemento html fica com data-bs-theme="dark" e localStorage lte-theme vale "dark".
- CA-071: Dado o navegador com prefers-color-scheme dark e localStorage lte-theme vazio, quando o painel abre, então o elemento html tem data-bs-theme="dark".
- CA-072: Dado o Overview no tema claro, quando a pessoa escolhe Escuro, então a cor das legendas dos gráficos (Chart.defaults.plugins.legend.labels.color) passa a ser igual ao valor de --bs-body-color com data-bs-theme="dark" e diferente do valor com data-bs-theme="light".
- CA-051: Dado localStorage lte-theme igual a "dark", quando o painel abre, então o elemento html já tem data-bs-theme="dark" antes do Overview ser exibido.

## RF-010 — Navegação, sidebar e filtros

### Descrição
A navegação usa o hash da URL. Rotas: #/overview (também hash vazio), #/qualidade (Quality Report), #/rastreabilidade (Traceability Matrix), #/execucao (Test Execution), #/mutacao-spec (Specification Mutation), #/impacto (Change Impact) e #/quality-gate (Quality Gate). As rotas de relatório mostram uma página provisória com o título do relatório e o texto "Relatório pendente: a tela detalhada será implementada no M4". Os filtros vêm depois de "?" no hash, no formato chave=valor separados por &, com valores separados por vírgula; cada valor vira um par chave = valor. Filtro reconhecido é um par em que a chave está na lista da rota e o valor está entre os valores aceitos dessa chave. Filtro ignorado é qualquer outro par. Chave repetida gera um par por ocorrência; parte sem "=" ou com valor vazio gera um par com valor vazio, mostrado como "(vazio)" entre os ignorados; nas rotas impacto e quality-gate todo par é ignorado. A página provisória mostra os filtros reconhecidos e, à parte, os ignorados, como texto já decodificado da URL (%3C vira <). Listas por rota: qualidade aceita indicador (specification_quality, specification_compliance, code_mutation_score), tipo (alerta) e estado (conforme, conforme_parcial, indicio_conformidade, falha_em_investigacao, nao_conforme_confirmado, nao_verificado, Survived); rastreabilidade aceita estado (coberto, coberto_parcial, sem_teste, bloqueado, manual, nao_medido); execucao aceita estado (passou, falhou, nao_executou); mutacao-spec aceita estado (Killed, Survived, Equivalent, Invalid, Indeterminado, NaoMedido); impacto e quality-gate não aceitam filtros. Rota desconhecida mostra "Página não encontrada" com link para o Overview. O item da rota atual na sidebar fica com a classe active e aria-current="page"; numa rota desconhecida nenhum item fica ativo. O título da aba é "<nome> · SDQE", em que o nome é "Overview" para #/overview, o título do relatório para as rotas de relatório (por exemplo "Traceability Matrix") e "Página não encontrada" para rota desconhecida. Quando a rota muda, o foco vai para o título principal (h1). A sidebar do AdminLTE fica aberta em telas de 992 px ou mais e recolhida abaixo disso, com o botão de abrir e fechar na barra superior.

### Critérios de aceite
- CA-052: Dado o painel aberto em #/overview, quando a pessoa clica no rodapé do atalho Critérios sem cobertura, então o hash vira #/rastreabilidade?estado=sem_teste, a página mostra "Traceability Matrix", o texto "Relatório pendente: a tela detalhada será implementada no M4" e o filtro reconhecido estado = sem_teste.
- CA-053: Dado o hash #/execucao?estado=falhou,inexistente&cor=azul, quando a página é exibida, então os filtros reconhecidos são estado = falhou e os ignorados são estado = inexistente e cor = azul.
- CA-073: Dado o hash #/impacto?estado=falhou&x&estado=, quando a página é exibida, então não há filtro reconhecido e os ignorados são estado = falhou, x = (vazio) e estado = (vazio).
- CA-074: Dado o hash #/execucao?estado=falhou&estado=passou, quando a página é exibida, então os filtros reconhecidos são estado = falhou e estado = passou.
- CA-054: Dado o hash #/nao-existe, quando a página é exibida, então ela mostra "Página não encontrada" e um link para #/overview.
- CA-055: Dado o painel numa das sete rotas conhecidas, quando a rota muda para outra rota conhecida, então só o item da sidebar da nova rota tem a classe active e aria-current="page" e o título da aba é "<nome> · SDQE"; quando muda para #/nao-existe, nenhum item tem a classe active e o título é "Página não encontrada · SDQE".
- CA-056: Dado o painel numa janela de 390 px de largura, quando a página abre, então a sidebar está recolhida; quando a pessoa aciona o botão de abrir a sidebar, então ela fica visível.
- CA-079: Dado o painel numa janela de 1280 px de largura, quando a página abre, então a sidebar está visível sem acionar o botão.
- CA-057: Dado o painel aberto em #/qualidade, quando a pessoa usa o botão voltar do navegador, então a página volta à rota anterior.

## RF-011 — Segurança e funcionamento offline

### Descrição
Todas as páginas têm a CSP default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'. Bootstrap, AdminLTE, Chart.js, Bootstrap Icons e a fonte Source Sans 3 vêm em vendor/ na pasta do painel, sem CDN. O dados.js é gravado com <, >, &, U+2028 e U+2029 escapados como \uXXXX. Texto do documento e da URL entra na página só como texto. O schema não restringe o formato dos textos (as_of, code, message e items são strings livres), então um documento com marcação nesses campos é válido e chega à tela. Links montados a partir do documento ou da URL só aceitam rotas internas que começam com #/.

### Critérios de aceite
- CA-058: Dado um documento válido em que mensagens, códigos, itens, labels, run_id e as_of contêm <img src=x onerror=...>, </script><script>...</script> e javascript:..., quando ele é carregado por dados.js e pelo seletor de arquivo, então nenhum script do documento é executado, nenhum elemento img além do logo é criado e o texto aparece literalmente na página.
- CA-059: Dado o hash #/execucao?estado=<img src=x onerror=alert(1)>, quando a página é exibida, então nenhum elemento img além do logo é criado e o filtro aparece entre os ignorados como o texto decodificado estado = <img src=x onerror=alert(1)>.
- CA-060: Dado o dados.js gravado a partir de um documento com </script> num motivo, quando o arquivo é lido, então ele não contém a sequência </script e o documento lido de volta é igual ao original.
- CA-061: Dado o navegador sem rede (modo offline e todas as requisições que não são file:// bloqueadas), quando o painel abre por file://, então o Overview é exibido completo e nenhuma requisição fora de file:// é feita. Completo quer dizer: o destaque do gate, os seis atalhos, os seis cards, os cinco gráficos desenhados, o quadro Situação dos dados, a fonte Source Sans 3 Variable carregada e a fonte bootstrap-icons carregada (document.fonts.check verdadeiro para as duas).
- CA-062: Dada qualquer página do painel numa pasta gravada pelo build, com o dados.js que o build grava, quando ela abre por file://, então o console não tem erros. A pasta sem dados.js de CA-076 fica fora deste critério, porque nela o navegador registra a falta do arquivo.

## RF-012 — Acessibilidade

### Descrição
O painel passa nas regras WCAG 2.1 A e AA do axe-core nos temas claro e escuro, no Overview, nos estados de carregamento, sem dados e documento inválido e nas páginas provisórias. Nenhum estado é transmitido só por cor: todo elemento que mostra um estado (atributo data-estado-de) tem texto visível que nomeia o estado.

### Critérios de aceite
- CA-063: Dado o Overview com o documento simulado do M2, quando o axe-core roda nos temas claro e escuro, então não há violações das regras wcag2a, wcag2aa, wcag21a e wcag21aa.
- CA-075: Dado o Overview com o documento simulado do M2 e com a variante "estados" de frontend/testes/variantes.ts, quando a página é inspecionada, então todo elemento com o atributo data-estado-de tem texto visível que contém o rótulo do estado: para classification, o rótulo da classificação (Crítico, Atenção, Adequado, Sem classificação ou, com disponibilidade inválido, ausente ou não se aplica, o rótulo da disponibilidade); para availability, o rótulo da disponibilidade, que é "Disponível" (disponivel), "Incompleto" (incompleto), "Inválido" (invalido), "Sem dados" (ausente) ou "Não se aplica" (nao_aplicavel); para freshness, Atual, Desatualizado ou Atualidade não informada; para gate/status, Aprovado, Reprovado ou Incompleto; para os booleanos do snapshot, true ou false.
- CA-064: Dadas as telas de carregamento (pasta do painel com js/painel.js vazio, para o estado de carregamento ficar na tela), sem dados, documento inválido, página provisória e página não encontrada, quando o axe-core roda em cada tela nos temas claro e escuro, então não há violações das mesmas regras.

## RF-013 — Build e testes

### Descrição
O build (npm run build em frontend/) gera frontend/dist com index.html, js/painel.js (IIFE), css/painel.min.css, vendor/ e dados.js. A validação inclui testes unitários e de contrato (Vitest), E2E, acessibilidade, regressão visual e rede desligada (Playwright), com os documentos das demos Python e TypeScript gerados pelo núcleo e com documentos inválidos, incompletos e desatualizados. A meta de cobertura do frontend é 90% de linhas, 90% de funções e 85% de ramos em frontend/src, sem contar o código gerado. A cobertura do núcleo continua com o mínimo de 90% em scripts/verificar.sh.

### Critérios de aceite
- CA-065: Dado o código do frontend, quando npm run test:cobertura roda, então a cobertura de frontend/src (sem frontend/src/gerado) é de pelo menos 90% de linhas, 90% de funções e 85% de ramos, e o comando termina com código de saída diferente de 0 abaixo disso.
- CA-066: Dados os documentos das demos Python e TypeScript gerados por sdqe indicadores, quando cada um é aberto no painel, então o Overview é exibido sem estado de documento inválido e cada número exibido confere com o documento (CA-001).
- CA-067: Dado o Overview com o documento simulado do M2 numa janela de 1440 × 900 no tema claro, quando a captura do quadro do Quality Gate, dos atalhos e dos cards é comparada com a mesma região do Overview aprovado no M2 (design-system/adminlte-design-system/assets/sdqe/index.html), então a diferença de pixels de cada região é medida e registrada em docs/dashboard/m3/entrega.md, na seção "Regressão visual", numa tabela com a região e a porcentagem de pixels diferentes. Além disso, a captura de cada região do M3 fica versionada como referência, e o teste de regressão falha quando uma captura nova difere da referência em mais de 1% dos pixels.
