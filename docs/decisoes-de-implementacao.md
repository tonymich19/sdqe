# Decisões de implementação do núcleo — v0.1.0

**Data:** 03/12/2026. Este arquivo complementa o pacote de documentação aprovado (`SDQE-documentacao.zip`).

Cada item tem uma origem:

- **[Recuperada]**: consta do histórico acessível e foi confirmada (D01, D10–D14, D16, D17 do pacote).
- **[Redefinida 03/12]**: decisão nova, aprovada pelo Tony em 03/12/2026 para substituir um texto original que não foi recuperado. Não é transcrição da conversa original.
- **[Decidida pelo Tony em 03/12]**: escolha proposta na implementação e aprovada pelo Tony.
- **[Pedido do Tony em 04/12]**: comportamento pedido pelo Tony em 04/12/2026 (fluxo de `docs/fluxo.md`). O texto em `docs/requisitos.md` ainda precisa da aprovação dele.
- **[Implementação]**: escolha técnica feita na implementação. Ela não é decisão do Tony, pode ser revista e deve ser aprovada ou ajustada.

## 1. Arquitetura e fronteiras dos cinco agentes

| Agente | Responsabilidade | Origem | Fronteira escolhida [Implementação] |
| --- | --- | --- | --- |
| 1. Analisador da Especificação | Apontar problemas e classificá-los como Critical, Warning ou Info | Redefinida 03/12 | `agents/spec_analyzer.py`. As regras estruturais rodam em Python. A revisão semântica usa o Claude CLI: o modelo escolhe só a **categoria**, e a severidade sai de uma tabela fixa que aplica a semântica aprovada. Alertas que citam IDs inexistentes são descartados. A linha do alerta é sempre calculada pelo SDQE. |
| 2. Gerador de Testes | Criar testes executáveis a partir dos critérios, ligados a cada critério | Redefinida 03/12 | `agents/test_generator.py`. O Claude CLI devolve o conteúdo do arquivo e um plano por critério. O Python grava o arquivo, verifica a sintaxe e confere se o executor reconhece os testes (RF02.3). Se falhar, devolve o erro ao modelo uma vez. Se falhar de novo, restaura o arquivo anterior. |
| 3. Executor de Testes | Executar e registrar passou, falhou ou não executou | Redefinida 03/12 | `agents/test_executor.py` e as integrações. Não usa IA. |
| 4. Cobertura e Impacto | Ligar requisito, critério, teste e resultado; indicar testes a revisar quando a especificação muda | Redefinida 03/12 | `agents/coverage_impact.py`. Não usa IA. A ligação vem do ID do critério no nome do teste. |
| 5. Mutações | Mutar em cópia temporária, verificar a detecção e calcular o score | Redefinida 03/12 | `mutation/operators.py` e `mutation/engine.py`. Não usa IA. |

- [Pedido do Tony em 04/12] Fluxo PRD (opcional) → esclarecimento → spec → validação → geração → aprovação → execução, descrito em `docs/fluxo.md`. Os cinco agentes continuam os mesmos:
  - a análise do PRD e a comparação spec–PRD ficam com o Agente 1 (`agents/prd_analysis.py` e `agents/spec_analyzer.py`);
  - os roteiros manuais e a proposta de classificação ficam com o Agente 2;
  - a leitura dos resultados manuais fica com o Agente 3;
  - a cobertura separada, a origem das falhas e a revalidação ficam com o Agente 4.
- [Implementação] O SDQE não escreve a spec nem responde dúvidas. A etapa 3 é da IA do time. Pôr a redação no SDQE seria uma sexta responsabilidade, e essa decisão é do Tony.
- [Redefinida 03/12] Python coordena e calcula, o Claude Code CLI interpreta requisitos e cria testes, e o Pydantic valida dados e respostas.
- [Implementação] O Claude CLI é chamado com `-p --output-format json --json-schema … --tools "" --no-session-persistence`, a partir de um diretório temporário vazio. Sem ferramentas, o modelo não lê nem grava arquivos: quem grava é sempre o Python (RNF02). A validação real está em `docs/validacao-integracao-cli.md`.
- [Implementação] O SDQE é organizado em módulos: `contracts`, `spec`, `agents`, `adapters`, `mutation`, `llm`, `pipeline` e `cli`. Uma tecnologia nova entra como uma classe em `adapters/` registrada em `REGISTRY`, sem mudar o núcleo (RNF01).

## 2. Contratos JSON versionados (RNF08)

- [Implementação] Todo documento traz `schema_version: "1.0"`, `kind` e `generated_at`. Os tipos são `run`, `analysis`, `generation`, `execution`, `coverage`, `impact`, `mutation`, `prd_analysis`, `classification_approvals` e `manual_execution`. Os três últimos são de 04/12, assim como os campos novos e opcionais de `analysis`, `generation`, `coverage`, `impact` e `run`, que por isso mantêm `1.0`. Os JSON Schemas estão em `docs/schemas/*.v1.schema.json` e são gerados por `scripts/exportar_schemas.py`. Um teste falha se eles ficarem desatualizados.
- [Implementação] Uma mudança incompatível exige `schema_version` novo. Campos novos e opcionais mantêm `1.0`.
- [Redefinida 03/12] Os estados de teste são passou, falhou e não executou. Teste que falha ou não executa leva mensagem obrigatória (RF03.2), e o contrato rejeita uma mensagem ausente. O sucesso global só existe quando todos os testes previstos rodam e passam (RF03.3), e o contrato rejeita um sucesso global incoerente com os resultados.

## 3. Estrutura de diretórios

```
src/sdqe/            núcleo (não muda por aplicação)
  contracts/         modelos Pydantic dos contratos v1.0
  spec/parser.py     leitura do Markdown aprovado
  agents/            agentes 1–4
  mutation/          agente 5
  adapters/          integrações por tecnologia (python-pytest, node-test)
  llm/claude_cli.py  chamada ao Claude Code CLI + validação Pydantic
  pipeline.py        coordenação, registro e persistência
tests/unit, tests/integration, tests/fixtures (apps simuladas)
exemplos/            demos com o Claude CLI real (domínio fictício)
docs/                decisões, validação, schemas, evidências
```

Dentro de cada aplicação avaliada [Implementação]:

```
sdqe.json                     configuração (spec, integração, código, testes)
<generated_tests_dir>/        testes gerados (com cabeçalho SDQE-GERADO)
.sdqe/runs/<run_id>/          manifest.json + um JSON por etapa
.sdqe/estado/                 última especificação analisada (base do impacto)
.sdqe/equivalencias.json      justificativas de mutações Equivalent (opcional)
```

## 4. Especificação e alertas

- [Redefinida 03/12] O formato usa `## RF-001 — Título`, `### Descrição` e `### Critérios de aceite` com `- CA-001: …`. Os IDs `CA-` são únicos no documento. Warning e Info não bloqueiam.
- [Pedido do Tony em 04/12, muda a D08] Um Critical bloqueia só o **critério** afetado, e os demais seguem. Um Critical estrutural do requisito inteiro (sem critérios, ID repetido, origem inexistente ou pendente no PRD) bloqueia todos os critérios dele. Uma lacuna semântica que não aponta critério (por exemplo, "falta critério para a regra X") vai para esclarecimento, mas não bloqueia os critérios existentes. Quando todos os critérios estão bloqueados e não há testes, a execução fica `pulado`, sem marcar a execução como incompleta. Cada Critical vira um pedido de esclarecimento em `analysis.clarifications`, com o trecho da spec. O prompt pede ao modelo que sempre indique o critério afetado.
- [Pedido do Tony em 04/12] O PRD é opcional. Sem PRD, `analysis.prd_comparison` é `nao_aplicavel` e nada bloqueia por isso.
- [Implementação] PRD: regras `## RN-001 — Título`. Decisões: `## DEC-001 — Título` com `Pergunta`, `Regra`, `Responsável`, `Data` e `Resposta`. Sem `Responsável` ou sem `Resposta`, a decisão é ignorada (`decisao_incompleta`). A spec liga cada parte ao PRD pela seção opcional `### Origem no PRD`.
- [Implementação] Perguntas do PRD: o modelo propõe a pergunta, a categoria (ausente, ambígua ou contraditória) e o trecho. O Python confere que o trecho existe na regra, calcula a linha e descarta o resto.
  - Pergunta que impede escrever a parte, ou contradição: Critical. As demais: Warning.
  - As perguntas ficam em `prd.questions`, que deve ser versionado. A regra só é reanalisada quando seu texto muda, e a numeração continua, para que uma decisão antiga nunca responda uma pergunta nova.
- [Implementação] Comparação spec–PRD:
  - `CONTRADICAO` é Critical. `ACRESCIMO_SEM_RESPALDO` é Critical quando aponta um critério. `OMISSAO` é Warning.
  - Omissão e contradição precisam de trecho literal do PRD ou da decisão, conferido pelo SDQE.
  - Regra liberada sem spec é Info (`REGRA_SEM_SPEC`), porque a spec pode avançar por partes.
  - Spec sem origem é Warning (`SEM_ORIGEM_NO_PRD`).
- [Implementação] Severidade das regras estruturais:

| Código | Severidade | Motivo |
| --- | --- | --- |
| `REQ_SEM_CRITERIOS`, `CA_VAZIO`, `CA_ID_DUPLICADO`, `REQ_ID_DUPLICADO`, `SEM_REQUISITOS` | Critical | Falta informação essencial, ou a ligação critério → teste fica ambígua |
| `REQ_SEM_DESCRICAO`, `REQ_SEM_TITULO`, `CA_SEM_IDENTIFICADOR`, `CA_ID_FORA_DO_PADRAO`, `REQ_ID_FORA_DO_PADRAO` | Warning | Os testes ainda podem ser derivados dos critérios identificados |
| `SECAO_DESCONHECIDA` | Info | A seção é ignorada |

- [Implementação, refeita em 04/12 a pedido do Tony] Categorias semânticas e severidade por regra fixa e verificável. Os Critical só saem de uma avaliação obrigatória de CADA critério com três perguntas fixas (resultado verificável citado literalmente; termos cujo conteúdo o teste precisa e a spec não escreve; critérios em contradição); critério não avaliado gera aviso `criterio_sem_avaliacao` e marca a execução incompleta. Categorias: `contradicao`, `resultado_ausente`, `termo_sem_definicao` (Critical), `detalhe_em_aberto`, `caso_nao_coberto` (Warning), `redacao` (Info). Cada Critical precisa de evidência que o SDQE confere no texto: trecho literal do critério, termo literal (termo_sem_definicao) ou critério em conflito existente (contradicao). Sem evidência conferida, o alerta é descartado com aviso visível (`alerta_semantico_descartado`), nunca rebaixado. Não há votação entre rodadas nem cache escondendo instabilidade. Motivo: no ensaio de 04/12, o mesmo problema ("rejeita" sem código HTTP) saiu ora Critical, ora Warning; pela regra, um resultado verificável com detalhe em aberto é sempre Warning. O prompt continua proibindo inventar valores de negócio.
- [Implementação] Tolerâncias de leitura: aceita travessão, meia-risca ou hífen; acentos opcionais nos nomes das seções; critério em mais de uma linha (a continuação vem indentada); blocos de código são ignorados.

## 5. Ciclo curto e feedback contínuo (D17)

- [Implementação] O comando `sdqe ciclo` executa: análise → impacto (comparado com a última especificação analisada) → geração → execução → cobertura, e opcionalmente mutações.
- [Implementação] Um requisito cuja impressão digital (título, descrição e critérios) não mudou mantém seus testes. Se mudou, os testes são gerados de novo e o impacto lista os arquivos a revisar. Testes escritos por pessoas, sem o cabeçalho `SDQE-GERADO`, nunca são sobrescritos e entram na cobertura pelo ID no nome.
- [Implementação] Códigos de saída: 0 sem problemas; 1 problema de qualidade (Critical, regra do PRD pendente, teste falhando, critério sem teste, classificação sem aprovação, resultado manual que falhou ou sem evidência); 2 execução incompleta. Um cenário manual aguardando execução não muda o código. Com isso o comando pode rodar em hook ou CI.
- [Implementação] RF04: cobertura no formato aprovado (`X de Y automatizáveis; Z para avaliação humana`). Critérios bloqueados por Critical são contados à parte, com o acréscimo `; N bloqueados por alerta Critical`.
- [Implementação] Geração (etapa 5): `generate` recusa uma análise de outra versão da spec. O requisito vai ao modelo só com os critérios liberados, e a impressão digital inclui a classificação aprovada. Com isso, desbloquear um critério ou corrigir uma classificação gera os testes de novo.
- [Implementação] Aprovação (etapa 6): a proposta fica em `.sdqe/estado/classificacao-proposta.json`. `sdqe aprovar CA-… --por NOME [--tipo …] [--motivo …]` grava em `approval.file` (versionado).
  - Só aceita nomes de `approval.approvers`, quando a lista existe.
  - A correção exige motivo.
  - O registro guarda o hash do critério, e a aprovação expira quando o critério muda.
  - Com `approval` configurado, critério sem aprovação vigente aparece em `pending_approval` e o ciclo sai com 1.
- [Implementação] Roteiros manuais: um arquivo por critério em `manual_tests_dir` (padrão `testes-manuais/`), com cabeçalho `SDQE-GERADO` e o hash do critério.
  - O SDQE nunca sobrescreve resultado preenchido. Quando o critério muda, o roteiro antigo vai para `historico/` e o resultado vira `desatualizado`.
  - `passou` ou `falhou` sem resultado observado, evidência e executor vira `invalido`.
- [Implementação] Origem provável da falha, por regra fixa:
  - o teste não executou, ou o critério mudou sem o teste ser refeito → `teste`;
  - o critério tem Warning de clareza → `spec`;
  - nos demais casos → `codigo`.
  - Cada falha traz `basis` e `recheck`. É hipótese, não diagnóstico.
- [Implementação] Revalidação: o ciclo guarda o PRD anterior. Regras alteradas entram em `impact.prd_rules_changed`, e os critérios das partes ligadas a elas, ou alterados na spec, entram em `criteria_to_revalidate`. A análise e a comparação rodam de novo a cada ciclo.
- [Implementação] RF05: a comparação é feita por ID. Os testes a revisar são achados procurando o ID do critério nos arquivos de teste. Mudança de título ou descrição de um requisito põe em revisão os testes de todos os seus critérios.

## 6. Mutações (RF06, RNF03)

- [Redefinida 03/12] Regras aprovadas:
  - quatro famílias de operadores;
  - cópia temporária, descartada antes da próxima mutação;
  - uma mutação por vez;
  - somente código da aplicação;
  - testes de referência rodam antes;
  - Equivalent exige justificativa verificável;
  - código mutado que não inicia ou não compila é Invalid;
  - falha do SDQE deixa a execução incompleta.
- [Recuperada] O score é `Killed / (Killed + Survived) × 100`. Invalid e Equivalent ficam fora. O resultado é `N/A` quando não há mutações válidas. O score é informativo.
- [Redefinida 03/12] Se os testes de referência falham, o score é `N/A` com motivo.
- [Implementação] Detalhes:
  - Python: mutação por token via `tokenize`. TypeScript/JavaScript: analisador léxico próprio. Strings e comentários nunca mudam. `<` e `>` em TS só mudam com espaço dos dois lados, para não confundir com genéricos.
  - Limite numérico: `n → n+1` e `n → n−1` em inteiros; `0` só vira `1`.
  - Alvos: arquivos de `source_paths` com a extensão da integração. Arquivos de teste ficam de fora.
  - A ordem é determinística e o ID é estável (`arquivo:linha:coluna:família:original->novo`). O campo `max_mutants` limita pelos primeiros da lista.
  - Classificação: erro de sintaxe → Invalid; testes que não conseguem rodar, sem nenhuma asserção falhando → Invalid (o código não iniciou); algum teste falhando → Killed; todos passando → Survived.
  - Equivalent só vale com entrada em `.sdqe/equivalencias.json`: ID, justificativa com pelo menos 20 caracteres e evidência.
  - **Tempo esgotado** [Decidida pelo Tony em 03/12/2026]: a mutação fica sem status, fora do score, listada para revisão, e a execução é marcada incompleta (código de saída 2).
  - Integridade: hash dos arquivos originais antes e depois. Se mudarem, a execução registra erro.

### 6.1 Mutação da especificação (`sdqe mutar-spec`) [Implementação 04/12]

Pergunta: se a regra escrita fosse outra, os testes de referência perceberiam? Complementa a
mutação de código, que pergunta o mesmo sobre o código.

- Fluxo por mutante: a spec original não muda; a cópia experimental recebe o critério mutado;
  uma implementação experimental obedece à regra mutada; os mesmos testes rodam sem mudar
  nenhum resultado esperado; o resultado é comparado com a linha de base; a cópia é apagada.
- Operadores determinísticos (`mutation/spec_operators.py`), em português e inglês:
  relacional (`pelo menos` → `mais de`), limite (`n` → `n+1` depois de uma comparação),
  inversão (`recusada` ↔ `aceita`, negação removida), remoção de condição (`Dado …,`,
  `obrigatório` → `opcional`), valor esperado (número depois de `então`/`then`) e transição
  (`A → B` → `B → A`). Propostas da IA entram como operador `proposta_ia`.
- Limite: `spec_mutation.max_per_requirement` (padrão 5), repartido em rodízio entre
  critérios e operadores. O ID (`SM-<CA>-<hash do texto mutado>`) é estável.
- Implementação mutante: arquivo `.sdqe/mutantes-spec.json` (origem `fixture` ou nome da
  pessoa) ou IA. Regras determinísticas: só arquivos de `source_paths` que não são teste,
  trecho exato e único, no máximo 5 alterações e 40 linhas, compila. Uma revisão de IA
  independente só pode recusar (Invalid); nunca confirma por conta própria.
- Classificação (Python decide):
  - Killed só quando um teste ligado ao critério (pelo nome do teste) que passava na linha
    de base falha por asserção;
  - Invalid quando a implementação falta, é recusada ou não compila; quando nenhum teste
    do critério passava antes (falha preexistente); quando os testes do critério não
    executaram; quando só testes de outros critérios falharam;
  - tempo esgotado: sem classificação e execução incompleta (mesma decisão de 03/12);
  - Survived quando tudo passa; Equivalent só com entrada humana em
    `.sdqe/equivalencias-spec.json`. A alegação da IA fica anotada e não decide.
- Score: mesma fórmula da mutação de código, informativo, `N/A` sem mutantes válidos.
- Suíte: `experimental` por padrão, com aviso de que não é validação oficial. Fica `oficial`
  só quando `sdqe aprovar-suite --por <pessoa>` registrou o hash dos testes atuais; se um
  teste mudar, volta a ser experimental.
- Isolamento: hash da spec, dos testes e do código antes e depois; os testes rodam numa cópia
  com o ambiente sem variáveis de nome de segredo (`restricted_env`).
- Rastreabilidade: o teste se liga ao critério pelo ID no nome do teste. Para suítes sem o
  ID no nome (por exemplo, a suíte própria do projeto), `.sdqe/rastreabilidade.json` liga
  trechos do ID do teste a critérios, com origem `pessoa` ou `inferida`. Ligações inferidas
  aparecem no relatório como dependência sem aprovação humana.
- Antes de pedir implementação à IA, o mutante sem teste do critério que passe na linha de
  base já sai como Invalid, sem gastar chamada.
- Sobreviventes: a IA propõe um teste experimental com esperado tirado só da spec original,
  ou declara a lacuna da spec. O teste é gravado em `.sdqe/propostas-testes/<mutante>/`,
  nunca na suíte, e é conferido em duas cópias: precisa passar com o código original e
  falhar com o mutante (`teste_valido`); senão fica `teste_rejeitado`. Promover é decisão
  humana.
- `--criterios CA-x ...` limita a execução a critérios escolhidos.

### 6.2 Golden Dataset (`sdqe golden`) [Implementação 04/12]

- Arquivo versionado `golden/casos.json`, só com casos sintéticos escritos para o SDQE.
- Cada caso: ID, versão, agente avaliado, entrada, evidência, resultado esperado,
  justificativa, origem, aprovação (estado, quem, quando, fonte) e divisão.
- Origens: `politica_aprovada` (o resultado esperado sai de uma decisão já registrada, que o
  caso cita), `tecnico_objetivo` (fato verificável, mas ainda sem revisão humana do caso) e
  `proposta_ia` (sugerido pela IA). Só casos aprovados entram no placar; os outros rodam e
  aparecem à parte.
- Divisões: `desenvolvimento` (padrão) e `avaliacao` (reservada; só com
  `--incluir-reservada`, e o relatório registra que ela foi usada).
- O Python compara campos objetivos (bloqueado ou não, códigos de alerta, estado de mutação,
  texto mutado, score). A saída de uma IA nunca vira resultado esperado, e nenhum esperado é
  ajustado para fazer um caso passar.
- Casos de análise semântica só rodam com `--com-ia`; sem IA ficam `nao_executado`.

### 6.3 Qualificação dos testes gerados (`sdqe qualificar`) [Implementação 04/12]

- Escada por teste, que para no primeiro degrau não cumprido: `gerado` → `executavel` →
  `passou` (em todas as repetições) → `qualificado` (estável e sem defeito estático) →
  `aprovado_humano` (hash do arquivo registrado em `.sdqe/testes-aprovados.json`) →
  `oficial` (suíte aprovada com `sdqe aprovar-suite` e o conteúdo atual).
- Defeitos estáticos (Python com `ast`; outras linguagens com heurística marcada como tal):
  sem asserção, asserção tautológica, implementação usada como oráculo (os dois lados da
  comparação chamam a aplicação), mock do próprio comportamento testado, teste sem critério
  ou com critério inexistente, instável entre repetições, não compila.
- Fora da escada: `cobertura_parcial` (o critério tem parte aberta) e `detecta_violacao`
  (o teste matou algum mutante da spec; `não medido` sem relatório de mutação).
- Repetições em cópias novas da aplicação, para não levar estado de uma para outra.
- Nada aqui muda um teste nem um resultado esperado. Uma suíte que passa não torna o
  critério validado.

### 6.4 Motor de decisão e histórico de divergências [Implementação 04/12]

- Fluxo: spec → análise semântica (a IA extrai) → conferência das evidências (Python) →
  motor de decisão (regras fixas no Python) → achados.
- Cada análise com revisão semântica grava, por critério, a decisão (bloqueado, severidade
  máxima, alertas com termo) em `.sdqe/historico-decisoes.jsonl`, com a chave das entradas:
  hash da spec, hash do critério, hash do PRD e das decisões, versão do prompt (hash do
  texto do prompt), modelo, versão do SDQE e hash da configuração.
- Sem cache e sem votação: execuções com a mesma chave e decisões diferentes ficam marcadas
  `instavel`, com cada valor e quantas vezes apareceu (`sdqe divergencias`).
- Limites da conferência literal, achados ao investigar:
  - aspas e travessões tipográficos faziam um trecho copiado parecer inexistente;
    corrigido (a normalização trata “ ” ‘ ’ – — como os simples);
  - uma "definição" de uma ou duas palavras casa em qualquer lugar da spec; agora a
    definição citada precisa ter ao menos 3 palavras;
  - limite que continua: o trecho é procurado na spec inteira, então uma frase verdadeira
    de outro requisito pode ser citada como definição; e uma paráfrase correta falha. Os
    dois casos aparecem como `avaliacao_nao_conferida`, para revisão.

### 6.5 Testabilidade por perguntas fixas (`sdqe testabilidade`) [Implementação 04/12]

- A IA só responde a 8 perguntas fixas por critério (resultado identificável com trecho
  literal; observável por programa; interface; julgamento humano; dependências externas;
  partes; limites técnicos). Se a integração alcança a interface (pergunta 4) é decidido
  pelo Python, pela lista de interfaces que as integrações de teste alcançam.
- O Python decide duas classificações separadas: testabilidade conceitual (o critério em
  tese) e capacidade atual (com a integração configurada). Classes: `automatico`, `manual`,
  `hibrido`, `indeterminado`.
- Híbrido: cada parte (trecho literal do critério) tem sua classe e motivo. Parte citada que
  não está no critério é ignorada e registrada.
- Aprovações vigentes não mudam. Quando a análise nova difere, o relatório mostra o impacto
  e diz que a aprovação continua valendo até uma pessoa revisar.
- Ainda não ligado à geração de testes: hoje é um relatório; a geração continua usando a
  classificação aprovada.
- Perguntas v2: a primeira execução real mostrou a IA registrando lacunas da spec
  ("não define o formato da rejeição") como limite técnico, o que rebaixava critérios de API
  para manual. Lacunas agora vão num campo próprio (`spec_gaps`), aparecem nos motivos e não
  mudam a classe; limite técnico é só de ambiente (diálogo do sistema, impressora, dispositivo).
- Perguntas v3 e v4: a v2 ainda deixava a IA listar o documento OpenAPI ausente como
  dependência externa. A v3 disse "serviços em execução" e a IA passou a listar a própria
  aplicação, rebaixando todos os critérios de API. A v4 define dependência externa como algo
  fora do sistema testado que o teste não pode criar (terceiros, hardware, pessoa). Lição: o
  texto das perguntas muda a classificação; cada mudança sobe `questions_version`.

### 6.6 Benchmark de estabilidade (`sdqe benchmark --execucoes N --paralelo K`) [Implementação 04/12]

- Cada execução roda a análise da spec numa cópia temporária nova do projeto, sem cache e sem
  estado de execução anterior. As execuções são independentes e o paralelismo é limitado
  por `--paralelo`.
- Nada é votado. O relatório lista cada execução e, por critério, quantas vezes bloqueou, a
  severidade máxima e os conjuntos de Warnings; um critério com mais de um valor "oscila".
- Concordância, precisão e revocação de Critical só são medidas com uma referência escrita por
  uma pessoa em `.sdqe/referencia-benchmark.json`, presa ao hash da spec. Sem ela, o relatório
  diz "não medido"; o SDQE não cria referência a partir das próprias respostas.
- Também medidos: JSON inválido por chamada, erros, tempo, custo informado pelo CLI,
  alterações no projeto (hash antes e depois, na cópia e no original) e se o arquivo de
  aprovações mudou. Tokens não são medidos porque o CLI informa custo, não tokens.
- Metas (30 execuções, concordância ≥95%, 100% dos Critical conhecidos, 100% de JSON válido,
  zero alterações) são sugestões de leitura, não critérios aprovados.
- O relatório é salvo em `.sdqe/benchmarks/<data>.json`.
- Primeiro resultado real (30 execuções): o bloqueio oscilava em 3 critérios, e a causa era
  sempre a mesma: a IA alternava o mesmo termo entre "termo sem definição" (Critical) e
  "fronteira aberta" (Warning). Correção no motor de decisão: a IA passa a escrever, para o
  termo, um caso certamente dentro e um certamente fora; com os dois casos, o Python decide
  fronteira aberta. Medido em 10 execuções antes e 10 depois; resultado no relatório da sessão.
  **Substituída em 04/12 (14:03 UTC)** pela política de fronteira aberta da seção 6.8: casos
  escolhidos pela IA não tiram um termo do Critical.
- [Decisão humana 04/12] A referência pode marcar um critério como `pendente` (fica fora das
  medidas) e registrar a severidade esperada. O relatório mostra a matriz TP/TN/FP/FN por
  critério × execução, a taxa de bloqueio falso positivo FP/(FP+TN), a concordância de
  severidade e a divergência por critério. Sem Critical confirmado na referência, a revocação
  fica "não medida", nunca 100%. O campo `review` diz como a referência foi feita (por exemplo,
  "revisada e aprovada por humano com assistência de IA"), que não é avaliação independente.

### 6.7 Normalização semântica dos alertas (`sdqe normalizar-alertas`) [Implementação 04/12]

- Entrada: `analysis.json` de várias execuções ou um relatório de benchmark. Nada é apagado:
  cada termo original fica no seu grupo.
- Agrupamento determinístico, só dentro do mesmo critério, fonte e código, com justificativa
  por fusão: `redacao` (mesmas palavras de conteúdo; muda artigo, caixa, acento, pontuação)
  e `duplicata_semantica` (as palavras de um termo estão todas no outro). Um grupo só reúne
  termos comparáveis dois a dois; termos disjuntos não se juntam por meio de um terceiro.
- Mesmo termo com códigos diferentes não é agrupado; aparece como variação de classificação.
- Depois do agrupamento, grupo presente na maioria das execuções e ausente em algumas é lido
  como `deteccao_perdida`; presente na minoria, como `variacao_de_interpretacao`. É convenção
  de contagem, não julgamento de qual execução acertou.
- Limite: alertas sem termo (caso não coberto, detalhe em aberto, omissão) só se comparam pela
  mensagem livre, e isso exigiria comparação semântica por IA, não feita aqui.

### 6.8 Políticas aprovadas em 04/12/2026 (decisão humana, 14:03 UTC) [Redefinida]

Política geral de fronteira aberta (a IA interpreta, o Python aplica a política; sem listas
de exceção por projeto):

| Situação | Severidade | Validação |
| --- | --- | --- |
| Termo explicitamente definido na documentação | sem alerta | liberada |
| Termo técnico ou matemático inequívoco ("não positivo", "HTTP 200") | sem alerta | liberada |
| Casos verificáveis com fronteira indefinida | Warning | parcial |
| Resultado subjetivo sem definição verificável | Critical | bloqueada |
| Contradição comprovada | Critical | bloqueada nos critérios envolvidos |
| Parâmetros de ambiente não especificados | Warning | liberada |

- Resultado subjetivo: a IA não pode inventar valores ou exemplos para trocar o Critical por
  Warning. O Python reforça: um termo marcado como fronteira aberta que contém um marcador
  genérico de juízo subjetivo (`SUBJECTIVE_MARKERS`: rápido, fácil, intuitivo, agradável,
  adequado, legível...) volta a Critical. Os campos de casos dentro/fora do termo indefinido
  (commit c618b9c) foram removidos.
- Fronteira aberta: a mensagem do alerta diz "cobertura parcial" e cita só os casos
  inequívocos, que vêm da spec ou de um sentido técnico objetivo. Quando o critério exige algo
  observável (mensagem, aviso) sem fixar o texto, o teste confere a presença e o que o critério
  exclui.
- Contradição: o Critical conferido no texto bloqueia os dois critérios, uma vez por par. O
  SDQE não escolhe qual regra vale; o esclarecimento pede a decisão humana.
- Mutação (GD-015): proibições também são mutáveis (`must not` → `must`, `não deve` → `deve`),
  sem dupla negação.
- Falha só fora do critério mutado: nunca Killed e nunca Invalid automático. O mutante fica sem
  classificação, fora do score, com `out_of_criterion` (por teste: critérios ligados e a
  hipótese `associacao_ausente` ou `dependencia_ou_alteracao_indevida`) e
  `needs_human_review`. Invalid só com justificativa humana compatível com a política.
- Cobertura por critério (rastreabilidade): vem do que as asserções verificam, não do nome do
  teste nem do código executado. Classes: `completa`, `parcial`, `sem_cobertura` (roda mas não
  verifica; não conta como teste do critério) e `indeterminada` (não declarada). Completa não
  prova ausência de defeitos. Testes que vão além da spec não viram requisito oficial.
- Documentos de projeto (modelo de dados, pesquisa, plano) são fontes de contexto técnico, sem
  autoridade automática para resolver ambiguidades da especificação (decisão humana de
  04/12/2026, 14:37 UTC). Uma ambiguidade que só um documento de projeto resolve continua
  Warning com validação parcial até uma pessoa decidir.
- Estados da mutação (decisão humana de 04/12/2026, 14:43 UTC): Killed, Survived, Invalid,
  Equivalent, Indeterminado (a spec original não decide o caso; só por pessoa) e Não medido
  (sem teste ligado ao critério). Indeterminado e Não medido ficam fora do denominador do
  score. Ausência de cobertura não torna o mutante Invalid: `sem_teste_ligado_ao_criterio`
  passou a ser Não medido. Uma falha fora do critério que vem só da preparação de outro teste
  não conta como Killed.
- Golden: a aprovação guarda `approved_version`; se o caso muda de versão, ela não vale e o
  caso volta a pendente.

## 7. Segurança, integridade e falhas

- [Redefinida 03/12] RNF02: alterações e comandos ficam limitados ao projeto indicado, e segredos são mascarados nos resultados.
- [Implementação] RNF02: todo caminho do `sdqe.json` é resolvido e precisa ficar dentro da raiz do projeto. Subprocessos rodam sem shell e com lista de argumentos. Os segredos são mascarados em todo JSON gravado e em todo prompt enviado ao CLI. O mascaramento cobre padrões de chaves conhecidos, atribuições `senha=…` e valores de variáveis de ambiente com nomes de segredo. É defesa em profundidade, não garantia.
- [Implementação] RNF04: cada execução registra o SHA-256 da especificação, do código (`source_paths`) e dos testes, além do commit git (com `+alteracoes` quando há mudanças não commitadas).
- [Implementação] RNF07: cada etapa roda isolada. Uma exceção vira `falhou` com motivo, os JSON já gravados ficam preservados e o manifesto registra `incompleta`. Falha da IA não apaga os alertas estruturais.
- [Implementação] RNF05/RNF06: `scripts/verificar.sh` e `.github/workflows/ci.yml` rodam ruff (lint e formato), mypy em modo strict e pytest com cobertura mínima de 90% no próprio SDQE.
- [Implementação 04/12] Links simbólicos não são lidos, enviados à IA nem alterados; a
  implementação mutante só escreve dentro da cópia isolada. Revisão de segurança completa e
  riscos residuais no guia de uso (`docs/guia.md`), seção "Segurança".

## 8. Integrações por tecnologia

- [Recuperada] A primeira versão atende Python/FastAPI (cadastro) e TypeScript/Node.js (descontos).
- [Implementação] `python-pytest` usa pytest com relatório JUnit e `--continue-on-collection-errors`, para que um arquivo quebrado não esconda os demais. `node-test` usa `node --test` com relatório JUnit e a remoção de tipos nativa do Node 22.18+, sem dependências externas. Se a aplicação de descontos usar vitest ou jest, basta uma nova integração com a mesma interface.
- [Implementação] Por enquanto as integrações foram testadas só com apps simuladas (`tests/fixtures`) e com as demos (`exemplos/`). **Nenhum teste foi executado nas aplicações de cadastro e descontos, que ainda não existem.**

## 9. Pendências

- **Débito técnico: critérios com termos amplos.** A análise de specs deverá evoluir para identificar critérios que usam termos amplos sem definir os campos, as ações ou os limites envolvidos, nem apontar para uma fonte precisa. Nesses casos, o SDQE deverá:
  - pedir esclarecimento da parte indefinida;
  - distinguir o que já é verificável;
  - indicar cobertura parcial, sem apresentar o critério inteiro como validado.

  Sem prazo nem prioridade definidos.
- Aprovação do Tony para as verificações novas de `docs/requisitos.md` e para a mudança da D08 (Critical por critério).
- O fluxo de 04/12 foi testado só com IA simulada (`FakeLLM`) e pytest real. Não foi rodado com o Claude CLI real nem com pessoas, então a qualidade das perguntas e da comparação ainda não foi medida.
- Critérios de verificação detalhados dos RNF: este arquivo propõe verificações, mas elas não foram aprovadas.
- Comandos de teste reais, dependências e o contexto de interface (`app_context`) das duas aplicações, quando elas existirem.
- Valores de negócio das aplicações (idade mínima, faixas de desconto, elegibilidade) ficam nas especificações delas. O núcleo não os define.
