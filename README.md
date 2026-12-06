<div align="center">

<img src="docs/assets/banner.svg" alt="SDQE — Spec-Driven Quality Engineering. Quality starts with the specification. Analyze. Validate. Qualify. Govern." width="100%">

<br>

[![Versão](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Ftonymich19%2Fsdqe%2Fmain%2Fpyproject.toml&query=%24.project.version&label=vers%C3%A3o&color=38BDF8&labelColor=161B22)](CHANGELOG.md)
[![CI](https://img.shields.io/github/actions/workflow/status/tonymich19/sdqe/ci.yml?branch=main&label=CI&labelColor=161B22)](https://github.com/tonymich19/sdqe/actions/workflows/ci.yml)
[![Cobertura](https://img.shields.io/badge/cobertura-92%25-16A34A?labelColor=161B22)](docs/evidencias/validacao-0.1.2.md)
[![Python](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Ftonymich19%2Fsdqe%2Fmain%2Fpyproject.toml&query=%24.project%5B%27requires-python%27%5D&label=python&color=38BDF8&labelColor=161B22&logo=python&logoColor=F8FAFC)](pyproject.toml)
[![Testes](https://img.shields.io/badge/testes-229-16A34A?labelColor=161B22)](docs/evidencias/validacao-0.1.2.md)
[![Human-in-the-loop](https://img.shields.io/badge/human--in--the--loop-aprova%C3%A7%C3%A3o%20humana-94A3B8?labelColor=161B22)](#09--human-in-the-loop-governance)

**[Visão geral](#visão-geral)** · **[Funcionalidades](#principais-funcionalidades)** · **[Quickstart](#quickstart)** · **[Comandos](#principais-comandos)** · **[Guia de uso](docs/guia.md)** · **[Limitações](#limitações-conhecidas)**

</div>

---

## Visão geral

O SDQE é um motor de engenharia de qualidade orientado por especificações, feito para acompanhar projetos que usam **Spec-Driven Development (SDD)**.

Ele procura problemas na especificação antes que virem defeitos, gera testes cujo resultado esperado vem dos critérios de aceite (e não do comportamento atual do código) e produz evidências rastreáveis sobre a qualidade da aplicação.

Em um único fluxo, o SDQE combina análise determinística, inteligência artificial, execução de testes, mutation testing e governança humana.

> Uma implementação pode passar em todos os testes e ainda estar errada. A qualidade dos testes depende da qualidade da especificação e da capacidade de detectar violações de comportamento.

## O problema

O desenvolvimento assistido por IA acelera a produção de código, mas traz novos riscos:

- Requisitos ambíguos levam a implementações incorretas.
- Testes derivados do código podem reproduzir os mesmos defeitos da implementação.
- Testes aprovados não garantem que as regras de negócio foram respeitadas.
- Mudanças na especificação podem invalidar testes existentes.
- Evidências geradas por IA precisam de revisão e governança.

O SDQE foi criado para atuar nessa lacuna.

## Nossa abordagem

A especificação é a fonte de verdade. Desenvolvimento e engenharia de qualidade têm responsabilidades distintas, mesmo quando os dois usam IA.

O SDQE analisa o comportamento esperado, aponta lacunas, produz testes rastreáveis e mede se esses testes detectam violações da especificação. Ele nunca altera a especificação nem aprova as próprias evidências.

<p align="center">
  <img src="docs/assets/pillars.svg" alt="Os quatro pilares do SDQE: Specification Quality, Test Effectiveness, Quality Governance e Continuous Quality" width="100%">
</p>

## Principais funcionalidades

### 01 — Specification Analysis

Análise estrutural (determinística) e semântica (com IA) de requisitos `RF-NNN` e critérios de aceite `CA-NNN`.

- Ambiguidades, contradições e resultados esperados ausentes.
- Fronteiras abertas e casos de borda.
- Perguntas de esclarecimento, cada uma com o trecho que a motivou.
- Revisão opcional do PRD antes da spec (`sdqe prd`).
- Perguntas fixas de testabilidade por critério (`sdqe testabilidade`).

### 02 — Quality Gates

Cada problema recebe uma severidade conforme o impacto na validação.

| Severidade | Comportamento |
|---|---|
| Critical | Bloqueia a validação do critério afetado e gera um pedido de esclarecimento. |
| Warning | O critério segue; a lacuna fica registrada. |
| Info | Observação ou sugestão de redação. |

Um critério bloqueado não impede a validação dos demais, e nunca bloqueia o desenvolvimento. A IA interpreta; o Python aplica a política, e um Critical semântico só vale com o trecho conferido literalmente no texto.

### 03 — Spec-Driven Test Generation

Geração de testes a partir dos critérios de aceite.

- O resultado esperado vem do critério, nunca do comportamento atual do código. O código é lido só para saber como chamá-lo.
- Rastreabilidade entre requisito, critério e teste.
- Proposta de classificação automático/manual por critério, com motivo, aprovada por uma pessoa (`sdqe aprovar`).
- Geração só para os critérios liberados pelo Quality Gate.

### 04 — Test Execution & Coverage

Execução com o ecossistema de testes do próprio projeto.

- Resultados por teste e cobertura por critério de aceite.
- Critérios sem evidência apontados.
- Leitura de relatórios JUnit XML.
- Origem da cobertura: não medida, experimental, qualificada, aprovada por pessoa e oficial.

### 05 — Change Impact Analysis

Quando a especificação muda, `sdqe impacto` (e o próprio `sdqe ciclo`) identifica os critérios e requisitos afetados, reaproveita os testes não afetados e reavalia as evidências impactadas.

### 06 — Test Qualification

`sdqe qualificar` avalia os testes gerados antes de qualquer revisão humana: execuções repetidas para medir estabilidade, verificação de problemas estáticos e registro da evidência, presa ao SHA-256 do arquivo. Qualificar é uma decisão automática; não é aprovação.

### 07 — Mutation Testing

`sdqe mutar` altera a implementação e verifica se os testes percebem. Em vez de medir só quantos testes passam, o SDQE investiga se eles detectam comportamentos que violam os requisitos.

### 08 — Specification Mutation

`sdqe mutar-spec` muda as regras expressas nos critérios, gera implementações que obedecem à regra mutada e verifica se a suíte distingue o comportamento original do alternativo. Mutantes sem teste ligado ficam como "não medido", e casos de tempo esgotado ficam sem classificação, fora do score.

### 09 — Human-in-the-loop Governance

A IA ajuda a produzir evidências; a autoridade de aprovação é humana.

<p align="center">
  <img src="docs/assets/governance.svg" alt="Ciclo de maturidade dos testes: experimental, qualificado, aprovado e oficial" width="100%">
</p>

- **Experimental**: gerado, sem revisão.
- **Qualificado**: passou em `sdqe qualificar` com o conteúdo atual.
- **Aprovado**: revisado por uma pessoa (`sdqe aprovar-testes --por "Nome"`).
- **Oficial**: suíte aprovada por uma pessoa (`sdqe aprovar-suite --por "Nome"`).

As aprovações ficam presas ao hash dos arquivos: se um teste muda, ele volta a experimental. Em CI, `sdqe ciclo --exigir-oficial` falha enquanto houver critério sem teste oficial.

### 10 — Security & AI Isolation

Cada chamada à IA roda num perfil controlado do Claude Code CLI.

- Sem ferramentas, sem servidores MCP e sem conectores do claude.ai.
- Sem configurações de usuário ou projeto, skills, hooks ou memória.
- Sonda sintética na mesma sessão antes do prompt real, com nova conferência depois da resposta.
- Só versões validadas do Claude CLI (hoje, 2.1.336).
- Bloqueio preventivo quando o isolamento não pode ser confirmado.
- Mascaramento de segredos por padrões conhecidos.

Esses mecanismos reduzem riscos, mas não são garantia absoluta e não substituem um sandbox. A execução dos testes do projeto roda numa cópia temporária com ambiente restrito, que também não é um sandbox. Detalhes em [docs/validacao-isolamento-cli.md](docs/validacao-isolamento-cli.md) e na seção Segurança do [guia de uso](docs/guia.md#segurança).

### 11 — Observability & Auditability

Cada execução grava em `.sdqe/runs/<id>/` um `manifest.json` e um JSON por etapa, com schemas em [docs/schemas/](docs/schemas/):

- Versão e build do SDQE.
- Hashes da spec, do código e dos testes.
- Modelo de IA efetivamente usado, tokens e custo estimado por etapa.
- Estado de cada etapa (`ok`, `falhou`, `parcial`, `bloqueado`, `pulado`, `nao_aplicavel`).
- Resultados de análise, execução, cobertura e mutação.
- Veredito do isolamento da IA.

### 12 — Quality Engine Benchmarking

O próprio motor de qualidade também é avaliado.

- Golden Dataset (`sdqe golden`).
- Benchmark de múltiplas execuções independentes (`sdqe benchmark`).
- Histórico de divergências por critério (`sdqe divergencias`).
- Normalização de alertas equivalentes entre execuções (`sdqe normalizar-alertas`).

## Ciclo de qualidade

<p align="center">
  <img src="docs/assets/workflow.svg" alt="Ciclo de qualidade do SDQE: Specification, Analysis, Quality Gate, Test Generation, Execution, Qualification e Human Approval" width="100%">
</p>

## Integração com Spec-Driven Development

O SDQE roda ao lado do SDD, nunca na frente dele: é uma camada independente de qualidade que lê a mesma especificação que o agente desenvolvedor.

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Integração entre SDD e SDQE: a especificação alimenta o agente desenvolvedor e, separadamente, o agente QA do SDQE" width="100%">
</p>

1. O SDD produz ou muda a spec e o código.
2. `sdqe ciclo` lê a spec, aponta os critérios bloqueados e gera e roda os testes dos critérios liberados.
3. Cada Critical vira uma pergunta para a pessoa responsável pela spec; o desenvolvimento continua nos outros critérios.
4. Quando a spec muda, o impacto mostra os critérios afetados e o próximo ciclo os reavalia.
5. Antes de uma entrega, `sdqe mutar` e `sdqe mutar-spec` medem se os testes percebem mudanças de regra.

O fluxo completo, com PRD opcional, está em [docs/fluxo.md](docs/fluxo.md).

## Tecnologias e integrações

| Tecnologia | Suporte |
|---|---|
| Python / pytest | Integração nativa (`python-pytest`) |
| TypeScript / `node --test` | Integração nativa (`node-test`, Node.js 22.18+) |
| Jest | Pela integração `comando` |
| Kotlin / Gradle | Pela integração `comando` |
| Outras linguagens | Integração `comando`, com qualquer executor que grave JUnit XML |
| Claude Code CLI | Motor de IA (versão validada: 2.1.336) |
| CI/CD | Códigos de saída e gate `--exigir-oficial` |
| Markdown | Formato da especificação e do PRD |
| JSON | Configuração (`sdqe.json`) e artefatos |

## Principais comandos

| Comando | Finalidade |
|---|---|
| `sdqe iniciar --integracao X` | Cria o `sdqe.json` de um projeto |
| `sdqe diagnosticar` | Verifica o isolamento da IA com uma sonda sintética |
| `sdqe prd` | Analisa o PRD e gera perguntas |
| `sdqe analisar` | Avalia a especificação |
| `sdqe ciclo` | Executa o ciclo de qualidade |
| `sdqe impacto spec-antiga.md` | Analisa mudanças na especificação |
| `sdqe testabilidade` | Avalia a testabilidade dos critérios |
| `sdqe qualificar` | Qualifica os testes gerados |
| `sdqe mutar` | Mutation testing do código |
| `sdqe mutar-spec` | Mutação da especificação |
| `sdqe aprovar` | Aprova a classificação automático/manual |
| `sdqe aprovar-testes` | Registra a revisão humana dos testes |
| `sdqe aprovar-suite` | Oficializa a suíte |
| `sdqe benchmark` | Mede a estabilidade da análise |
| `sdqe golden` | Roda o Golden Dataset |
| `sdqe divergencias` | Consulta divergências registradas |
| `sdqe normalizar-alertas` | Agrupa alertas equivalentes entre execuções |
| `sdqe revisar-falha` | Registra a origem de uma falha confirmada por pessoa |
| `sdqe rastrear` | Registra a revisão humana das asserções de um teste, com hashes |
| `sdqe indicadores` | Gera e verifica (`--verificar`) o documento `indicators.v1` |
| `sdqe painel` | Monta o dashboard local (abre por `file://`, sem servidor nem internet); `--painel` faz o mesmo ao fim de `ciclo`, `analisar`, `mutar` e `mutar-spec` |

Opções, códigos de saída e estados das etapas: [guia de uso](docs/guia.md#comandos), `sdqe -h` e `sdqe <comando> -h`.

## Quickstart

Requisitos: Python 3.11+ e, para as etapas com IA, o Claude Code CLI 2.1.336 autenticado. Instalação a partir do ZIP, atualização e configuração estão no [guia de uso](docs/guia.md#instalação).

```bash
bash scripts/instalar.sh          # cria a .venv e instala o sdqe nela
. .venv/bin/activate
sdqe --version
sdqe diagnosticar                 # isolamento da IA, só com dado sintético
```

Demonstração num domínio fictício de estoque, numa cópia fora do repositório:

```bash
DEMO="$(mktemp -d "$HOME/sdqe-demo.XXXX")"
cp -r exemplos/demo-estoque-python/. "$DEMO"/
cd "$DEMO"
pip install pytest

sdqe ciclo --sem-ia               # sem IA: estrutura, execução dos testes e cobertura
sdqe analisar                     # com IA: alertas semânticos da spec
rm -rf tests/sdqe && sdqe ciclo   # com IA: gera, executa e propõe a classificação
```

Os dois primeiros comandos terminam com código 1 na demo, de propósito: ela tem um critério sem teste e um Critical. As saídas esperadas estão no [Quickstart do guia](docs/guia.md#quickstart-5-minutos). Para um projeto seu: `sdqe iniciar --integracao python-pytest` (ou `node-test`, ou `comando`).

## Engenharia de qualidade do próprio SDQE

A versão 0.1.2 passou por testes internos, testes de regressão e validações reais controladas, só com dados fictícios. Fonte: [docs/evidencias/validacao-0.1.2.md](docs/evidencias/validacao-0.1.2.md) e [docs/mudancas-0.1.2.md](docs/mudancas-0.1.2.md).

| Indicador | Resultado |
|---|---:|
| Testes automatizados | 229 |
| Aprovados na suíte padrão | 228 |
| Teste com o Claude CLI real, rodado à parte (`SDQE_LIVE=1`) | 1 |
| Cobertura do código (mínimo exigido no CI: 90%) | 92% |
| Defeitos corrigidos na 0.1.2, cada um com teste de regressão | 22 |
| Mutation Score do código na demo de estoque | 75% |
| Mutation Score da especificação na demo de estoque | 87,5% |

Os scores de mutação valem para a demo avaliada (código: 6 mortos e 2 sobreviventes; spec: 7 mortos e 1 sobrevivente) e não são garantia geral de detecção de defeitos. O CI roda ruff, mypy strict e pytest com cobertura mínima de 90% a cada push.

## Status do projeto

**Versão atual: 0.1.2**, disponível para avaliação técnica controlada.

O SDQE está em desenvolvimento ativo, com foco em qualidade orientada por especificações, confiabilidade das análises e governança das evidências. Não é certificado para uso irrestrito em produção.

## Roadmap

Itens planejados, ainda não disponíveis na versão atual:

- Dashboard de qualidade (Overview, seis relatórios detalhados e `sdqe painel`): implementado na branch do dashboard (PR #22), aguardando revisão; entra numa versão depois do congelamento da `main`. Guia: [Dashboard local](docs/guia.md#dashboard-local-sdqe-painel).
- Evolução da análise semântica e redução de falsos positivos.
- Análise de múltiplas fontes documentais.
- Melhoria das perguntas de esclarecimento.
- Novas integrações de teste e ampliação da compatibilidade de ambientes.
- Avaliação contínua de precisão e consistência.

## Limitações conhecidas

- A análise semântica varia entre execuções; rode `sdqe benchmark` na sua spec antes de confiar nos alertas.
- A análise depende da qualidade da especificação fornecida.
- O contexto da aplicação serve para saber como chamar o código, não como fonte de regras.
- Testes de interface não têm adaptador dedicado; critérios de UI ficam para teste manual.
- Só a versão 2.1.336 do Claude CLI é aceita; outras são recusadas até nova validação.
- O isolamento da execução de testes não é um sandbox. Use o SDQE só em projetos confiáveis.
- Validado em Linux; macOS e Windows ainda não foram testados.
- O uso corporativo depende da autorização da organização e das validações de segurança pendentes (V1, V2, V8 e V11 em [docs/roteiro-validacao-corporativa.md](docs/roteiro-validacao-corporativa.md)).

Lista completa no [guia de uso](docs/guia.md#limitações-conhecidas).

## Documentação

| Documento | Conteúdo |
|---|---|
| [docs/guia.md](docs/guia.md) | Guia de uso: instalação, configuração, comandos, artefatos, segurança e solução de problemas |
| [CHANGELOG.md](CHANGELOG.md) | Histórico de versões |
| [docs/fluxo.md](docs/fluxo.md) | Fluxo de funcionamento, com PRD opcional |
| [docs/requisitos.md](docs/requisitos.md) | Requisitos do SDQE |
| [docs/decisoes-de-implementacao.md](docs/decisoes-de-implementacao.md) | Contratos, políticas e decisões de implementação |
| [docs/validacao-isolamento-cli.md](docs/validacao-isolamento-cli.md) | Segurança e isolamento do Claude CLI |
| [docs/mudancas-0.1.2.md](docs/mudancas-0.1.2.md) | Defeitos corrigidos na 0.1.2 |
| [docs/evidencias/](docs/evidencias/) | Evidências de validação |

---

<p align="center">
  <img src="docs/assets/logo.svg" alt="" width="40"><br>
  <b>SDQE</b> — From specifications to trustworthy quality evidence.
</p>
