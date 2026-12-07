# Quality Gate Report do dashboard do SDQE (M4.6, sobre os contratos indicators 1.0 e 1.1)

## RF-000 — Regras comuns do relatório

### Descrição
O Quality Gate Report é a rota #/quality-gate do painel em frontend/ (o mesmo dos marcos anteriores, um script clássico que abre por file:// sem servidor e sem rede). A única fonte de dados é o documento indicators já carregado e validado pelo painel. O relatório explica a decisão que o núcleo gravou no manifest da execução (indicators.quality_gate.gate: status, profile, code e reasons) e não cria um segundo mecanismo de decisão: não recalcula o status, não soma motivos, não decide se um motivo bloqueia e não muda a classificação recebida. Todo número exibido fica num elemento com o JSON Pointer do campo em data-campo. Todo texto do documento entra como texto, nunca como HTML. Valor ausente aparece como N/A ou com o motivo do documento, nunca como 0 nem como "Nenhum". Os componentes são os do módulo comum dos relatórios (frontend/src/telas/relatorio.ts: resumo do indicador, barra de filtros, tabela, selo de conformidade, códigos, bloco de evidência e painel lateral), sem cópia.

Textos fixos. O relatório tem textos fixos escritos a partir do código e da documentação do núcleo (docs/guia.md, seção do código de saída; src/sdqe/contracts/models.py, QualityGate e RiskGate; src/sdqe/pipeline.py, evaluate_gate). Eles explicam os quatro status, os dois perfis e os três códigos de saída. O texto fixo descreve a regra; não é aplicado aos dados pelo painel.

A página provisória do M3 ("Relatório pendente") deixa de ser usada, porque todas as rotas do painel passam a ter relatório.

Documentos usados nos critérios: o "documento simulado do M2" (design-system/adminlte-design-system/assets/sdqe/dados/indicators.v1.simulado.json, contrato 1.0, gate reprovado com três motivos, um deles testes_falharam com dois testes), o "documento da demo Python" (frontend/testes/dados/demo-python-1.1.json, contrato 1.1, gate reprovado com os motivos classificacao_pendente e criterio_sem_teste) e o "documento da revisão do M1" (docs/dashboard/m4/m4.0/exemplos/revisao-m1-indicators-1.1.json, contrato 1.1, quality_gate ausente com o motivo sem_execucao). Um critério é citado pelo número do seu id com a palavra "item" ("item 005" é o critério cujo id é CA- seguido de 005). Uma "variante" é um desses documentos com os campos citados trocados por um teste e registrados em frontend/testes/variantes-gate.ts; a variante continua válida no schema e segue as regras do núcleo (aprovado_com_excecoes só no perfil padrão e com código 0; incompleto com código 2 e o motivo etapa_incompleta; o motivo do gate por risco só com risk_gate preenchido).

### Critérios de aceite
- CA-001: Dado o documento simulado do M2, o documento da demo Python, o documento da revisão do M1 e as variantes, quando o Quality Gate Report é exibido sem filtros, então cada número exibido é igual, como texto, ao campo do documento indicado no data-campo do elemento que o mostra, e nenhum texto com dígito fica fora de um data-campo ou de um texto fixo marcado (elemento com o atributo data-fixo, usado só nos textos fixos escritos nesta spec).
- CA-002: Dado o código-fonte de frontend/src/telas depois do M4.6, quando ele é inspecionado por um teste, então o arquivo da rota do gate importa o resumo do indicador, a barra de filtros, a tabela, o selo de conformidade e o bloco de evidência do módulo comum e não declara funções com os mesmos nomes.
- CA-003: Dado o documento da revisão do M1, quando o relatório é exibido, então o resumo mostra "Sem dados", o código "sem_execucao" e a mensagem do documento, e a página não mostra a tabela de motivos.
- CA-004: Dado o código-fonte de frontend/src depois do M4.6, quando ele é inspecionado por um teste, então nenhum arquivo exporta a função da página provisória, e toda rota declarada em frontend/src/rotas.ts tem relatório.

## RF-001 — Decisão do núcleo

### Descrição
O bloco "Decisão do núcleo" mostra o status do gate com rótulo e ícone (os mesmos do Overview), o perfil (profile), o código de saída (code) e a execução (source.run_id), copiados. Ao lado, o resumo do indicador quality_gate (o mesmo componente dos outros relatórios) mostra classificação, disponibilidade, atualidade, origem dos dados, última tentativa e o botão Evidência. Quando o documento tem referência de evidência quebrada ligada ao quality_gate, o resumo mostra "Integridade da evidência não confirmada." sem mudar a decisão.

O bloco "Como o núcleo decide" mostra os textos fixos de RF-000 numa lista de definições com os quatro status (aprovado, aprovado_com_excecoes, reprovado, incompleto), os dois perfis (padrao, oficial) e os códigos 0, 1 e 2. O status e o perfil do documento são marcados como "nesta execução"; a marcação é a comparação do texto do status com a chave da definição, sem regra nova.

### Critérios de aceite
- CA-005: Dado o documento da demo Python, quando o bloco "Decisão do núcleo" é exibido, então ele mostra "Reprovado", o perfil "padrao", o código de saída 1 e o run_id do source do quality_gate, cada um com data-campo.
- CA-006: Dado o documento da demo Python, quando o bloco "Como o núcleo decide" é exibido, então ele tem as definições dos quatro status, dos dois perfis e dos três códigos; a definição "reprovado" e a do perfil "padrao" são as únicas marcadas "nesta execução".
- CA-007: Dado a variante excecoes (status aprovado_com_excecoes, código 0, perfil padrao, motivo excecao_humana com o item 001 e gate_context.exceptions com o item 001), quando o bloco é exibido, então ele mostra "Aprovado com exceções", o código 0, e a definição de aprovado_com_excecoes diz que a aprovação não é integral.
- CA-008: Dado a variante incompleto (status incompleto, código 2, motivo etapa_incompleta com a etapa "executar"), quando o relatório é exibido, então o bloco mostra "Incompleto" e o código 2, e a tabela de motivos tem a linha etapa_incompleta com "executar".
- CA-009: Dado a variante evidencia-quebrada-gate (a evidência da métrica do quality_gate trocada pelo id "ev-inexistente"), quando o relatório é exibido, então o resumo mostra "Integridade da evidência não confirmada." e o status continua "Reprovado"; e quando a pessoa aciona Evidência, o painel mostra "Referência quebrada" com "ev-inexistente".
- CA-010: Dado o documento da demo Python, quando a pessoa aciona Evidência no resumo, então o painel mostra a evidência da métrica com o artefato manifest e o ponteiro /quality_gate; e Esc fecha o painel e devolve o foco ao botão.

## RF-002 — Motivos do gate

### Descrição
A tabela "Motivos do gate" tem uma linha por entrada de gate.reasons, na ordem do documento, com: Motivo (code), Artefato (artifact; null aparece como N/A), Mensagem (message do motivo de mesmo índice em quality_gate.reasons, quando o code é igual; senão N/A), Itens (items, inteiros, com link quando o id existe no documento: critério de requirement_coverage para #/rastreabilidade?item=, teste de test_pass_rate para #/execucao?item=; os demais sem link) e Evidência (botão com as evidências do motivo de mesmo índice em quality_gate.reasons). Lista de itens vazia aparece como "lista vazia na fonte". Gate sem motivos mostra "O núcleo não gravou motivo para este gate.".

Filtros no hash: motivo (um ou mais códigos, separados por vírgula) e busca (texto no código, no artefato, na mensagem e nos itens). Filtro que não se aplica (por exemplo, com gate ausente) é ignorado e listado em "Filtros ignorados".

### Critérios de aceite
- CA-011: Dado o documento da demo Python, quando a tabela é exibida, então ela tem as linhas classificacao_pendente (artefato coverage.json, mensagem "motivo do gate (coverage.json)", os itens 001 a 006) e criterio_sem_teste (o item 005), nessa ordem.
- CA-012: Dado o documento da demo Python, quando a linha criterio_sem_teste é exibida, então o item 005 tem link para #/rastreabilidade?item= seguido do id do item 005.
- CA-013: Dado o documento simulado do M2, quando a linha testes_falharam é exibida, então cada um dos dois testes tem link para #/execucao?item= seguido do id do teste.
- CA-014: Dado o documento da demo Python e o hash #/quality-gate?motivo=criterio_sem_teste, quando a tabela é exibida, então ela tem só a linha criterio_sem_teste, e o seletor de motivo mostra o filtro aplicado.
- CA-015: Dado o documento da demo Python e o hash #/quality-gate?busca= seguido do id do item 005, quando a tabela é exibida, então ela tem as duas linhas, porque as duas citam o item 005; e com busca=nada-casa ela mostra "Nenhum item corresponde aos filtros." com o botão "Limpar filtros".
- CA-016: Dado a variante sem-motivos (status aprovado, código 0 e reasons vazio no gate e no indicador), quando a tabela é exibida, então ela é trocada por "O núcleo não gravou motivo para este gate.".
- CA-017: Dado o documento da demo Python, quando a pessoa aciona Evidência na linha classificacao_pendente, então o painel mostra a evidência do motivo com o ponteiro /quality_gate/reasons/0.
- CA-018: Dado o documento da revisão do M1 e o hash #/quality-gate?motivo=x&cor=azul, quando o relatório é exibido, então "Filtros ignorados" lista "motivo=x" e "cor=azul".

## RF-003 — Exceções humanas

### Descrição
O bloco "Exceções humanas" (contrato 1.1) lista quality_gate.gate_context.exceptions, na ordem do documento: cada critério com link para a matriz e o selo atual de conformidade. Acima da lista fica o texto fixo "Exceção humana autorizada não é cobertura nem comprovação de qualidade." Abaixo, o texto fixo "Quem autorizou, quando, a justificativa e a validade da exceção não estão no documento de indicadores; ficam no analysis.json da execução." Lista vazia mostra "lista vazia na fonte". No contrato 1.0, ou sem gate_context, o bloco mostra "O documento não traz o contexto do gate (contrato 1.0).". Campo listado em gate_context.unavailable_fields aparece como indisponível, nunca como lista vazia.

### Critérios de aceite
- CA-019: Dado o documento da demo Python (exceptions vazio), quando o bloco é exibido, então ele mostra "lista vazia na fonte" e os dois textos fixos.
- CA-020: Dado a variante excecoes, quando o bloco é exibido, então ele lista o item 001 com link para #/rastreabilidade?item= seguido do id do item 001 e o selo de conformidade do item 001.
- CA-021: Dado o documento simulado do M2 (contrato 1.0), quando o relatório é exibido, então os blocos de exceções e de gate por risco mostram "O documento não traz o contexto do gate (contrato 1.0).".
- CA-022: Dado a variante contexto-indisponivel (gate_context.exceptions null e "exceptions" em unavailable_fields), quando o bloco é exibido, então ele mostra "indisponível" e não mostra "lista vazia na fonte".

## RF-004 — Gate por risco

### Descrição
O bloco "Gate por risco" (contrato 1.1) mostra quality_gate.gate_context.risk_gate. Quando é null, mostra o texto fixo "Gate por risco não avaliado nesta execução (só com sdqe ciclo --gate-risco e o bloco risk no sdqe.json).". Quando há avaliação, mostra os níveis declarados (levels), a nota do núcleo (note, copiada) e uma tabela com uma linha por requirements[], na ordem do documento: Requisito, Nível (null: "sem nível declarado"), Exige (required), Atende (met), Falta (missing) e Validação manual (manual_validation). Listas vazias aparecem como "lista vazia na fonte". O relatório não decide se o requisito passa: o que falta e o motivo correspondente vêm do núcleo.

### Critérios de aceite
- CA-023: Dado o documento da demo Python (risk_gate null), quando o bloco é exibido, então ele mostra o texto fixo de não avaliado.
- CA-024: Dado a variante risco (risk_gate com levels ["alto", "baixo"], RF-001 nível alto exigindo mutation_score_min e test_pass, com test_pass atendido e mutation_score_min faltando, validação manual necessaria; RF-002 sem nível; e o motivo do gate correspondente), quando o bloco é exibido, então ele mostra os níveis, a nota copiada e as duas linhas, com "sem nível declarado" em RF-002 e "mutation_score_min" em Falta de RF-001.

## RF-005 — Críticos sem resolução, completude e histórico

### Descrição
O bloco "Críticos sem resolução" lista snapshot.quality.unresolved_critical, na ordem do documento, com Indicador (com link para o relatório do indicador quando ele tem relatório), Execução (run_id) e Itens. O bloco "Completude da execução" mostra snapshot.completeness (complete; listas missing, incomplete e invalid) e snapshot.newer_failed_attempts (indicador e run_id, copiados); complete true aparece como "completa" e false como "incompleta". O bloco "Histórico do gate" tem duas tabelas: as execuções do documento (runs[]: run_id, comando, fim, status da execução e, no contrato 1.1, quality_gate_status; null aparece como "não gravado"; no contrato 1.0 a coluna diz "não disponível no contrato 1.0") e o histórico de motivos críticos do quality_gate (critical_history: execução, fim, itens, situação "Resolvido" ou "Não resolvido" e resolução). O relatório não ordena nem resume esses dados.

### Critérios de aceite
- CA-025: Dado o documento da demo Python, quando o bloco "Críticos sem resolução" é exibido, então ele tem quatro linhas na ordem do documento, e a linha de requirement_coverage tem link para #/rastreabilidade.
- CA-026: Dado o documento da demo Python, quando o bloco "Completude da execução" é exibido, então ele mostra "completa" e "lista vazia na fonte" para as listas e para as tentativas mais novas que falharam.
- CA-027: Dado a variante tentativa-falhou (newer_failed_attempts com uma tentativa do quality_gate), quando o bloco é exibido, então ele mostra o indicador e o run_id copiados.
- CA-028: Dado o documento da demo Python, quando a tabela de execuções é exibida, então ela tem as três execuções do documento, na ordem dele, e a coluna do gate mostra "aprovado", "aprovado" e "reprovado".
- CA-029: Dado o documento simulado do M2 (contrato 1.0), quando a tabela de execuções é exibida, então a coluna do gate mostra "não disponível no contrato 1.0" em todas as linhas.
- CA-030: Dado o documento da demo Python, quando o histórico de motivos críticos é exibido, então ele tem duas linhas com "Não resolvido" e os itens classificacao_pendente e criterio_sem_teste.

## RF-006 — Limitações e alertas relevantes

### Descrição
O bloco "Limitações" mostra quality_gate.limitations com a mensagem do glossário (o mesmo componente dos outros relatórios) e o texto fixo "O documento é uma fotografia: a tendência do gate entre execuções não é calculada pelo painel." Lista vazia mostra "lista vazia na fonte". O bloco "Alertas relevantes" tem links para o Quality Report filtrado por severidade Critical e para a Traceability Matrix filtrada pelos estados que o núcleo usa para critério sem teste; os links só aplicam filtros já existentes.

### Critérios de aceite
- CA-031: Dado o documento da demo Python, quando o relatório é exibido, então "Limitações" mostra "lista vazia na fonte" e o texto fixo da fotografia, e "Alertas relevantes" tem o link #/qualidade?severidade=Critical.

## RF-007 — Navegação, acessibilidade, segurança e compatibilidade

### Descrição
O Overview já tem o botão "Abrir o gate" para #/quality-gate; a sidebar marca a rota. O relatório segue os requisitos transversais do M4: axe-core sem violações nos temas claro e escuro, offline em file:// sem requisição externa, texto do documento sempre literal, largura limitada à janela, capturas de referência e o roteiro @compat no Firefox e no WebKit do CI.

### Critérios de aceite
- CA-032: Dado o documento da demo Python aberto no Overview, quando a pessoa aciona "Abrir o gate", então a rota muda para #/quality-gate, o título é "Quality Gate Report" e a sidebar marca Quality Gate.
- CA-033: Dado o documento simulado do M2, o da demo Python, o da revisão do M1 e as variantes excecoes e risco, quando o relatório é exibido nos temas claro e escuro, então o axe-core não acha violações, inclusive com o painel de evidência aberto.
- CA-034: Dado o contexto do Chromium offline com toda requisição que não é file:// abortada, quando o relatório é exibido com o documento da demo Python, então a lista de requisições externas fica vazia.
- CA-035: Dado a variante xss ("<img src=x onerror=alert(1)>" num item do primeiro motivo do gate e na nota do risk_gate) e o hash #/quality-gate?busca= seguido do mesmo texto codificado, quando o relatório é exibido, então o texto aparece literal, nenhum script é executado e não há erro de console nem violação de CSP.
- CA-036: Dado a variante texto-longo (um item de 2.000 caracteres sem espaços no primeiro motivo do gate), quando o relatório é exibido em 1440 × 900, então a largura da página não passa da largura da janela.
- CA-037: Dado o documento da demo Python e a variante risco, quando o relatório é capturado em 1440 × 900 nos temas claro e escuro, então as capturas batem com as referências do M4.6 com tolerância de 1% dos pixels, no ambiente local e no job visual do CI.
- CA-038: Dado o roteiro @compat, quando ele roda no Firefox e no WebKit do CI, então o relatório abre offline, filtra pelo hash e abre o painel de evidência sem erros.
