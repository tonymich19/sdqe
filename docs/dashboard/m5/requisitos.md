# Geração local e integrada do dashboard (M5) — versão 2

Spec do M5, escrita no alinhamento de 06/12/2026 (diretriz do Tony de 20:52 UTC, seção 7). A versão 2 (depois do M4.6) acrescenta o empacotamento dos arquivos estáticos (RF-009), o caso do documento sem gate e a linha da referência; a proposta e o plano de testes estão em docs/dashboard/m5/proposta.md. Decisões em docs/dashboard/DECISOES.md (D-DASH-03 a D-DASH-08). O "painel" é o dashboard estático do M3 (código em frontend/), que abre por file:// e só lê o documento indicators.v1. O "documento de indicadores" é o arquivo que `sdqe indicadores` grava, por padrão .sdqe/indicadores/indicators.v1.json.

## RF-001 — Comando `sdqe painel`

### Descrição
`sdqe painel` monta o dashboard a partir de um documento de indicadores, sem refazer nenhuma análise. Opções, seguindo as convenções do CLI: `--projeto DIR` (opção global já existente), `--dados ARQ` (documento de indicadores a usar) e `--saida DIR` (pasta do dashboard; padrão .sdqe/painel/). Sem `--dados`, o comando usa o documento padrão do projeto quando ele existe; quando ele não existe, calcula o documento das execuções gravadas em .sdqe/runs com a mesma função de `sdqe indicadores` (lê artefatos já gravados; não executa testes, mutação nem IA) e o grava no caminho padrão. O comando valida o documento contra o schema publicado e contra as regras do contrato e roda a verificação de integridade (`sdqe indicadores --verificar`) contra o projeto. A pasta de saída recebe os arquivos estáticos do painel, que vêm empacotados no pacote Python (o usuário não precisa de Node), e um dados.js gravado com o mesmo escape do build do M3 (<, >, &, U+2028 e U+2029). Os artefatos de .sdqe/runs nunca são alterados. Ao terminar, o comando imprime o caminho absoluto do index.html, a referência do documento (reference.run_id quando houver; senão reference.source), o status do Quality Gate copiado do documento e a origem dos dados (project.data_origin: real, simulado ou não declarada).

### Critérios de aceite
- CA-001: Dada uma cópia de exemplos/demo-estoque-python com `sdqe ciclo --sem-ia` executado, quando `sdqe painel` é executado, então o código de saída é 0, .sdqe/painel/index.html e .sdqe/painel/dados.js existem e a saída tem uma linha com o caminho absoluto do index.html.
- CA-002: Dado o mesmo projeto, quando `sdqe painel --saida X` é executado, então o dashboard é gravado em X e nada é gravado em .sdqe/painel/.
- CA-003: Dado um projeto sem .sdqe/indicadores/indicators.v1.json e com execuções gravadas, quando `sdqe painel` é executado, então o documento é calculado e gravado no caminho padrão, e nenhum comando de análise, teste, mutação ou IA é executado (nenhuma execução nova aparece em .sdqe/runs).
- CA-004: Dado um projeto com execuções gravadas, quando `sdqe painel` é executado, então o sha256 de cada arquivo de .sdqe/runs é igual antes e depois.
- CA-005: Dado uma cópia da demo Python em que o texto de um critério da especificação contém "</script><script>alert(1)</script>" e `sdqe ciclo --sem-ia` foi executado, quando `sdqe painel` é executado, então dados.js não contém "</script>", o objeto lido de dados.js tem o texto literal, e, aberto no navegador, a página não executa script do documento.
- CA-006: Dado um ambiente sem Node instalado no PATH, quando `sdqe painel` é executado num projeto com execuções, então o código de saída é 0.

## RF-002 — O dashboard não muda indicadores nem o Quality Gate

### Descrição
O documento gravado em dados.js é o documento de indicadores, byte a byte igual em conteúdo JSON ao arquivo validado. O comando não recalcula, não reclassifica e não filtra campos. O status do Quality Gate impresso é copiado de indicators.quality_gate.gate.status; quando o documento não traz o gate (gate null), a linha é "Quality Gate: não disponível no documento" e o status no JSON é null. A geração bem-sucedida do dashboard nunca é apresentada como aprovação: a saída diz "Dashboard gerado" e, em linha separada, "Quality Gate: <status>".

### Critérios de aceite
- CA-007: Dado um documento de indicadores D, quando `sdqe painel --dados D` é executado, então o objeto JSON lido de dados.js é igual ao objeto JSON de D.
- CA-008: Dado um projeto cujo Quality Gate está "reprovado", quando `sdqe painel` é executado, então o código de saída é 0, a saída tem "Dashboard gerado" e "Quality Gate: reprovado" em linhas separadas, e o documento não muda.
- CA-026: Dado um documento com indicators.quality_gate.gate null, quando `sdqe painel --dados` é executado com ele, então a saída tem "Quality Gate: não disponível no documento" e nenhuma linha diz aprovado ou reprovado.

## RF-003 — Execuções reprovadas, incompletas e dados parciais

### Descrição
O dashboard é gerado para execuções aprovadas, reprovadas e incompletas sempre que o documento é válido. Indicadores ausentes, inválidos, incompletos, desatualizados ou não aplicáveis seguem para o painel como estão, e o painel os mostra pelos estados aprovados no M3 (N/A com motivo, avisos). Um projeto só com especificação (sem testes nem mutação) também gera o dashboard. Só um documento que não passa no schema, nas regras do contrato ou na verificação de integridade impede a geração.

### Critérios de aceite
- CA-009: Dado um projeto em que só `sdqe analisar --sem-ia` foi executado, quando `sdqe painel` é executado, então o código de saída é 0 e o documento gravado em dados.js tem requirement_coverage com availability "ausente".
- CA-010: Dado um projeto cuja última execução de ciclo está "incompleta", quando `sdqe painel` é executado, então o código de saída é 0 e a saída tem "Quality Gate: incompleto".

## RF-004 — Erros de geração

### Descrição
Erros da geração são do dashboard, não da análise: documento inexistente sem execuções para calcular, documento ilegível, documento fora do schema ou das regras do contrato, violação de integridade, pasta de saída que não pode ser gravada. Em todos, o comando termina com código 2, imprime uma linha por problema no formato de `sdqe indicadores --verificar` (código, evidência, artefato e ponteiro quando houver) e a linha "Dashboard não gerado: <motivo>", e não deixa dashboard parcial na pasta de saída (grava numa pasta temporária ao lado e só a renomeia no fim).

### Critérios de aceite
- CA-011: Dado um projeto sem .sdqe/runs e sem documento de indicadores, quando `sdqe painel` é executado, então o código de saída é 2 e a saída tem "Dashboard não gerado".
- CA-012: Dado um documento em que metric.value tem valor e metric.evidence está vazio, quando `sdqe painel --dados doc.json` é executado, então o código de saída é 2, a saída tem "documento_invalido" e o caminho do campo, e a pasta de saída não é criada.
- CA-013: Dado um documento cuja evidência aponta para um artefato com sha256 diferente, quando `sdqe painel --dados doc.json` é executado, então o código de saída é 2 e a saída tem "hash_divergente".
- CA-014: Dada uma pasta de saída com um dashboard anterior, quando a geração falha por documento inválido, então o dashboard anterior continua intacto.

## RF-005 — Geração integrada ao fluxo

### Descrição
`sdqe ciclo`, `sdqe analisar`, `sdqe mutar` e `sdqe mutar-spec` ganham a opção `--painel`; o sdqe.json aceita o bloco opcional "painel" com "gerar_ao_final" (true ou false, padrão false) e "saida" (padrão .sdqe/painel). Com `--painel` ou "gerar_ao_final": true, ao terminar o comando calcula o documento de indicadores e monta o dashboard chamando a mesma função de `sdqe painel`; sem a opção e sem a configuração, o comportamento dos comandos não muda. O código de saída do comando continua sendo o da execução de qualidade (por exemplo 1 quando o Quality Gate reprova). Falha da geração do dashboard não muda esse código: é impressa em bloco próprio ("Dashboard não gerado: <motivo>") depois do resumo da execução. Execuções reprovadas e incompletas também geram o dashboard.

### Critérios de aceite
- CA-015: Dada uma cópia da demo Python, quando `sdqe ciclo --sem-ia` é executado sem `--painel` e sem bloco "painel" no sdqe.json, então .sdqe/painel/ não existe depois da execução.
- CA-016: Dada a mesma cópia, quando `sdqe ciclo --sem-ia --painel` é executado, então o código de saída é o mesmo de `sdqe ciclo --sem-ia` sem a opção, .sdqe/painel/index.html existe e a saída tem o caminho do index.html.
- CA-017: Dado um sdqe.json com "painel": {"gerar_ao_final": true}, quando `sdqe ciclo --sem-ia` é executado, então o dashboard é gerado como no CA-016.
- CA-018: Dada uma execução de ciclo cujo Quality Gate reprova e cuja pasta de saída do painel não pode ser gravada, quando `sdqe ciclo --sem-ia --painel` é executado, então o código de saída é 1 (o do gate), e a saída tem o resumo do ciclo seguido de "Dashboard não gerado".
- CA-019: Quando `sdqe ciclo --sem-ia --painel` é executado, então a função que monta o dashboard é a mesma chamada por `sdqe painel` (teste de unidade que substitui a função e confere a chamada).

## RF-006 — Funcionamento local e offline

### Descrição
O dashboard gerado abre por file:// num navegador, sem internet, sem servidor, sem serviço externo e sem instalar nada. A geração não faz nenhuma requisição de rede e não publica nem transmite nada: nada é enviado para Pull Request, hospedagem ou serviço de mensagem. O comando roda sem CI/CD e sem repositório git.

### Critérios de aceite
- CA-020: Dado o dashboard gerado, quando ele é aberto no Chromium por file:// com toda requisição de rede bloqueada, então a página carrega o Overview (a tela inicial do M3, que prova estar carregada quando o card do Quality Gate, elemento #gate, está visível com os 6 cards de indicador e o link para #/quality-gate abre o Quality Gate Report), o console não tem erro e nenhuma requisição externa é feita.
- CA-021: Dada uma cópia da demo Python sem pasta .git e sem variáveis de ambiente de CI, quando `sdqe painel` é executado com a rede do processo bloqueada, então o código de saída é 0.

## RF-007 — Uso por pessoas e por ferramentas

### Descrição
O comando serve igualmente a uma pessoa no terminal, a um agente de IA e a um pipeline opcional. Com `--json`, a saída é um único objeto JSON com "dashboard" (caminho absoluto do index.html ou null), "document" (caminho do documento), "reference_run_id", "quality_gate_status", "data_origin", "generated" (true ou false) e "problems" (lista de linhas de problema). Os códigos de saída são estáveis e documentados (0 gerado, 2 não gerado). Esse formato prepara a skill de orquestração futura sem implementá-la.

### Critérios de aceite
- CA-022: Dada uma cópia da demo Python com ciclo executado, quando `sdqe painel --json` é executado, então a saída padrão é um JSON válido com generated true, dashboard igual ao caminho absoluto do index.html e quality_gate_status igual ao status do documento.
- CA-023: Dado um projeto sem execuções, quando `sdqe painel --json` é executado, então o código de saída é 2 e o JSON tem generated false, dashboard null e ao menos uma linha em problems.

## RF-008 — Exposição de informações

### Descrição
O dashboard contém o documento de indicadores inteiro, inclusive textos da especificação, mensagens de erro de testes, trechos de código de mutantes e registros humanos (M4.0). O comando grava só no disco local e imprime, depois do caminho, o aviso "O dashboard contém textos da especificação, do código e dos testes do projeto; revise antes de compartilhar." A documentação de uso (docs/guia.md) descreve o que vai no dashboard e os cuidados de compartilhamento.

### Critérios de aceite
- CA-024: Quando `sdqe painel` termina com código 0, então a saída tem a linha de aviso de compartilhamento depois da linha com o caminho do index.html.
- CA-025: Dado docs/guia.md, quando a seção do dashboard é lida, então ela lista os tipos de conteúdo do dashboard (especificação, mensagens de erro, trechos de código, registros humanos) e diz que a geração não publica nada.

## RF-009 — Arquivos estáticos empacotados

### Descrição
Os arquivos estáticos do painel (index.html, js/, css/, img/ e vendor/, sem dados.js) ficam versionados em src/sdqe/painel/estatico/ e entram no pacote Python como package-data. Eles são a saída do build do frontend (frontend/scripts/build.mjs) e só mudam por `npm run empacotar` em frontend/, que monta o build sem documento e copia o resultado para essa pasta. A pasta tem um manifesto (MANIFESTO.json) com o caminho e o sha256 de cada arquivo. O comando `sdqe painel` confere o manifesto antes de copiar: arquivo faltando ou com sha256 diferente impede a geração (código 2, problema "estatico_divergente"). O job do frontend no CI confere que a pasta versionada é igual a um build novo (`npm run empacotar -- --conferir`).

### Critérios de aceite
- CA-027: Dado o pacote instalado, quando os arquivos de src/sdqe/painel/estatico/ são listados, então há index.html, js/painel.js, css/painel.min.css e o MANIFESTO.json, e não há dados.js.
- CA-028: Dada uma cópia da pasta estática com js/painel.js alterado, quando `sdqe painel` é executado com essa pasta, então o código de saída é 2, a saída tem "estatico_divergente" e "js/painel.js", e a pasta de saída não é criada.
- CA-029: Dado o frontend com as dependências instaladas, quando `npm run empacotar -- --conferir` é executado logo depois de `npm run empacotar`, então o código de saída é 0; e depois de mudar um byte de src/sdqe/painel/estatico/index.html, o código de saída é 1 e a saída cita index.html.

