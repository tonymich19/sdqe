# RESEARCH — Fase 1: pesquisa técnica dos analisadores de especificação

Data: 07/12/2026. Branch experimental `claude/project-thread-lqt6t1` (sobre a ponta do PR #22,
`b1ac749`). Nenhuma skill foi instalada; os repositórios foram clonados numa pasta própria,
tratados como dado não confiável, e nenhum script deles foi executado, exceto o lint do Spec
Auditor depois de revisado (ver "Segurança"). Os commits estão fixados em
`benchmark/comparativo/participantes.json` e podem ser reproduzidos com
`benchmark/comparativo/buscar_externos.sh <pasta>`.

Regra de leitura deste documento: **declarado** = o que o repositório diz fazer;
**implementado** = o que existe como código ou instrução verificável; **medido** = o que tem
evidência pública reproduzível. Popularidade não foi usada como indicador de qualidade.

## 1. Resumo

| Participante | Commit / versão | Licença | Natureza | Análise semântica de spec existente? | Benchmark público de qualidade |
| --- | --- | --- | --- | --- | --- |
| GitHub Spec Kit | `be0c8d6` (1.4.9.dev0, changelog 1.4.8 de 04/12/2026) | MIT | prompts (comandos) + scripts de pré-requisito (bash/ps/py) + CLI Python | Sim, em dois comandos: `clarify` (só spec) e `analyze` (spec+plan+tasks) | Não encontrado. Os testes cobrem CLI, templates e paridade de scripts |
| OpenSpec | `7413e41` (`@fission-ai/openspec` 2.3.0) | MIT | CLI TypeScript determinística + skills de fluxo | Não. `validate` é estrutural (SHALL/MUST, cenários, tamanhos); `verify-change` compara implementação × change | Não encontrado |
| Requirements Clarity (softaworks/agent-toolkit) | `3027f20` (05/03/2026, sem tag) | MIT | só prompt | Parcial: pontua clareza 0–100 numa rubrica fixa e faz perguntas para gerar PRD; interativo | Não |
| Spec Auditor (lousy-agents/skills) | `7042a57` (v1.2.0) | BSD-2-Clause | prompt (10 passes adversariais) + lint Python determinístico | Sim, é o escopo declarado | Não para qualidade semântica; o lint tem 150 testes unitários (`tests/test_spec_audit_lint.py`) |
| Analyze Spec (sequenzia/agent-alchemy) | `fc1a336` (31/05/2026, sem tag) | MIT | prompt (skill + agente `spec-analyzer`, `model: opus`) | Sim: 4 categorias, ciente de profundidade | Não |
| Problem-Based SRS | `0135262` (1.2.1, skill 1.3) | MIT | prompt metodológico + telemetria local + evals | Não como detector: é metodologia geradora (CP → CN → FR). `validate` confere rastreabilidade ZigZag | Evals de comportamento da skill (Copilot CLI), não de detecção de defeitos |
| Spec-Driven Development (addyosmani/agent-skills) | `57d90c8` (0.6.19) | MIT | só prompt | Não: é fluxo de autoria (premissas, perguntas abertas, critérios de sucesso, mapa de capacidades) | Evals de acionamento da skill (trigger), não de qualidade |

Conclusão da fase: **nenhum dos sete publica benchmark reproduzível de precisão/recall na
detecção de defeitos de requisitos**. As capacidades semânticas de todos os seis que usam IA
estão em texto de prompt; só dois têm mecanismo determinístico relevante (lint do Spec Auditor
e `openspec validate`), ambos estruturais e voltados a inglês.

## 2. Por participante

### 2.1 GitHub Spec Kit (`github/spec-kit`)

- **Dependências**: CLI `specify` em Python (typer, click, rich, pyyaml, mcp, pydantic, lark…).
  Os comandos são templates Markdown com `{SCRIPT}`/`$ARGUMENTS` que chamam
  `scripts/{bash,powershell,python}/check-prerequisites` para descobrir a pasta da feature.
- **`templates/commands/clarify.md`** (19,5 KB): varredura de ambiguidade com taxonomia de 10
  áreas (escopo funcional, modelo de dados, fluxo/UX, atributos não funcionais, integrações,
  bordas e falhas, restrições, terminologia, sinais de conclusão, placeholders), status
  Clear/Partial/Missing por área, no máximo 5 perguntas priorizadas por impacto × incerteza, e
  escrita das respostas na spec. Interativo.
- **`templates/commands/analyze.md`** (15 KB): só leitura, exige `spec.md`+`plan.md`+`tasks.md`.
  Monta inventário de requisitos (FR-/SC-), mapa tarefa→requisito, passes de duplicação,
  ambiguidade (lista de adjetivos vagos, placeholders), subespecificação, alinhamento à
  constituição (MUST = CRITICAL), lacunas de cobertura, inconsistência (terminologia, entidades,
  ordem de tarefas, restrições de campo × `data-model.md`). Severidade CRITICAL/HIGH/MEDIUM/LOW
  por heurística escrita. Limite de 50 achados. Pede IDs estáveis e resultados determinísticos,
  mas isso é instrução ao modelo, não mecanismo.
- **Determinístico**: só os scripts de caminho/pré-requisito. Toda a análise é LLM.
- **Reuso**: taxonomia do `clarify` e os passes de cobertura/consistência cross-artefato do
  `analyze` são candidatos a inspiração metodológica para o cenário contextual (spec+plano+
  tarefas), que o SDQE hoje não cobre como análise.
- **Segurança**: os comandos executam hooks declarados em `.specify/extensions.yml`
  (`EXECUTE_COMMAND`). No benchmark não há esse arquivo e as ferramentas ficam desligadas.

### 2.2 OpenSpec (`Fission-AI/OpenSpec`)

- **Dependências**: Node (commander, zod, yaml, inquirer, `skills` 1.9.0, cross-spawn…).
  **Telemetria anônima ligada por padrão** (PostHog `/batch/`), desligável com
  `OPENSPEC_TELEMETRY=0` ou `DO_NOT_TRACK=1`.
- **Implementado** (`src/core/validation/validator.ts`, `constants.ts`): validação estrutural de
  specs e deltas no formato OpenSpec: requisito precisa de SHALL/MUST e de ao menos um cenário,
  propósito com ≥ 50 caracteres, requisito ≤ 500 caracteres, ≤ 10 deltas por change, perda de
  cenários em MODIFIED. Determinístico e testado (vitest).
- **Skills**: `openspec-verify-change` verifica implementação × artefatos (completude,
  correção, coerência); não analisa a qualidade semântica da spec.
- **Escopo**: análise semântica de requisitos **fora do escopo declarado** → registrada como
  "não suportado", sem penalidade (regra da Fase 3). Participa só com o que tem: validação de
  formato, e apenas em specs no formato OpenSpec.

### 2.3 Requirements Clarity (`softaworks/agent-toolkit`, `skills/requirements-clarity`)

- Só `SKILL.md` (9,3 KB) e README. Sem scripts.
- **Mecanismo**: rubrica de 100 pontos (funcional 30, técnico 25, completude 25, negócio 20);
  perguntas em rodadas de 2–3 até ≥ 90; gera PRD em `./docs/prds/`. A pontuação é estimada
  pelo modelo, não calculada.
- **Escopo**: clarificar pedido vago antes de implementar. Não declara detectar contradição,
  redundância ou decomposição. No modo não interativo do benchmark, as perguntas viram achados.

### 2.4 Spec Auditor (`lousy-agents/skills`, `skills/spec-auditor`)

- `SKILL.md` (10,5 KB) + `references/audit-rubric.md` (10 passes: consistência interna,
  completude de comportamento, qualidade EARS dos critérios, escopo, arquitetura, dados/estado,
  segurança, verificação, robustez para agentes, prontidão para loop de melhoria) +
  `output-contract.md` (relatório Markdown ou **JSON com schema**: severidade
  Blocker/High/Medium/Low, confiança, categoria, evidência com trecho, pergunta socrática,
  patch sugerido).
- **Determinístico**: `scripts/spec_audit_lint.py` (34,6 KB, só stdlib: argparse, json, re,
  sys, dataclasses, pathlib; sem rede, sem subprocess; só lê o arquivo). Verifica seções
  obrigatórias de um template próprio (Problem Statement, Personas, Value Assessment, User
  Stories, Design, Tasks…), critérios por história, frases EARS, checkboxes, placeholders,
  lista de termos vagos **em inglês**, tipos de Mermaid, rastreio AC↔tarefa. Saída JSON;
  código 1 se houver High.
- **Medido aqui**: rodado nos 33 casos de desenvolvimento do Golden v2 (português, sem o
  template dele): 330 achados, todos estruturais exceto 1, que foi falso positivo. Ver
  BASELINE-RESULTS.md, seção 3. Isso mede desalinhamento de formato e idioma, não a parte LLM.
- **Reuso**: contrato JSON de saída (evidência + confiança + pergunta + patch) e os passes 1, 2
  e 8 são os candidatos mais fortes a inspiração; o lint em si não se aplica a specs em
  português sem a lista de termos traduzida.

### 2.5 Analyze Spec (`sequenzia/agent-alchemy`, `claude/sdd-tools/skills/analyze-spec`)

- `SKILL.md` (13,6 KB) + `analysis-criteria.md` (checklists por nível High-Level / Detailed /
  Full-Tech, limiares mínimos de seções/histórias/métricas) + `common-issues.md` (biblioteca de
  padrões) + modelo de relatório + gerador de revisão HTML. Agente `spec-analyzer` com
  `model: opus` e uso obrigatório de `AskUserQuestion`.
- **Mecanismo**: detecção de profundidade por indicadores (regras escritas para o modelo),
  4 categorias (inconsistência, informação ausente, ambiguidade, estrutura), severidade
  critical/warning/suggestion, "só sinalize o que é esperado na profundidade". Tudo LLM.
- **Atenção**: a regra "abaixo do limiar mínimo = Critical" fará specs curtas (como os casos do
  Golden) receberem achados estruturais; o protocolo os separa como "estrutura".

### 2.6 Problem-Based SRS (`RafaelGorski/Problem-Based-SRS`)

- Skill única com ações (business-context, problems, software-glance, needs, software-vision,
  functional-requirements, **validate**, complexity, writing-style). `validate` adapta o ZigZag
  do Axiomatic Design para verificar rastreabilidade FR → CN → CP. `writing-style` aplica
  ASD-STE100 (inglês técnico simplificado).
- **Hooks e telemetria**: o plugin registra hooks `UserPromptSubmit`/`Stop`/`SessionEnd` que
  rodam `scripts/telemetry_hook.py`; o código grava num SQLite local (sem rede; imports só da
  stdlib, sem `urllib`/`socket`/`subprocess`). O hook de parada pode **bloquear a conclusão do
  turno**. No benchmark nenhum hook é instalado nem executado.
- **Escopo**: metodologia de geração a partir de problemas de negócio. Detectar defeitos numa
  spec arbitrária não é o escopo declarado; a parte aplicável é `validate` + `writing-style`.
  Em specs sem CP/CN, a rastreabilidade é "não suportada".

### 2.7 Spec-Driven Development (`addyosmani/agent-skills`)

- `SKILL.md` (17 KB): fluxo SPECIFY → PLAN → TASKS → IMPLEMENT com portões humanos, fase 0 de
  decomposição em mapa de capacidades, "surface assumptions", "reframe instructions as success
  criteria", seções obrigatórias (Objetivo, Comandos, Estrutura, Estilo, Testes, Limites,
  Critérios de sucesso, Fora de escopo, Perguntas abertas).
- **Hooks do repositório** (`hooks/sdd-cache-*.sh`): cache de WebFetch que faz `curl -I` com
  `--proto =https --max-redirs 0` na URL buscada. Não usados no benchmark.
- **Escopo**: autoria de spec, não análise. No benchmark, entra como revisor guiado pelo texto
  da skill; capacidades de detecção que ele não declara são relatadas como "não suportado".

## 3. Determinístico × LLM

| Participante | Determinístico | LLM |
| --- | --- | --- |
| SDQE atual | extração de critérios, alertas estruturais, perda de conversão, instrução no documento, processo assíncrono incompleto, conferência literal de trechos, motor de decisão por obrigação, gate | propõe obrigações, faltas, achados e perguntas; revisor |
| Spec Kit | scripts de caminho | toda a análise |
| OpenSpec | toda a validação | skills de fluxo (fora do escopo semântico) |
| Requirements Clarity | — | tudo (incluindo a "pontuação") |
| Spec Auditor | lint estrutural (inglês, template próprio) | auditoria |
| Analyze Spec | — | tudo |
| Problem-Based SRS | telemetria local | tudo |
| SDD | — | tudo |

## 4. Implicações para o benchmark (levadas ao protocolo)

1. **Idioma**: as sete ferramentas são escritas em inglês; o Golden é em português. O
   protocolo inclui casos bilíngues (mesmo defeito em PT e EN) para separar efeito de idioma.
2. **Viés de taxonomia**: o Golden v2 foi escrito com os conceitos do SDQE (obrigação,
   liberado/bloqueado). A comparação usa uma taxonomia neutra e o casamento por grupo
   (BENCHMARK-PROTOCOL.md, seção 6), e as métricas por obrigação só valem para quem declara
   decompor.
3. **Escopo**: OpenSpec, Problem-Based SRS e SDD não declaram análise semântica de spec;
   resultados ruins deles não são "derrota", são "fora do escopo" (CAPABILITY-MATRIX.md).
4. **Interatividade**: quatro ferramentas são interativas. O adaptador roda em modo não
   interativo e transforma perguntas em achados; isso é registrado como desvio do uso nominal.
