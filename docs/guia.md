# Guia de uso do SDQE

> Referência técnica completa: instalação, configuração, comandos, artefatos, políticas e segurança. A apresentação do projeto fica no [README](../README.md).

O SDQE detecta problemas na especificação e na qualidade dos testes em projetos desenvolvidos com SDD (desenvolvimento guiado por especificação). A cada ciclo curto ele:

1. lê a especificação Markdown e emite alertas Critical, Warning e Info;
2. gera testes ligados a cada critério de aceite;
3. executa os testes;
4. mostra cobertura e impacto das mudanças;
5. mede, opcionalmente, a força dos testes com mutações do código e da especificação.

Versão 0.1.2, estabilização para distribuição: estados das etapas coerentes, métricas de IA separadas, diagnóstico sem duplicação, cobertura "não medida" quando nada rodou, build identificado no ZIP e investigação dos embutidos do Claude CLI (`docs/mudancas-0.1.2.md`). Não é uma certificação para produção. Leia "Limitações" e "Segurança" antes de usar. **O uso em projetos corporativos reais depende da validação de segurança pendente (ver "Segurança") e da autorização da sua organização.**

## Pré-requisitos

- Python 3.11 ou mais novo.
- Claude Code CLI **2.1.336** (a versão validada para isolamento), instalado e autenticado, para as etapas com IA. O login padrão é o OAuth da sua conta (`claude auth login`); chave de API não é exigida. Confira com `sdqe diagnosticar`. Sem o CLI, use `--sem-ia`: só a análise estrutural, a execução e a cobertura.
- Para projetos TypeScript com `node-test`: Node.js 22.18 ou mais novo. Para outras linguagens: o executor de testes do projeto, que precisa gravar JUnit XML.
- Linux ou macOS. Windows não foi testado.

## Instalação

A partir do pacote ZIP (`sdqe-0.1.2.zip`), confira o SHA-256 e extraia numa pasta nova:

```bash
sha256sum -c sdqe-0.1.2.zip.sha256    # deve dizer OK
unzip sdqe-0.1.2.zip && cd sdqe-0.1.2
bash scripts/instalar.sh              # cria .venv e instala o sdqe nela
. .venv/bin/activate                  # em todo terminal novo, nesta pasta
sdqe --version                        # sdqe 0.1.2 (build v0.1.2 <commit> <data>)
sdqe diagnosticar                     # isolamento da IA, só com dado sintético
```

De um checkout git, os mesmos comandos a partir de `bash scripts/instalar.sh`; o build mostra `git <commit>`.

O script só cria `.venv` dentro da pasta; nada é instalado fora dele, e rodá-lo de novo refaz a instalação no mesmo lugar. O ZIP traz o arquivo `src/sdqe/BUILD` (versão, commit e data), então `sdqe --version` identifica o build sem `.git`. O script mostra também a versão do Claude CLI e se ele está autenticado (só `loggedIn` e o método; nunca tokens, e-mail ou organização). Para gerar o ZIP a partir de um commit: `bash scripts/empacotar.sh [pasta]` (grava o `.zip` e o `.zip.sha256`).

### Atualizar da 0.1.0 ou da 0.1.1

```bash
cd <repositório do sdqe> && git pull           # ou extraia o ZIP novo por cima de uma pasta limpa
bash scripts/instalar.sh                        # recria a instalação na .venv
. .venv/bin/activate
sdqe --version && sdqe diagnosticar
```

Mudanças da 0.1.2 que afetam quem já usa: as etapas no manifest podem ficar `bloqueado` (impedida antes de executar, por exemplo pela versão do CLI) ou `nao_aplicavel` (impacto no primeiro ciclo); geração toda rejeitada fica `falhou` ou `bloqueado` e a execução sem nenhum teste fica `falhou` (código 2); sem testes executados a cobertura é "não medida" (`measured: false`, critérios `nao_medido`); o bloco `llm` do manifest troca `calls` por `requests`, `preventive_blocks`, `attempts`, `sessions_opened`, `probes`, `calls_made` e `failures`; `sdqe diagnosticar` sai com 1 (não 2) para versão do CLI não validada; a cobertura ganha a origem `qualificada`; `--exigir-oficial` sai com 1 quando a cobertura não foi medida. Mudanças da 0.1.1: a linha de cobertura diz a origem dos testes ("por testes experimentais", "aprovados por pessoa" ou "oficiais"); `sdqe analisar` não mostra mais cobertura sem execução; o manifest ganhou `llm`, `ai_isolation`, `test_isolation` e `sdqe_build`, e a etapa `analysis` pode ficar `parcial`; as etapas com IA param se o isolamento não for confirmado ou se o Claude CLI não for uma versão validada. Os demais comandos, formatos e códigos de saída continuam os mesmos. Para desenvolver o próprio SDQE, use `bash scripts/instalar.sh --dev` e depois `bash scripts/verificar.sh` (ruff, mypy strict, pytest e cobertura mínima de 90%).

### Claude CLI

Cada chamada à IA abre uma sessão isolada do `claude -p`: sem ferramentas, sem servidores MCP (`--strict-mcp-config`, `--disallowed-tools "mcp__*"`), sem configurações de usuário ou projeto (`--setting-sources ""`), sem skills, sem memória automática e sem conectores do claude.ai, com prompt de sistema próprio do SDQE, num diretório temporário vazio e com um ambiente mínimo (só `PATH`, `HOME`, locale, proxy e certificados; variáveis do host, como as de uma sessão do Claude Code, não passam).

Antes do prompt real, a mesma sessão recebe uma **sonda sintética**. O SDQE confere o evento `init` e o log de depuração da sessão (apagado em seguida) e só envia o texto do projeto se nada aparecer: conexão MCP, conector do claude.ai, hook, skill, plugin não embutido, memória ou advisor. Depois da resposta, confere de novo; se algo aparecer, a resposta é descartada. A sonda roda em toda chamada, sem cache de aprovação.

Se o isolamento falhar ou ficar inconclusivo, se a política da organização impuser servidores MCP (o CLI recusa `--strict-mcp-config`) ou se a versão do CLI não estiver validada, **as chamadas à IA param** e a execução fica `incompleta`, com o motivo e a sugestão `sdqe diagnosticar`. O SDQE não tenta contornar a política da organização. As etapas sem IA (estrutura da spec, execução, cobertura) continuam.

Isso reduz riscos, mas **não é garantia absoluta**: o resultado depende do que a versão do CLI escreve no log e no `init`. Detalhes, evidências e pendências em `docs/validacao-isolamento-cli.md`.

Configuração opcional no `sdqe.json`:

```json
"llm": {"model": "sonnet", "timeout_s": 900, "executable": "claude", "env_extra": ["ANTHROPIC_BASE_URL"]}
```

- `model`: sem ele, vale o padrão da conta; o modelo **efetivo** de cada chamada fica registrado no manifest e no histórico. `sdqe iniciar` grava `"opus"`. O modelo muda a qualidade: no benchmark de 30 execuções da 0.1.1, a concordância de severidade foi 86,5% com Opus e 68,3% com Sonnet (`docs/evidencias/benchmark-0.1.1.md`). Fixe o modelo para comparar execuções.
- `env_extra`: só nomes de variáveis de autenticação ou rede aceitos pelo isolamento (por exemplo `ANTHROPIC_BASE_URL`, `CLAUDE_CODE_USE_BEDROCK`); variáveis que religariam MCP, memória ou outro diretório de configuração são recusadas.

Cada chamada tem custo na sua conta do Claude. O console e o manifest mostram tokens e o custo **estimado** pelo CLI a preço de tabela (com assinatura OAuth não é cobrança). O benchmark (`sdqe benchmark`) faz uma chamada por execução. A linha `IA:` separa:

| Métrica | O que conta |
| --- | --- |
| solicitações | pedidos de IA feitos pelas etapas (um por análise, requisito gerado etc.) |
| bloqueios preventivos | pedidos parados antes de abrir sessão do CLI (versão não validada, política, configuração, bloqueio anterior) |
| tentativas | execuções reais do CLI, contando novas tentativas |
| sessões abertas | sessões do CLI iniciadas |
| sondas | sondas sintéticas enviadas |
| chamadas com dados do projeto | prompts do projeto enviados ao modelo |
| falhas | tentativas reais que não terminaram com resposta válida |

Bloqueio preventivo não conta como sessão, chamada nem falha.

## Quickstart (5 minutos)

Use a demonstração em Python, num domínio fictício de estoque. Copie a pasta para um diretório novo, para não alterar o repositório:

```bash
. .venv/bin/activate              # em todo terminal novo, na pasta do sdqe (ZIP extraído ou repositório)
DEMO="$(mktemp -d "$HOME/sdqe-demo.XXXX")"
cp -r exemplos/demo-estoque-python/. "$DEMO"/
cd "$DEMO"
pip install pytest                # a demo usa pytest no mesmo Python do sdqe (a .venv ativa)

sdqe ciclo --sem-ia               # sem IA: estrutura, execução dos testes e cobertura
sdqe analisar                     # com IA: alertas semânticos da spec
```

Saída esperada do `sdqe ciclo --sem-ia`: "Execução: 5/5 passaram", "5 de 6 automatizáveis completamente cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial)" e o CA-005 sem teste. Saída esperada do `sdqe analisar` (com IA): o critério CA-005 ("prazo razoável") fica bloqueado por um Critical, com o pedido de esclarecimento, e os outros critérios seguem; "Cobertura: não medida", porque `analisar` não roda testes; no fim, as linhas `IA:` e `Isolamento da IA`. Os dois comandos terminam com código 1, porque há um problema de qualidade (critério sem teste, bloqueado ou com classificação aguardando aprovação); isso é o esperado na demo. A demo fixa `"llm": {"model": "opus"}` no `sdqe.json`; troque ou remova para usar outro modelo.

Para ver a geração de testes (o recurso central), apague os testes já gerados e rode o ciclo com IA:

```bash
rm -rf tests/sdqe && sdqe ciclo   # gera, executa e propõe a classificação de cada critério
```

Saída esperada: "Testes RF-001: gerado tests/sdqe/test_sdqe_rf_001.py", o mesmo para RF-002, "Sem testes por alerta Critical: RF-003", uma proposta de classificação com motivo para cada critério, "Execução: 5/5 passaram" e a linha `IA:` com 3 chamadas com dados do projeto. Os testes gerados são **experimentais** até uma pessoa revisar. Para medir a qualidade deles: `sdqe qualificar` (estabilidade e defeitos estáticos; a cobertura passa a dizer "qualificados pelo SDQE", que **não** é aprovação), `sdqe mutar` e `sdqe mutar-spec`.

Para levar a cobertura de experimental a oficial, uma pessoa revisa os testes e registra a decisão (o SDQE nunca aprova sozinho):

```bash
sdqe aprovar CA-001 CA-002 CA-003 CA-004 CA-006 --por "Seu nome"   # classificação automático/manual
sdqe aprovar-testes tests/sdqe/*.py --por "Seu nome"                 # testes revisados
sdqe aprovar-suite --por "Seu nome"                                  # suíte oficial
sdqe ciclo --exigir-oficial                                          # 1 se algum critério não tiver teste oficial
```

A demo não define `executable`: os testes rodam com o `python3` do `PATH` (a `.venv` ativa).

Para começar um projeto seu, na raiz da aplicação:

```bash
sdqe iniciar --integracao python-pytest     # ou node-test, ou comando (qualquer linguagem)
```

Isso cria um `sdqe.json`. Ajuste os caminhos (veja "Configuração") e escreva a spec.

## Especificação mínima

```markdown
# Minha aplicação

## RF-001 — Reserva limitada ao estoque

### Descrição
Uma reserva só pode ser feita se houver estoque suficiente.

### Critérios de aceite
- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.
- CA-002: Ao reservar 5 unidades de um item com 5 em estoque, a reserva deve ser aceita.
```

Requisitos `RF-NNN` ou `RNF-NNN`; critérios `CA-NNN`, únicos no arquivo. O formato completo está em `docs/fluxo.md`.

## Configuração

```json
{
  "schema_version": "1.0",
  "spec": "spec/requisitos.md",
  "adapter": "python-pytest",
  "source_paths": ["app"],
  "generated_tests_dir": "tests/sdqe",
  "test_paths": ["tests"],
  "app_context": "spec/contexto.md",
  "executable": ".venv/bin/python",
  "mutation": {"timeout_s": 120, "max_mutants": 200}
}
```

- Todo caminho é relativo à raiz do projeto e precisa ficar dentro dela.
- `app_context` diz *como* chamar o código (módulos, funções, rotas). *O que* esperar vem sempre dos critérios.
- `executable` aponta o Python (ou Node) que tem as dependências da aplicação.
- `test_paths` define o que roda na execução e nas mutações. Sem ele, vale `generated_tests_dir`.
- `data_origin` (opcional, 0.1.3): `real` ou `simulado`. Vai para o manifest e para os indicadores. Ausente, fica `nao_declarada`; o SDQE nunca presume `real`. As demos declaram `simulado`.

### Qualquer outra linguagem: integração `comando`

Para Kotlin, Java, Dart, C#, Go ou qualquer executor que grave **JUnit XML**, use `"adapter": "comando"`:

```json
{
  "schema_version": "1.0",
  "spec": "spec/requisitos.md",
  "adapter": "comando",
  "source_paths": ["src/main/kotlin/minha/feature"],
  "generated_tests_dir": "src/test/kotlin/sdqe",
  "app_context": "spec/contexto.md",
  "timeout_s": 900,
  "command": {
    "language": "Kotlin (JUnit 5 + kotlin.test)",
    "run": ["./gradlew", "test", "--rerun", "--tests", "sdqe.*"],
    "junit_reports": ["build/test-results/test/*.xml"],
    "source_suffixes": [".kt"],
    "test_file": "Sdqe{Id}Test.kt",
    "example_test": "src/test/kotlin/minha/feature/AlgumTesteExistenteTest.kt",
    "mutation": "familia-c"
  },
  "mutation": {"timeout_s": 600, "max_mutants": 20}
}
```

- `run`: o comando de teste. `{tests}` vira os caminhos de teste.
- `junit_reports`: onde o executor grava o JUnit XML. Só contam relatórios gravados durante a execução.
- `test_file`: `{id}` vira `rf001`, `{Id}` vira `Rf001` e `{ID}` vira `RF-001`.
- `example_test`: um teste existente; o gerador copia o estilo, nunca os valores esperados.
- `mutation`: `familia-c` (Kotlin, Java, Dart, Go, C#, TS), `python` ou `nenhuma`.

Blocos opcionais: `prd` (PRD e decisões), `approval` (arquivo de aprovações e aprovadores), `manual_tests_dir`, `manual_settings` (configuração registrada para testes manuais) e `spec_mutation` (com `traceability`, o arquivo que liga testes sem o ID no nome aos critérios, padrão `.sdqe/rastreabilidade.json`, com a cobertura de cada ligação: `completa`, `parcial`, `sem_cobertura` ou `indeterminada`).

## Comandos

Todos aceitam `--projeto <pasta>` antes do comando (padrão: pasta atual). Lista completa com `sdqe -h` e `sdqe <comando> -h`.

| Comando | O que faz |
| --- | --- |
| `sdqe iniciar --integracao X` | cria o `sdqe.json` |
| `sdqe prd` | com PRD: perguntas antes da spec, com trecho e linha |
| `sdqe analisar [--sem-ia]` | alertas da spec e critérios bloqueados |
| `sdqe ciclo [--sem-ia] [--mutacao] [--exigir-oficial]` | spec, alertas, impacto, testes, execução e cobertura |
| `sdqe impacto spec-antiga.md` | critérios afetados por uma mudança na spec |
| `sdqe aprovar CA-001 --por "Nome"` | aprova a classificação proposta (automático ou manual) |
| `sdqe testabilidade` | perguntas fixas sobre como testar cada critério |
| `sdqe mutar` | mutação do código e Mutation Score |
| `sdqe mutar-spec [--sem-ia] [--criterios ...]` | mutação da especificação |
| `sdqe aprovar-testes arquivos... --por "Nome"` | registra que uma pessoa revisou estes arquivos de teste |
| `sdqe aprovar-suite --por "Nome"` | registra a suíte experimental como oficial |
| `sdqe diagnosticar [--avisar] [--guardar-log ARQ]` | confere o isolamento do Claude CLI com uma sonda sintética, sem dados do projeto |
| `sdqe qualificar --repeticoes N` | qualifica os testes gerados |
| `sdqe golden [--com-ia] [--incluir-reservada]` | roda o Golden Dataset |
| `sdqe benchmark --execucoes N --paralelo K` | estabilidade da análise em N execuções independentes |
| `sdqe normalizar-alertas arquivos...` | agrupa termos equivalentes entre execuções |
| `sdqe divergencias` | histórico de divergências do motor de decisão |
| `sdqe revisar-falha CA-001 --origem codigo\|teste\|spec --por "Nome" --motivo "..."` | registra a origem de uma falha confirmada por pessoa; vale enquanto critério, teste e código não mudarem |
| `sdqe rastrear TESTE --criterio CA-001 --cobertura completa\|parcial\|sem_cobertura --por "Nome"` | registra o que as asserções do teste verificam, com os hashes do teste e dos critérios; vale enquanto eles não mudarem |
| `sdqe indicadores [--saida ARQ]` | gera o documento `indicators.v1` (`.sdqe/indicadores/indicators.v1.json`) a partir das execuções gravadas |
| `sdqe painel [--dados ARQ] [--saida DIR] [--json]` | monta o dashboard local a partir do documento de indicadores (seção "Dashboard local") |
| `sdqe indicadores --verificar ARQ` | confere schema, regras do contrato e integridade das evidências de um documento já gravado (0 ok, 1 violação, 2 documento inválido) |

O código de saída sai do Quality Gate, gravado também no bloco `quality_gate` do `manifest.json` (código, status, perfil e motivos, cada um com `code`, `artifact` e `items`). Códigos de saída: 0 sem problemas; 1 problema de qualidade (Critical, teste falhando, critério sem teste, classificação sem aprovação, resultado manual sem evidência e, com `--exigir-oficial`, critério sem teste oficial ou cobertura não medida); 2 execução incompleta (alguma etapa `falhou`, `parcial` ou `bloqueado`, inclusive IA interrompida por isolamento ou versão do CLI, geração toda rejeitada e execução sem nenhum teste). `sdqe diagnosticar`: 0 isolada, 1 violada, inconclusiva ou bloqueada (inclui versão do CLI não validada), 2 CLI ausente ou sem login;

Estados das etapas no `manifest.json`: `ok` (concluída), `falhou` (tentou e não conseguiu), `parcial` (concluída com parte falha), `bloqueado` (impedida antes de executar: isolamento, versão do CLI ou etapa anterior), `pulado` (desligada pelo comando, por exemplo `--sem-ia`) e `nao_aplicavel` (não se aplica, por exemplo o impacto no primeiro ciclo). A execução fica `incompleta` se alguma etapa estiver `falhou`, `parcial` ou `bloqueado`.

Origem da cobertura: **não medida** (nenhum teste executado), **experimental** (gerado, sem revisão), **qualificada** (passou em `sdqe qualificar` com o conteúdo atual; decisão automática, não é aprovação), **aprovado por pessoa** (`sdqe aprovar-testes`) e **oficial** (`sdqe aprovar-suite`). Só **oficial** passa no gate `--exigir-oficial`. com `--avisar` sempre 0 (só informa; os outros comandos continuam sem enviar dados enquanto o isolamento falhar).

## Novidades da 0.2.0 (branch da iniciativa)

- **Obrigações:** cada critério é dividido em comportamentos verificáveis. Um termo vago numa
  parte bloqueia só essa parte; o resto recebe testes e a cobertura do critério fica parcial.
- **Tipo do documento e fontes:** `"document_type"` (por exemplo `functional_spec`,
  `process_checklist`) e `"sources"` no `sdqe.json`. Só uma fonte com autoridade
  `esclarece` pode definir um termo, e o trecho é conferido. Fonte `contexto` só aponta
  conflito; código (`implementation`) nunca define o resultado esperado.
- **Perguntas e decisões:** `analysis.json` traz perguntas agrupadas por causa. A resposta de
  uma pessoa fica registrada com
  `sdqe decidir QS-001 --versao <v> --obrigacao OB-...=liberado --por "Nome" [--nota "..."]`
  e é reaproveitada enquanto o texto, as fontes, o modelo e as regras não mudarem.
- **Revisor:** decisões sensíveis passam por uma segunda análise isolada (`llm.revisao`,
  teto de 20 chamadas). Concordância não é aprovação; divergência vira pergunta.
- **Não aplicável:** só quando a própria spec marca o critério, com motivo; ele sai do
  denominador da cobertura.
- **Instrução no documento:** frases que tentam instruir a IA viram o aviso
  `INSTRUCAO_NO_DOCUMENTO` e não mudam nenhuma decisão.
- **Golden v2:** `sdqe golden --arquivo golden/semantica-v2.json --com-ia [--executavel X]`.
  A divisão reservada só roda com `--incluir-reservada`; só casos aprovados por pessoa contam
  no placar.

## Artefatos

Cada execução grava em `.sdqe/runs/<id>/` um `manifest.json` (hashes da spec, do código e dos testes, commit, estado `completa` ou `incompleta`, build do SDQE, chamadas à IA com modelo efetivo, tokens e custo estimado por etapa, veredito de isolamento da IA com versão do CLI, flags e nomes das variáveis repassadas) e um JSON por etapa (`analysis.json`, `execution.json`, `coverage.json`, `spec_mutation.json`...). Os schemas estão em `docs/schemas/`. Na 0.1.3, `manifest.json` e `mutation.json` passaram a `schema_version` `1.1`; a 0.1.2 não lê esses arquivos (veja `docs/compatibilidade.md`). O ciclo grava também `registros_humanos.json` (revisões de falha com a validade de cada uma e a rastreabilidade como estava na execução). Benchmarks ficam em `.sdqe/benchmarks/`. Propostas de testes experimentais ficam em `.sdqe/propostas-testes/` e nunca entram sozinhas na suíte.

## Severidades

| Severidade | Significado | Efeito |
| --- | --- | --- |
| Critical | o critério não pode ser testado como está: resultado ausente, termo sem definição verificável, juízo subjetivo, contradição comprovada | bloqueia **só a validação** dos critérios afetados e gera um pedido de esclarecimento; nunca bloqueia o desenvolvimento |
| Warning | testável, com uma lacuna: fronteira aberta (cobertura parcial), sinal de rejeição não fixado, parâmetro de ambiente não especificado | o critério segue; a lacuna fica registrada |
| Info | sugestão de redação ou observação | nenhum |

Política de fronteira aberta:

| Situação | Severidade | Validação |
| --- | --- | --- |
| Termo explicitamente definido na documentação | sem alerta | liberada |
| Termo técnico ou matemático inequívoco | sem alerta | liberada |
| Casos verificáveis com fronteira indefinida | Warning | parcial |
| Resultado subjetivo sem definição verificável | Critical | bloqueada |
| Contradição comprovada | Critical | bloqueada nos critérios envolvidos |
| Parâmetros de ambiente não especificados | Warning | liberada |

A IA interpreta; o Python aplica a política. Um Critical semântico só vale com o trecho conferido literalmente no texto. A IA não inventa valores nem exemplos para trocar um Critical por Warning, e não escolhe qual de duas regras contraditórias vale.

## Mutation Score

`Mutation Score = Killed / (Killed + Survived) × 100`, ou N/A sem mutantes válidos.

| Estado | Quando | Entra no score? |
| --- | --- | --- |
| **Killed** | um teste ligado ao critério mutado falhou com a implementação mutante | sim |
| **Survived** | os testes ligados ao critério passaram; eles não percebem a mudança | sim |
| **Invalid** | o mutante não serve para medir: não compila, não representa a regra mutada, contradiz outro critério ou esbarra em falha preexistente | não |
| **Equivalent** | o comportamento não muda; só com justificativa registrada por uma pessoa, nunca só pela IA | não |
| **Indeterminado** | a spec original não decide o caso (por exemplo, um contrato de retorno não definido); só por decisão humana | não |
| **Não medido** | nenhum teste está ligado ao critério; falta cobertura, o mutante não é inválido | não |
| **Sem classificação** | tempo esgotado, ou falha só em testes de outros critérios; pede revisão humana, com o diagnóstico de cada teste | não |

Não há meta mínima de score. Um score alto não prova ausência de defeitos, e a cobertura `completa` de um critério também não.

## Revisão e aprovação humana

- Testes gerados e propostas experimentais **não** viram oficiais sozinhos. A cobertura diz de onde vem: testes experimentais, aprovados por pessoa (`sdqe aprovar-testes`) ou oficiais (`sdqe aprovar-suite`). As aprovações ficam presas ao hash dos arquivos; se um teste mudar, ele volta a experimental. Em CI, `sdqe ciclo --exigir-oficial` falha enquanto houver critério sem teste oficial.
- Sem o bloco `approval` no `sdqe.json`, a classificação automático/manual não passa por pessoa e o SDQE avisa. `sdqe iniciar` e as demos já trazem o bloco.
- A classificação de cada critério (automático ou manual) é proposta pelo SDQE e aprovada com `sdqe aprovar`, presa ao hash do critério.
- Esclarecimentos de Critical são perguntas para a pessoa responsável pela spec. O SDQE nunca altera a spec nem os resultados esperados dos testes oficiais.
- No Golden Dataset, a aprovação de um caso guarda a versão aprovada; um caso alterado volta a pendente.
- **Human Override (contestar um Critical):** `sdqe decidir QS-… --versao <v> --obrigacao OB-…=liberado --por "Nome" --justificativa "…"`.
  A justificativa é obrigatória para liberar. Num terminal, o comando pede o ID da pergunta como
  confirmação; fora de um terminal, a decisão fica "não confirmada" e não muda nada até
  `sdqe decidir --confirmar DH-…` num terminal. **Limitação:** isso registra o canal do ato e não
  autentica a pessoa; um agente ou script pode operar um pseudoterminal, e `--por` é texto
  declarado. Agentes não devem rodar `decidir` nem `--confirmar` (Constituição, Art. V).
  A liberação é uma exceção: a severidade original continua, o critério não conta como cobertura
  e o gate sai "aprovado com exceções" (código 0) no perfil padrão e "reprovado" com
  `--exigir-oficial`. `sdqe excecoes` lista o histórico (ativa, não confirmada, expirada,
  revogada, substituída). Qualquer mudança na spec (fora espaços em branco), nas fontes, na
  configuração ou no modelo faz a exceção expirar. Spec e decisões em `docs/human-override/`.

## Integração com SDD

O SDQE roda ao lado do SDD, nunca na frente dele:

1. O SDD produz ou muda a spec e o código.
2. `sdqe ciclo` lê a spec, aponta os critérios bloqueados e roda os testes dos critérios liberados.
3. Critical vira pergunta para a pessoa responsável; o desenvolvimento continua nos outros critérios.
4. Quando a spec muda, `sdqe impacto` mostra os critérios afetados e o próximo ciclo reavalia.
5. Antes de uma entrega, `sdqe mutar-spec` e `sdqe mutar` medem se os testes percebem mudanças de regra.

## Limitações conhecidas

- A análise semântica varia entre execuções. Em 30 execuções independentes sobre uma spec real de 18 critérios, a concordância de bloqueio com a referência humana ficou acima de 95%, mas severidades e conjuntos de Warnings ainda oscilam em vários critérios. Rode `sdqe benchmark` na sua spec antes de confiar nos resultados.
- A revocação de Critical só foi medida em casos controlados (Golden), não numa spec real com Critical confirmado.
- Testes de interface: o SDQE classifica critérios de UI, mas não tem adaptador de interface; eles ficam para teste manual.
- Integrações testadas: pytest, `node --test`, Jest pela integração `comando` e Gradle. Outras dependem do JUnit XML do executor.
- A mutação da spec depende da IA para propor implementações mutantes; um mutante pode ser Invalid por implementação ruim.
- A análise de Warnings e Infos oscila entre execuções (P-15 da avaliação). O SDQE não usa votação nem cache para esconder isso; o histórico (`sdqe divergencias`) e o modelo efetivo registrado ajudam a correlacionar.
- O isolamento da IA foi validado só no Claude CLI 2.1.336, em Linux, com configurações sintéticas. Conectores reais do claude.ai, OAuth pessoal e corporativo em Windows e macOS e políticas reais de organização ainda não foram validados (ver `docs/validacao-isolamento-cli.md`). Outras versões do CLI são recusadas até nova validação.

## Dashboard local (`sdqe painel`)

O dashboard é uma Central de Investigação de Qualidade: parte dos indicadores do Overview e leva aos
relatórios detalhados (Quality Report, Traceability Matrix, Test Execution, Specification Mutation,
Change Impact e Quality Gate) e às evidências (roadmap em `docs/dashboard/ROADMAP.md`). Ele só lê o
documento de `sdqe indicadores` (`.sdqe/indicadores/indicators.v1.json`) e não recalcula nada.

```bash
sdqe painel                      # usa o documento do projeto; sem ele, ou se há execução mais nova, calcula das execuções gravadas
sdqe painel --dados doc.json     # um documento específico
sdqe painel --saida pasta/       # padrão: .sdqe/painel/
sdqe painel --json               # um objeto JSON (dashboard, document, quality_gate_status, generated, problems)
sdqe ciclo --sem-ia --painel     # gera o dashboard ao fim (também em analisar, mutar e mutar-spec)
```

Abra o `index.html` impresso direto no navegador: funciona por `file://`, sem servidor, sem internet e
sem Node. `sdqe painel` não executa análise, testes, mutação nem IA; só lê `.sdqe/runs` e nunca muda
esses arquivos. O documento é validado (schema, regras do contrato e integridade das evidências, como
`sdqe indicadores --verificar`) e os arquivos do painel são conferidos contra o manifesto do pacote
antes da gravação; a pasta de saída só é trocada no fim, então uma falha deixa o dashboard anterior
intacto. Códigos de saída de `sdqe painel`: 0 gerado, 2 não gerado. Com `--painel`, o código continua
sendo o do comando de qualidade (por exemplo 1 com o Quality Gate reprovado); a falha da geração
aparece em bloco próprio ("Dashboard não gerado: …"). Execuções reprovadas e incompletas também geram
o dashboard. "Dashboard gerado" não é aprovação: o status do Quality Gate vem na linha seguinte,
copiado do documento.

Para gerar sempre ao fim dos comandos do fluxo, use no `sdqe.json`:
`"painel": {"gerar_ao_final": true, "saida": ".sdqe/painel"}`. Como qualquer mudança no `sdqe.json`,
o bloco entra no `config_sha256`: execuções anteriores passam a aparecer como desatualizadas até o
próximo ciclo.

O que vai dentro do dashboard: o documento de indicadores inteiro. A partir do contrato 1.1 (M4.0)
ele inclui textos da especificação (critérios, alertas, sugestões), mensagens de erro dos testes,
trechos de código dos mutantes e registros humanos (autor, data, justificativa). A geração só
grava no disco local e não publica nem envia nada: nada vai para Pull Request, hospedagem ou serviço
de mensagem, e nenhum CI/CD é necessário. **Revise antes de compartilhar** a pasta do dashboard ou o
`indicators.v1.json`: eles carregam conteúdo do projeto.

Para quem desenvolve o painel: os arquivos estáticos ficam em `src/sdqe/painel/estatico/` e são
gravados por `cd frontend && npm run empacotar`; o CI confere com `npm run empacotar -- --conferir`.

## Segurança

**Use o SDQE só em projetos confiáveis, num ambiente descartável, sem credenciais sensíveis.** Ele não é seguro para repositórios desconhecidos.

O que o SDQE faz:

- Executa os testes e o código do projeto (é o objetivo). Testes maliciosos rodam com as permissões do seu usuário e com acesso à rede.
- Na execução e na mutação, roda numa cópia temporária, com variáveis de ambiente com nome de segredo removidas (`restricted_env`) e tempo limite por execução. **`restricted_env` não é um sandbox**: o processo ainda lê arquivos do usuário e acessa a rede. O manifest registra isso em `test_isolation`.
- `node_modules`, `.venv` e `venv` entram na cópia como link para o original, para não copiar dependências; um teste que escreva nelas altera o original.
- Links simbólicos do projeto não são lidos, enviados à IA nem alterados, e a implementação mutante só escreve dentro da cópia.
- Todo caminho do `sdqe.json` precisa ficar dentro da raiz do projeto. Subprocessos rodam sem shell.
- O agente de IA (Claude CLI) roda isolado como descrito em "Claude CLI": sem ferramentas, MCP, conectores, hooks, skills e memória, com sonda sintética em cada sessão. Isso é o isolamento do **agente de IA**, separado do isolamento da execução de testes acima. Não é garantia absoluta. Spec e código do projeto vão no prompt, então não use o SDQE com código que não pode sair da sua máquina.
- Logs de depuração do CLI podem conter caminhos, hosts e nomes da máquina: o SDQE os lê numa pasta temporária e os apaga; `sdqe diagnosticar --guardar-log` só guarda o da sessão sintética, com permissão 600. Trate como sensível.
- Pendências de validação antes de projetos corporativos reais: conectores do claude.ai com conta de teste (V1/V2), OAuth pessoal e corporativo em Windows, Linux e macOS (V8) e política gerenciada real da organização (V11). Roteiro em `docs/roteiro-validacao-corporativa.md`.
- Segredos são mascarados nos JSON gravados e nos prompts por padrões conhecidos. É defesa em profundidade, não garantia.
- Instruções escritas na spec ou no código são tratadas como dados; as respostas da IA passam por validação de schema e regras fixas (por exemplo, edições só em `source_paths`, no máximo 5 trechos e 40 linhas).
- Não há limite de memória ou CPU além do tempo limite.
- O documento de indicadores e o dashboard copiam textos da spec, mensagens de erro e trechos de código do projeto (seção "Dashboard local"); trate os dois como conteúdo do projeto ao compartilhar.

## Solução de problemas

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| `revisão semântica nao_executada` | CLI ausente, sem login ou `--sem-ia` | rode `sdqe diagnosticar`; confira o `PATH` |
| `cli_autenticacao` | sessão OAuth expirada, sem login ou chave inválida em `llm.env_extra` | `claude auth login`, ou confira a chave repassada |
| `contexto_de_projeto_nao_confirmado` | o plugin embutido agents-md rodou sem o log confirmar a memória de projeto desligada (versão nova do CLI?) | `sdqe diagnosticar`; use a versão validada |
| `nenhum_teste_executado` | a pasta de testes existe, mas não tem testes | gere (`sdqe ciclo` com IA) ou confira `test_paths` |
| `cli_versao_nao_validada` | Claude CLI diferente de 2.1.336 | instale a versão validada (`claude install 2.1.336`) ou valide a nova com `scripts/laboratorio-isolamento/` |
| `isolamento_violado` ou `isolamento_inconclusivo` | a sessão do CLI carregou MCP, hook, skill, conector ou não confirmou o isolamento | `sdqe diagnosticar` mostra o achado; remova a origem ou fale com o administrador; o SDQE não contorna |
| `isolamento_politica_organizacao` | a organização impõe servidores MCP | fale com o administrador do Claude Code; as etapas com IA ficam paradas |
| `cli_sem_saida_estruturada` ou tempo esgotado | resposta da IA longa ou lenta | aumente `llm.timeout_s` |
| `caminho fora do projeto` | caminho do `sdqe.json` sai da raiz | use caminhos relativos dentro do projeto |
| execução `incompleta` (saída 2) | uma etapa falhou ou um mutante ficou sem classificação | leia os erros no fim da saída e no `manifest.json` |
| testes não encontrados | `test_paths`, `junit_reports` ou `executable` errados | rode o comando de teste do projeto à mão e confira o JUnit XML |
| Critical inesperado | termo sem definição na spec | responda o esclarecimento na spec; o SDQE não decide por você |

## Checklist do primeiro uso

- [ ] `sdqe diagnosticar` diz `isolada` (ou vou usar só `--sem-ia`).
- [ ] Projeto confiável, em ambiente descartável, sem credenciais sensíveis.
- [ ] `sdqe iniciar` rodado e caminhos do `sdqe.json` conferidos.
- [ ] Spec com `RF-NNN`/`CA-NNN`, um resultado verificável por critério.
- [ ] `sdqe ciclo --sem-ia` roda os testes existentes.
- [ ] `sdqe analisar` lido; Critical respondidos por quem escreve a spec.
- [ ] Testes gerados revisados por uma pessoa antes de `sdqe aprovar-testes` e `sdqe aprovar-suite`.
- [ ] Para confiar nos alertas da sua spec, `sdqe benchmark --execucoes 10` rodado.

## Feedback

Abra uma issue no repositório ou envie para o responsável pelo projeto com:

- a saída de `sdqe --version` (inclui o build/commit, também na distribuição em ZIP);
- o comando executado e a saída;
- o `manifest.json` e o JSON da etapa em `.sdqe/runs/<id>/`, depois de conferir que não há dados sensíveis neles;
- o que você esperava e por quê (por exemplo, um Critical que você considera falso).

## Documentos

- `CHANGELOG.md`: mudanças por versão.
- `docs/indicadores.md`: camada de indicadores (`sdqe indicadores`, contrato `indicators.v1`, regras e limitações).
- `docs/compatibilidade.md`: o que a 0.1.3 lê e o que leitores 1.0 rejeitam.
- `docs/evidencias/encerramento-m1.md`: resultados finais e pendências conhecidas do M1.
- `docs/mudancas-0.1.2.md`: defeitos corrigidos na 0.1.2, com o teste de regressão de cada um.
- `docs/evidencias/validacao-0.1.2.md`: validações reais da 0.1.2 (CLI real, demos, ZIP).
- `docs/fluxo.md`: o fluxo com PRD opcional, etapa por etapa.
- `docs/requisitos.md`: requisitos do SDQE.
- `docs/decisoes-de-implementacao.md`: contratos, políticas aprovadas, isolamento e falhas.
- `docs/validacao-integracao-cli.md`: chamada real Python → Claude CLI → Pydantic.
- `docs/validacao-isolamento-cli.md`: isolamento do Claude CLI (V1–V11), evidências e pendências.
- `docs/roteiro-validacao-corporativa.md`: roteiro reproduzível P-01 a P-15 com a demo e dados sintéticos.
- `docs/mudancas-0.1.1.md`: o que mudou da 0.1.0 para a 0.1.1, por problema.
- `docs/evidencias/`: saídas reais das demonstrações.
