# Aderência do SDQE à Constituição 1.0.0 (proposta)

**Data:** 05/12/2026. **Base analisada:** `main` em `6b17187` (núcleo 0.1.3 + dashboard M1–M3, CI verde:
`verificar`, `painel`, `visual`). Onde a iniciativa 0.2.0 muda o quadro, a coluna cita o PR #7
(branch `claude/project-thread-hogd83`, último commit `f27d24b`, estado **NO-GO**, não mergeado).

> **Atualização de 05/12/2026 18:30 UTC:** o PR #7 (0.2.0) foi mergeado na `main` (`fae225f`).
> A coluna "Com o PR #7" passou a descrever a `main`; a coluna "`main` (0.1.3)" descreve a base
> anterior ao merge.

> **Atualização de 05/12/2026 20:26 UTC:** a Constituição 1.0.0 foi aprovada sem mudanças de
> texto (CONST-001) e a C-1 foi decidida: contestar um Critical muda o bloqueio, não a
> severidade (CONST-002). Ver `DECISOES.md`.

> **Atualização de 05/12/2026 (P1, desenho D-TS-01..05 aprovado às 22:50 UTC):** a branch
> `claude/project-thread-vo0ah6` acrescenta a Test Specification como etapa própria
> (`sdqe especificar-testes`, revisão humana `sdqe aprovar-test-spec` antes da geração) e as
> recomendações (`sdqe recomendar`). Com ela, o Art. III passa a **Cumpre** e o Art. IV a
> **Parcial** (classificação de comportamento e estratégia na Test Spec; testes não funcionais
> e E2E só recomendados, não executados). Ver `docs/test-spec/`.

Este documento é análise. Ele não muda o núcleo, o dashboard nem o texto constitucional.
Os ajustes de texto da seção 4 são **sugestões** que dependem da aprovação do Tony (Artigo XI).

Legenda: **Cumpre** (há código ou regra com evidência), **Parcial** (cumpre parte ou só por
processo), **Falta** (não existe).

## 1. Resumo

| Artigo | `main` (0.1.3) | Com o PR #7 (0.2.0, NO-GO) |
| --- | --- | --- |
| I — Independência | Parcial | Parcial |
| II — Specification First | Cumpre | Cumpre |
| III — Test Specification First | Parcial | Parcial |
| IV — Estratégia de testes | Falta (só automático × manual) | Falta (ganha `feasibility`) |
| V — Autoridade humana | Parcial | Parcial (ganha `sdqe decidir`) |
| VI — Bloqueios proporcionais | Parcial | Cumpre quase tudo |
| VII — Evidências acima de opiniões | Cumpre | Cumpre |
| VIII — Qualificação dos testes | Cumpre quase tudo | Cumpre quase tudo |
| IX — Qualidade baseada em risco | Falta | Falta |
| X — Segurança e isolamento | Cumpre (com ressalvas) | Cumpre |
| XI — Evolução contínua | Cumpre por processo | Cumpre por processo |

Pontos que pedem atenção antes de adotar o texto: o **Artigo V** (aprovação humana não é
autenticada; não existe reclassificação de severidade) e o **Artigo VI** na `main` (severidade e
bloqueio ainda são a mesma coisa). Os Artigos III, IV e IX são lacunas já previstas no roadmap
(P1/P2), não regressões.

## 2. Análise por artigo

### Artigo I — Independência · Parcial

Cumpre:
- O SDQE roda fora do processo de desenvolvimento, como CLI separado. O modelo é chamado sem
  ferramentas (`--tools ""`), num diretório temporário vazio; quem grava arquivos é o Python
  (`docs/decisoes-de-implementacao.md` §1, RNF02).
- O gerador é instruído a tirar o resultado esperado do critério, "nunca do comportamento atual do
  código" (`src/sdqe/agents/test_generator.py:91-93`).
- Aprovações ficam presas a hash: a aprovação de classificação expira se o critério muda
  (`src/sdqe/approvals.py:9`); teste aprovado que muda "perde o selo"; a suíte oficial congela o
  hash dos testes (`src/sdqe/cli.py`, `aprovar-testes` e `aprovar-suite`).

Parcial / falta:
- Nada impede tecnicamente que o agente de implementação edite a spec e rode o SDQE de novo. A
  regra só é visível porque a análise registra `spec_sha256`; não há alerta de "spec mudou sem
  decisão vinculada".
- O gerador recebe o código-fonte como contexto (`app_context`, `test_generator.py:143`), com a
  instrução de usá-lo só para interfaces. É uma mitigação por prompt, não uma garantia.
- O SDQE usa a mesma família de modelos que costuma implementar (Claude). Na 0.2.0, o revisor
  independente usa o mesmo modelo (HUM-013). A independência hoje é de **sessão e de papel**,
  não de modelo.

### Artigo II — Specification First · Cumpre

- A spec aprovada é a entrada; o SDQE não escreve a spec nem responde dúvidas (`docs/fluxo.md`,
  "O que o SDQE não faz").
- Ambiguidade vira alerta, e a IA nunca inventa exemplos para rebaixar um Critical (HUM-002).
  Valores de negócio ausentes não são inventados (prompt do Agente 2).
- Rastreabilidade: ID do critério no nome do teste (`agents/coverage_impact.py`) e revisão humana
  das asserções com hash (`sdqe rastrear`). O M0 do dashboard já registrou que o ID no nome é
  evidência experimental, não prova de conformidade.
- Com PRD, a comparação spec × PRD aponta omissão, contradição e acréscimo sem respaldo.

### Artigo III — Test Specification First · Parcial

- Existem as etapas 3 (geração), 4 (`ciclo`, Agente 3) e 5 (`qualificar`, `mutar`, `mutar-spec`).
- **Falta a etapa 2 como artefato próprio.** Hoje o Agente 2 gera, no mesmo passo, o código do
  teste, o plano por critério, o roteiro manual e a proposta de classificação. A revisão humana
  (`sdqe aprovar`) acontece **depois** da geração e só cobre automático × manual.
- O roteiro manual já é uma semente de Test Specification comum a manual e automático.
- Roadmap: P1 — Test Specification.

### Artigo IV — Estratégia de testes · Falta

- Não há classificação do comportamento (feliz, alternativo, negativo, erro, limite, regra,
  transição de estado) nem do nível (unitário, componente, integração, API, E2E). A única
  dimensão é `automatico` × `manual`.
- Não há testes não funcionais nem exploratórios. As integrações são `python-pytest` e
  `node-test` (`src/sdqe/adapters/`).
- A 0.2.0 acrescenta `feasibility` (manual, automatizável, dependente de infraestrutura/dados…),
  que ajuda a decidir a estratégia, mas não é a classificação pedida.
- Roadmap: P1 — Test Specification e Test Recommendations.

### Artigo V — Autoridade humana · Parcial

Cumpre:
- Todo ato humano tem comando próprio e registro com autor, data e hash: `aprovar`,
  `aprovar-testes`, `aprovar-suite`, `revisar-falha`, `rastrear`. `--motivo` é obrigatório ao
  corrigir uma proposta e ao revisar uma falha.
- Teste experimental não é promovido sozinho: a escada é experimental → qualificada → aprovado
  por pessoa → oficial (`coverage_impact.py:168`), e o teste experimental do CA-003 não foi
  promovido (HUM-004).
- No processo da 0.2.0, decisão do Tony enviada "como proposta" fica HD pendente, e só vira HUM
  com confirmação explícita (`docs/releases/0.2.0/DECISIONS.md`).

Falta:
- **`--por` é texto livre.** Qualquer agente que rode o CLI pode escrever o nome de uma pessoa.
  O registro não distingue ato humano de ato automatizado. Isso é a lacuna mais direta em relação
  a "nenhum agente pode fabricar ou simular uma aprovação humana".
- **Contestação de Critical não existe na `main`.** O único caminho é corrigir a spec ou registrar
  uma decisão `DEC-xxx` vinculada (`docs/fluxo.md`) e rodar de novo.
- **Reclassificação de severidade não existe** em nenhuma branch. HUM-002 e HUM-010 mantêm a
  severidade e mudam só o escopo do bloqueio.
- "Exceção autorizada ≠ comprovação": no PR #7, a decisão humana marca a obrigação com
  `decision_origin = "reaproveitada"` e o motivo `decisao_humana`. Não encontrei no
  `indicators.v1` uma marca que separe "liberado por exceção" de "liberado pela análise".

### Artigo VI — Bloqueios proporcionais · Parcial na `main`, quase completo no PR #7

`main`:
- Um Critical bloqueia **o critério** que ele aponta; os critérios independentes seguem
  (`blocked_sets`, `src/sdqe/agents/spec_analyzer.py:872`). Lacuna semântica sem critério
  apontado não bloqueia os demais (pedido de 04/12).
- Mas severidade e bloqueio ainda são a mesma coisa: todo Critical bloqueia. Não há testabilidade
  separada.
- Cobertura parcial é estado próprio (`completa`, `parcial`, `sem_cobertura`, `indeterminada`;
  HUM-002), e `--exigir-oficial` reprova cobertura que não é oficial.

PR #7 (0.2.0):
- Quatro dimensões separadas por obrigação: `severity`, `testability`, `decision`, `feasibility`
  (REQ-07, HUM-010). Critical bloqueia só as obrigações atingidas. Divergência material do revisor
  vai para `pendente_revisao` (REQ-10.3). Critério parcial nunca conta como integral (REQ-09.4).

"Não impedir o desenvolvimento pelo SDD": o fluxo já deixa o time implementar os critérios
liberados enquanto o resto é esclarecido (`docs/fluxo.md`). O ponto de atrito é o código de saída
`1` quando há Critical (`src/sdqe/cli.py:7`, motivo `critical_bloqueio`): se um CI usar o SDQE como
gate, ele bloqueia a entrega. É o que o Advisory Mode resolve (seção 5).

### Artigo VII — Evidências acima de opiniões · Cumpre

- Teste que falha ou não executa exige mensagem; sucesso global só com tudo executado e aprovado,
  e o contrato rejeita um sucesso incoerente (RF03.2 e RF03.3).
- Métrica não medível é "não medido", nunca 100%; Indeterminado e Não medido ficam fora do
  denominador (HUM-002, HUM-004).
- Mutação com tempo esgotado fica sem classificação e a execução é incompleta, código 2 (HUM-001).
- Origem dos dados `real`, `simulado` ou `nao_declarada` no run e no `indicators.v1`
  (`src/sdqe/contracts/models.py:22`, `contracts/indicators.py:23`).
- Integridade das evidências do `indicators.v1` por hash (`src/sdqe/indicadores/integridade.py`),
  e as regras do dashboard: sem pontuação sem evidência, N/A em vez de 0%/100%, falha crítica não
  mascarada por média.

### Artigo VIII — Qualificação dos testes · Cumpre quase tudo

- Mutation Testing (`sdqe mutar`), Specification Mutation Testing (`sdqe mutar-spec`), escada de
  qualificação com repetições para estabilidade (`sdqe qualificar --repeticoes`), cobertura tirada
  das asserções e revisão humana delas (`sdqe rastrear`).
- Sem meta mínima de Mutation Score (decisão de 04/12). O artigo pede avaliação, não meta, então
  não há conflito.
- Falta medir a "independência da implementação": nada verifica se um teste repete o
  comportamento do código em vez do critério. Spec Mutation cobre parte disso.

### Artigo IX — Qualidade baseada em risco · Falta

- Não existe modelo de risco nem política que reduza validação manual com base em evidência.
  O Golden Dataset e o benchmark medem o próprio SDQE, não o risco do produto avaliado.
- Roadmap: P2 — Risk-Based Quality Gates.

### Artigo X — Segurança e isolamento · Cumpre, com ressalvas

- Isolamento estrito por padrão e versões validadas do CLI (HUM-005; `src/sdqe/llm/isolamento.py`,
  com `DISABLE_TELEMETRY=1`); `sdqe diagnosticar` verifica o isolamento com sonda sintética.
- OAuth da conta é o mecanismo padrão; nenhuma chave de API é exigida (`docs/mudancas-0.1.1.md`,
  `docs/validacao-isolamento-cli.md`).
- Segredos mascarados (`src/sdqe/redaction.py`); na 0.2.0, conteúdo do documento vai ao modelo
  como dado e tentativa de instrução vira achado (REQ-17).
- O manifest registra o modelo pedido (`model_requested`) e os modelos que efetivamente
  responderam (`models_effective`), com tokens e custo (`contracts/models.py:632-635`).
- Ressalva: a validação de OAuth corporativo/SSO (V8 em `docs/roteiro-validacao-corporativa.md`)
  ainda não foi feita.

### Artigo XI — Evolução contínua · Cumpre por processo

- `scripts/verificar.sh` (ruff, mypy strict, pytest com cobertura ≥ 90%, HUM-007) e CI.
- Decisões documentadas: `docs/decisoes-de-implementacao.md` (origem de cada decisão) e, na 0.2.0,
  `DECISIONS.md` com HUM, HD e DEC, além de TDD com evidência de vermelho.
- Não há proteção técnica do texto constitucional (por exemplo, CODEOWNERS exigindo revisão do
  Tony em `docs/constituicao/`). Hoje vale só a regra de não fazer merge sem ele.
- A frase final ("estabilidade… precede a expansão") é coerente com o NO-GO mantido na 0.2.0.

## 3. Conflitos com decisões já tomadas

| # | Constituição | Decisão existente | Natureza | Proposta |
| --- | --- | --- | --- | --- |
| C-1 | V: "reclassificação de severidade deve preservar a classificação original…" | HUM-002 (subjetivo sem definição é Critical) e HUM-010 (manter Critical, mudar só o escopo do bloqueio) | Tensão. A Constituição admite rebaixar severidade; as decisões só admitem mudar o bloqueio. | Tony decide se "contestar um Critical" muda a **decisão** (coerente com HUM-010) ou também a **severidade**. Recomendo a primeira para o hackathon. |
| C-2 | V: "nenhum agente pode fabricar ou simular uma aprovação humana" | `--por` livre em todos os comandos humanos | Lacuna técnica, não decisão | Registrar a origem do ato (terminal interativo × processo) e tratar como "não verificado" o que vier sem confirmação. Pós-hackathon. |
| C-3 | VI: "severidade, testabilidade e decisão são dimensões distintas" | Na `main`, Critical ⇒ bloqueio; separação só no PR #7 (HUM-010), que está NO-GO | A `main` não cumpre até a 0.2.0 entrar | Nenhuma mudança antes do hackathon (estabilidade). Registrar como dívida conhecida. |
| C-4 | VI: "não deve impedir o desenvolvimento pelo SDD" | Código de saída 1 com Critical (`cli.py`) | Atrito só quando o SDQE vira gate de CI | Advisory Mode (seção 5). |
| C-5 | I e VIII: independência da implementação | HUM-013 (revisor com o mesmo modelo); gerador vê o código | Tensão leve: independência de sessão, não de modelo | Explicitar no texto o que "independente" significa (sugestão S-3). |
| C-6 | III: Test Specification revisada **antes** da implementação dos testes | `docs/fluxo.md`: geração e depois aprovação da classificação | Lacuna de fluxo | P1, como já previsto. |

Não encontrei conflito com: mutação com tempo esgotado (HUM-001), "não medido" (HUM-002/004),
documentos de projeto sem autoridade automática (HUM-003), isolamento e OAuth (HUM-005),
cobertura de 90% (HUM-007), reuso só de decisão humana (HUM-011) e regras do dashboard (M0).

## 4. Sugestões de ajuste do texto (dependem do Tony, Artigo XI)

- **S-1 (Art. V):** dizer que a contestação de um Critical muda a decisão de bloqueio e mantém a
  severidade original; a reclassificação de severidade, quando houver, é um ato separado, com a
  classificação original preservada.
- **S-2 (Art. VI):** "Um Critical deve afetar os critérios **ou obrigações** efetivamente
  comprometidos", alinhado à 0.2.0 (bloqueio por obrigação, HUM-010).
- **S-3 (Art. I):** definir "independente" como sessão isolada, sem acesso ao raciocínio de quem
  implementou e com resultado esperado tirado só da spec, sem exigir modelo diferente (HUM-013).
- **S-4 (Art. X):** citar as decisões que já concretizam o artigo (HUM-005 e a validação de
  isolamento) e escrever "modelos efetivamente utilizados", como o manifest já registra.
- **S-5 (seção 3):** a mensagem não trouxe o diagrama da visão arquitetural; o arquivo
  `ROADMAP.md` deixa a seção com o texto e uma nota. O README tem `docs/assets/architecture.svg`
  (arquitetura atual, não a futura).
- **S-6 (cabeçalho):** com status "Proposta para aprovação", a versão poderia ser 1.0.0-rc até a
  aprovação; ao aprovar, registrar data e decisão (HUM-0xx).

## 5. P0 do hackathon (07/12): Human Override × Advisory Mode

### O que já existe

**Human Override**
- `main`: nada além do caminho manual de `docs/fluxo.md` (corrigir a spec ou registrar `DEC-xxx`
  com Responsável e Resposta, e rodar de novo). Esse caminho já preserva histórico no git.
- PR #7: `sdqe decidir PERGUNTA --versao V --obrigacao OB=liberado|bloqueado --por P [--nota]`
  (`src/sdqe/cli.py:229`, `src/sdqe/semantica/reuso.py`). Cobre "contestar", "registrar decisão"
  e "retomar validação parcial": a decisão fica presa à versão da pergunta e ao hash do critério,
  das fontes, da configuração, do prompt e do modelo; no próximo `ciclo` as obrigações liberadas
  recebem testes e o critério é reagregado. A severidade original não é alterada.
- Lacunas do `decidir` frente ao P0: justificativa opcional (`--nota`); `--por` livre; sem marca
  de "exceção" no `indicators.v1`; não existe na `main`; depende de toda a 0.2.0 (1309 testes,
  candidata NO-GO, HD-07..09 e HD-11 pendentes, 13 casos reservados sem revisão).

**Advisory Mode**
- Nenhum modo consultivo no `ciclo`. Há um precedente: `sdqe diagnosticar --avisar` (só informa e
  sai com 0, sem liberar o envio de dados).
- Sem mudar o núcleo, o efeito já é obtido no CI: rodar `sdqe ciclo` num job com
  `continue-on-error: true` e publicar `.sdqe/runs/` como artefato. O resultado e os motivos
  (`critical_bloqueio`, `etapa_incompleta`…) continuam visíveis, e a entrega não é bloqueada.

### Decisão

**Tony escolheu em 05/12/2026 18:20 UTC: Advisory Mode pelo CI, sem mexer no núcleo.** Modelo de
workflow e validação em `MODO-CONSULTIVO.md` e `exemplos/ci/sdqe-consultivo.yml`.

### Recomendação (como foi apresentada)

**Seguir o Advisory Mode para o hackathon, sem mexer no núcleo, e deixar o Human Override para
logo depois do evento, sobre o `decidir` da 0.2.0.**

Motivos:
1. A Constituição põe estabilidade antes de funcionalidade, e o P0 de estabilidade pede evitar
   regressões às vésperas do evento. A `main` está com CI verde; o Human Override real só existe
   numa candidata NO-GO.
2. Portar o `decidir` para a `main` em dois dias traria código novo para o núcleo sem as
   dependências dele (obrigações, perguntas versionadas, chave de reuso).
3. O Advisory por configuração de CI não muda nenhum resultado: Critical continua Critical,
   critério bloqueado continua sem teste, execução incompleta continua incompleta. Só a entrega
   deixa de ser barrada. Isso cumpre os Artigos VI e VII sem tocar em decisões aprovadas.
4. Durante o evento, uma contestação humana pode seguir o caminho já documentado (`DEC-xxx` com
   Responsável e Resposta), que preserva autoria e histórico no git.

Se o Tony preferir um modo consultivo no próprio CLI (por exemplo `sdqe ciclo --consultivo`,
saindo com 0 quando o motivo for só de qualidade e registrando `modo: consultivo` no manifest),
é uma mudança pequena no núcleo, mas ainda é mudança no núcleo: depende da autorização dele.

Depois do hackathon, para o Human Override cumprir o P0 e o Artigo V: tornar a justificativa
obrigatória, marcar a liberação como exceção no `analysis.json` e no `indicators.v1` (nunca como
cobertura), registrar a origem do ato humano e decidir a C-1.

## 6. Constituição 1.1.0 (diretriz de 06/12/2026 20:52 UTC, CONST-003)

Mapa dos princípios da seção 3 da diretriz contra o texto 1.0.0 e contra o que o SDQE já faz.
"Texto 1.0.0" diz se o princípio já estava escrito; "Situação no SDQE" usa a legenda acima.

| Princípio da diretriz | Texto 1.0.0 | Onde ficou na 1.1.0 | Situação no SDQE (main `d6c3aca` + branch do M4.0) |
| --- | --- | --- | --- |
| 3.1 Independência tecnológica e organizacional | Não (Art. I é sobre o processo de desenvolvimento) | Art. XII (novo) | **Parcial.** Adaptadores Python/pytest, Node/node:test e `comando` genérico (`docs/guia.md`); tecnologias validadas com evidência: só Python e TypeScript (demos). Um único provedor de IA implementado (Claude CLI, Art. X); a independência de provedor é arquitetural, não suporte comprovado. |
| 3.2 Separação de responsabilidades | Não | Art. XIII (novo) | **Cumpre.** Núcleo calcula (`src/sdqe/indicadores/`), contrato `indicators.v1`, painel só copia campos (spec M3, RF-000; M4.0 RF-011). |
| 3.3 Integridade e rastreabilidade | Em parte (Art. VII: evidência para toda declaração) | Art. XIV (novo) | **Cumpre.** Evidências por id com artefato e ponteiro, `--verificar` (RF-008/RF-017), aviso de integridade no painel (hardening do M3) sem confundir com hash. |
| 3.4 Transparência epistemológica | Em parte (Art. VII: simulado, ausência ≠ aprovação, indeterminado) | Complemento do Art. VII | **Cumpre quase tudo.** `inferred`, `data_origin`, availability/freshness, `falha_em_investigacao` ≠ `nao_conforme_confirmado`, "Possível lacuna nos testes" para sobreviventes. "Hipótese" não é um estado próprio do contrato; hoje aparece como `probable_origin` (inferido). |
| 3.5 Autoridade humana | Em parte (Art. V) | Complemento do Art. V | **Cumpre por regra e processo.** `decidir`/`aprovar` são atos humanos (CONGELAMENTO, Art. V); registros inválidos não valem (M4.0 RF-013). A pessoa não é autenticada (D-HO-03). |
| 3.6 Independência de CI/CD | Não | Art. XII (novo) | **Cumpre.** Todo comando roda local; CI é exemplo opcional (`exemplos/ci/`). O painel ainda é montado por `node scripts/build.mjs` (M5 traz `sdqe painel`). |
| 3.7 Privacidade e segurança | Em parte (Art. X: proteção de informações corporativas) | Complemento do Art. X | **Parcial.** Isolamento do CLI e nenhuma publicação automática; o M4.0 passa a copiar mensagens de erro, trechos de código e textos de spec para o documento (riscos em `docs/dashboard/m4/m4.0/riscos-exposicao.md`). |
