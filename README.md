# SDQE

O SDQE detecta problemas na especificação e na qualidade dos testes em projetos desenvolvidos com SDD (desenvolvimento guiado por especificação). A cada ciclo curto ele:

1. lê a especificação Markdown e emite alertas Critical, Warning e Info;
2. gera testes ligados a cada critério de aceite;
3. executa os testes;
4. mostra cobertura e impacto das mudanças;
5. mede, opcionalmente, a força dos testes com mutações do código e da especificação.

Versão 0.1.0, primeira entrega para **avaliação externa controlada**. Não é uma certificação para produção. Leia "Limitações" e "Segurança" antes de usar.

## Pré-requisitos

- Python 3.11 ou mais novo.
- Claude Code CLI instalado e autenticado, para as etapas com IA. Confira com `claude -p "responda ok"`. Sem o CLI, use `--sem-ia`: só a análise estrutural, a execução e a cobertura.
- Para projetos TypeScript com `node-test`: Node.js 22.18 ou mais novo. Para outras linguagens: o executor de testes do projeto, que precisa gravar JUnit XML.
- Linux ou macOS. Windows não foi testado.

## Instalação

Um comando, na raiz deste repositório:

```bash
bash scripts/instalar.sh          # cria .venv e instala o sdqe nela
. .venv/bin/activate
sdqe --version                    # sdqe 0.1.0
```

O script só cria `.venv` dentro do repositório; nada é instalado fora dele. Para desenvolver o próprio SDQE, use `bash scripts/instalar.sh --dev` e depois `bash scripts/verificar.sh` (ruff, mypy strict, pytest e cobertura mínima de 90%).

### Claude CLI

O SDQE chama `claude -p` sem ferramentas (`--tools ""`), num diretório temporário vazio e sem persistir sessão: o modelo só recebe o texto do prompt e devolve JSON validado com Pydantic. Para escolher o modelo ou o tempo limite, use o bloco `llm` do `sdqe.json`:

```json
"llm": {"model": "sonnet", "timeout_s": 900}
```

Cada chamada tem custo na sua conta do Claude. O benchmark (`sdqe benchmark`) faz uma chamada por execução.

## Quickstart (5 minutos)

Use a demonstração em Python, num domínio fictício de estoque. Copie a pasta para não alterar o repositório:

```bash
cp -r exemplos/demo-estoque-python /tmp/meu-primeiro-projeto
cd /tmp/meu-primeiro-projeto
pip install pytest                # a demo usa pytest no mesmo Python do sdqe

sdqe ciclo --sem-ia               # sem IA: estrutura, execução dos testes e cobertura
sdqe analisar                     # com IA: alertas semânticos da spec
```

Saída esperada do `sdqe analisar` (com IA): o critério CA-005 ("prazo razoável") fica bloqueado por um Critical, com o pedido de esclarecimento, e os outros critérios seguem. O `sdqe ciclo --sem-ia` mostra 5 de 5 testes passando e o CA-005 sem teste. Os dois comandos terminam com código 1, porque há um problema de qualidade (critério sem teste ou bloqueado); isso é o esperado na demo.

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
| `sdqe ciclo [--sem-ia] [--mutacao]` | spec, alertas, impacto, testes, execução e cobertura |
| `sdqe impacto spec-antiga.md` | critérios afetados por uma mudança na spec |
| `sdqe aprovar CA-001 --por "Nome"` | aprova a classificação proposta (automático ou manual) |
| `sdqe testabilidade` | perguntas fixas sobre como testar cada critério |
| `sdqe mutar` | mutação do código e Mutation Score |
| `sdqe mutar-spec [--sem-ia] [--criterios ...]` | mutação da especificação |
| `sdqe aprovar-suite --por "Nome"` | registra a suíte experimental como oficial |
| `sdqe qualificar --repeticoes N` | qualifica os testes gerados |
| `sdqe golden [--com-ia] [--incluir-reservada]` | roda o Golden Dataset |
| `sdqe benchmark --execucoes N --paralelo K` | estabilidade da análise em N execuções independentes |
| `sdqe normalizar-alertas arquivos...` | agrupa termos equivalentes entre execuções |
| `sdqe divergencias` | histórico de divergências do motor de decisão |

Códigos de saída: 0 sem problemas; 1 problema de qualidade (Critical, teste falhando, critério sem teste, classificação sem aprovação, resultado manual sem evidência); 2 execução incompleta.

## Artefatos

Cada execução grava em `.sdqe/runs/<id>/` um `manifest.json` (hashes da spec, do código e dos testes, commit, estado `completa` ou `incompleta`) e um JSON por etapa (`analysis.json`, `execution.json`, `coverage.json`, `spec_mutation.json`...). Os schemas estão em `docs/schemas/`. Benchmarks ficam em `.sdqe/benchmarks/`. Propostas de testes experimentais ficam em `.sdqe/propostas-testes/` e nunca entram sozinhas na suíte.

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

- Testes gerados e propostas experimentais **não** viram oficiais sozinhos. Uma pessoa revisa e roda `sdqe aprovar-suite --por "Nome"`; a aprovação fica presa ao hash dos arquivos de teste. Se os testes mudarem, a aprovação deixa de valer.
- A classificação de cada critério (automático ou manual) é proposta pelo SDQE e aprovada com `sdqe aprovar`, presa ao hash do critério.
- Esclarecimentos de Critical são perguntas para a pessoa responsável pela spec. O SDQE nunca altera a spec nem os resultados esperados dos testes oficiais.
- No Golden Dataset, a aprovação de um caso guarda a versão aprovada; um caso alterado volta a pendente.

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
- Tokens não são medidos; o CLI informa só custo.

## Segurança

**Use o SDQE só em projetos confiáveis, num ambiente descartável, sem credenciais sensíveis.** Ele não é seguro para repositórios desconhecidos.

O que o SDQE faz:

- Executa os testes e o código do projeto (é o objetivo). Testes maliciosos rodam com as permissões do seu usuário e com acesso à rede.
- Na mutação, roda numa cópia temporária, com variáveis de ambiente com nome de segredo removidas e tempo limite por execução. Remover variáveis não é um sandbox: o processo ainda lê arquivos do usuário e acessa a rede.
- `node_modules`, `.venv` e `venv` entram na cópia como link para o original, para não copiar dependências; um teste que escreva nelas altera o original.
- Links simbólicos do projeto não são lidos, enviados à IA nem alterados, e a implementação mutante só escreve dentro da cópia.
- Todo caminho do `sdqe.json` precisa ficar dentro da raiz do projeto. Subprocessos rodam sem shell.
- O Claude CLI roda sem ferramentas, num diretório vazio: o modelo não lê nem altera arquivos. Spec e código do projeto vão no prompt, então não use o SDQE com código que não pode sair da sua máquina.
- Segredos são mascarados nos JSON gravados e nos prompts por padrões conhecidos. É defesa em profundidade, não garantia.
- Instruções escritas na spec ou no código são tratadas como dados; as respostas da IA passam por validação de schema e regras fixas (por exemplo, edições só em `source_paths`, no máximo 5 trechos e 40 linhas).
- Não há limite de memória ou CPU além do tempo limite.

## Solução de problemas

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| `revisão semântica nao_executada` | CLI ausente, sem login ou `--sem-ia` | rode `claude -p "ok"`; confira o `PATH` |
| `cli_sem_saida_estruturada` ou tempo esgotado | resposta da IA longa ou lenta | aumente `llm.timeout_s` |
| `caminho fora do projeto` | caminho do `sdqe.json` sai da raiz | use caminhos relativos dentro do projeto |
| execução `incompleta` (saída 2) | uma etapa falhou ou um mutante ficou sem classificação | leia os erros no fim da saída e no `manifest.json` |
| testes não encontrados | `test_paths`, `junit_reports` ou `executable` errados | rode o comando de teste do projeto à mão e confira o JUnit XML |
| Critical inesperado | termo sem definição na spec | responda o esclarecimento na spec; o SDQE não decide por você |

## Checklist do primeiro uso

- [ ] `claude -p "ok"` responde (ou vou usar só `--sem-ia`).
- [ ] Projeto confiável, em ambiente descartável, sem credenciais sensíveis.
- [ ] `sdqe iniciar` rodado e caminhos do `sdqe.json` conferidos.
- [ ] Spec com `RF-NNN`/`CA-NNN`, um resultado verificável por critério.
- [ ] `sdqe ciclo --sem-ia` roda os testes existentes.
- [ ] `sdqe analisar` lido; Critical respondidos por quem escreve a spec.
- [ ] Testes gerados revisados por uma pessoa antes de `sdqe aprovar-suite`.
- [ ] Para confiar nos alertas da sua spec, `sdqe benchmark --execucoes 10` rodado.

## Feedback

Abra uma issue no repositório ou envie para o responsável pelo projeto com:

- `sdqe --version` e o commit (`git rev-parse --short HEAD`);
- o comando executado e a saída;
- o `manifest.json` e o JSON da etapa em `.sdqe/runs/<id>/`, depois de conferir que não há dados sensíveis neles;
- o que você esperava e por quê (por exemplo, um Critical que você considera falso).

## Documentos

- `docs/fluxo.md`: o fluxo com PRD opcional, etapa por etapa.
- `docs/requisitos.md`: requisitos do SDQE.
- `docs/decisoes-de-implementacao.md`: contratos, políticas aprovadas, isolamento e falhas.
- `docs/validacao-integracao-cli.md`: chamada real Python → Claude CLI → Pydantic.
- `docs/evidencias/`: saídas reais das demonstrações.
