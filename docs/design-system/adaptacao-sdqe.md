# Adaptação visual: AdminLTE 4 para o Dashboard SDQE (M2.2)

Status: **aprovada pelo Tony em 04/12/2026 23:10 UTC** (Overview SDQE, padrões de estado e catálogo
Components, com os gráficos dos cards). As decisões gerais foram aprovadas antes, em 04/12/2026
(AdminLTE 4 como referência, cores do SDQE, Quality Gate em destaque, seis atalhos,
sete indicadores do M1, filtros no hash, padrões de estado). Esta versão aplica os nove ajustes
obrigatórios daquela aprovação e mostra o resultado em páginas que abrem no navegador:

| Página | O que é |
|---|---|
| [`assets/sdqe/index.html`](../../design-system/adminlte-design-system/assets/sdqe/index.html) | Overview SDQE com dados simulados |
| [`assets/sdqe/estados.html`](../../design-system/adminlte-design-system/assets/sdqe/estados.html) | padrões de estado que o documento simulado não exercita |
| [`design-system.html`](../../design-system/adminlte-design-system/design-system.html) | catálogo: Overview do AdminLTE, Components, Overview SDQE e Estados SDQE |

Isto **não** é o M3. As páginas são HTML estático escrito à mão para aprovação visual; o
Overview de verdade (TypeScript, rotas, leitura de qualquer documento) é o M3, e o comando
`sdqe painel` é o M5.

Cada decisão diz se é **extraída** (vem do AdminLTE sem mudança), **adaptada** (vem do AdminLTE
com outro valor ou outro uso) ou **nova** (não existe no AdminLTE).

## 1. Princípios

1. **Hub de investigação.** O Overview responde "onde olhar primeiro". Cada atalho e cada card
   leva ao relatório do indicador (M4) com o filtro no hash da URL.
2. **O frontend só lê `indicators.v1`.** Valor, classificação, contagens, motivos e gate vêm
   prontos do documento. O frontend escolhe campos e mostra; não soma, não divide, não
   reclassifica. Todo número exibido é um campo do documento (seção 6).
3. **Nenhum estado só por cor.** Todo estado tem texto e ícone, e eixos diferentes usam canais
   visuais diferentes (seção 4).
4. **Ausência de medida é N/A com motivo.** Nunca "Nenhum", nunca 0 no lugar de uma medida que
   não existe (seção 3.4).
5. **Dado simulado sempre identificado.** Faixa no topo da página e ribbon "Simulado" em cada
   card cujo `data_origin` é `simulado`.

## 2. Contrato: identificadores reais

O Overview confere os três identificadores antes de mostrar qualquer coisa e recusa outro
documento. Valores tirados de `docs/schemas/indicators.v1.schema.json` e da saída do núcleo
0.1.3:

| Campo ou nome | Valor | O que é |
|---|---|---|
| `kind` | `"indicators"` | tipo do documento |
| `schema_version` | `"1.0"` | versão do formato do documento |
| `indicators_version` | `"indicators.v1"` | versão do conjunto de indicadores e regras |
| `$id` do schema | `"sdqe/indicators/1.0"` | identificador do schema JSON (draft 2020-12, sem a palavra `$schema`) |
| `indicators.v1` | nome do contrato | nome usado na documentação e no arquivo do schema |

A versão anterior desta proposta e o exemplo da especificação do M1 citavam
`indicators_version = "1.0.0"`. Esse valor não existe no núcleo atual e foi corrigido.

## 3. Overview

```
┌ barra lateral ┐┌──────────────────────────────────────────────────────────────┐
│ SDQE          ││ Overview · as_of · gerador · contrato        SDQE / Overview │
│ Overview      ││ [faixa listrada] Dados simulados (project.data_origin)       │
│ RELATÓRIOS    │├──────────────────────────────────────────────────────────────┤
│ (M4)          ││ QUALITY GATE  [escudo] Reprovado · perfil · código · run_id  │
│ Quality Rep.  ││ motivos (gate.reasons) com os itens           Abrir o gate → │
│ Traceability  │├──────────────────────────────────────────────────────────────┤
│ Test Exec.    ││ PONTOS DE ATENÇÃO: seis small-box sólidos, 3 por linha       │
│ Spec Mutation │├───────────────────┬───────────────────┬──────────────────────┤
│ Change Impact ││ Spec Quality      │ Req. Coverage     │ Spec Compliance      │
│ Quality Gate  │├───────────────────┼───────────────────┴──────────────────────┤
│               ││ Test Pass Rate    │ MUTAÇÃO  Code     │  Specification       │
│               │├───────────────────┴──────────────────────────────────────────┤
│               ││ Situação dos dados (snapshot)                                │
└───────────────┘└──────────────────────────────────────────────────────────────┘
```

### 3.1 Quality Gate em destaque (adaptado do callout)

Card de largura total no topo, com borda esquerda de `.5rem`, ícone de 3rem e o status em
1,75rem. Mostra `quality_gate.gate.status`, `gate.profile`, `gate.code`,
`quality_gate.source.run_id` e cada motivo de `gate.reasons` (`code`, `artifact` e os `items`
como selos em fonte mono).

| `gate.status` | Ícone | Callout | Forma |
|---|---|---|---|
| `aprovado` | `bi-shield-check` | success | borda sólida |
| `reprovado` | `bi-shield-x` | danger | borda sólida |
| `incompleto` | `bi-shield-exclamation` | warning | borda tracejada |

### 3.2 Pontos de atenção: small-box original do AdminLTE (ajuste 1)

Os seis atalhos usam o **small-box original** (fundo sólido, número grande, ícone de fundo,
rodapé com link), sem mudança de forma (**extraído**). A cor do fundo é a classificação do
indicador ligado ao atalho:

| `classification` do indicador | Fundo | Texto |
|---|---|---|
| `critico` | `text-bg-danger` | branco (4,5:1 ou mais, conferido pelo axe) |
| `atencao` | `text-bg-warning` | escuro, como o AdminLTE já faz |
| `adequado` | `text-bg-success` | branco |
| `null` (sem classificação) ou indicador sem medida | `text-bg-secondary` | branco |

Além da cor, cada atalho tem o selo da classificação com ícone e texto, e o rodapé diz para
onde vai. Os números vêm de `counts`, sem somar:

| Atalho | Indicador | Número principal | Linha de apoio | Filtro (M4) |
|---|---|---|---|---|
| Problemas na especificação | `specification_quality` | `counts.alerts` | `counts.blocked`, primeiro motivo | `#/qualidade?tipo=alerta` |
| Critérios sem cobertura | `requirement_coverage` | `counts.without_test` | `counts.partial`, motivo crítico com o critério | `#/rastreabilidade?estado=sem_teste` |
| Problemas de conformidade | `specification_compliance` | `counts.nao_conforme_confirmado` | `counts.falha_em_investigacao` e `counts.nao_verificado`, **separados** | `#/qualidade?conformidade=...` |
| Falhas na execução de testes | `test_pass_rate` | `counts.falhou` | `counts.nao_executou`; "falha de teste ainda não é defeito confirmado" | `#/execucao?estado=falhou` |
| Mutantes de código sobreviventes | `code_mutation_score` | `counts.survived` | "Lacuna nos testes, não defeito confirmado"; atualidade | `#/qualidade?mutante=Survived` |
| Mutantes de especificação sobreviventes | `specification_mutation_score` | `counts.survived`, ou N/A (3.4) | motivo; atualidade | `#/mutacao-spec?estado=Survived` |

A versão anterior propunha contar alertas por severidade. O documento não traz essa contagem
(teria de ser calculada a partir de `items`), então o atalho mostra só `counts.alerts` e a
divisão por severidade fica para o relatório.

### 3.3 Cards de indicador: card-outline com fundo neutro (ajuste 2)

Os indicadores percentuais usam o `card card-outline` do AdminLTE (**extraído**): fundo neutro
do corpo, borda superior de 3px na cor da classificação. Anatomia:

1. Título (`label`) e ribbon "Simulado" quando `data_origin = simulado`.
2. Selo da classificação com ícone e texto (cor `*-emphasis`, que passa em contraste).
3. Valor: `metric.display`, exatamente como vem.
4. Linha de apoio: `metric.numerator` de `metric.denominator` e as `secondary_metrics`.
5. Marcadores de disponibilidade e atualidade (e de inferência quando houver).
6. Lista dos motivos (`reasons[].message`), com o tipo de problema (3.5).
7. Rodapé: "Abrir relatório" (M4).

**Gráficos (Chart.js, tema do AdminLTE).** Cada card mostra um gráfico só com chaves de
`counts` que se excluem entre si, com o número de cada parte na legenda (texto, não só cor).
Chaves que se sobrepõem (`reviewed`, `eligible`, `total`) ficam fora do gráfico. Indicador sem
medida (`counts = {}`) não tem gráfico; o card mostra N/A e o motivo.

| Card | Tipo | Partes (`counts`) |
|---|---|---|
| Requirement Coverage | barra empilhada | `covered`, `partial`, `without_test`, `blocked`, `manual`, `not_measured` |
| Specification Compliance | barra empilhada | `conforme`, `conforme_parcial`, `indicio_conformidade`, `falha_em_investigacao`, `nao_conforme_confirmado`, `nao_verificado` |
| Test Pass Rate | rosca | `passou`, `falhou`, `nao_executou` (testes automáticos) |
| Code e Specification Mutation Score | barra empilhada | estados dos mutantes (abaixo) |
| Specification Quality | sem gráfico | `criteria`, `blocked` e `alerts` não são partes de um todo |

Gráfico de tendência entre execuções não entra no Overview: o documento `indicators.v1` é uma
fotografia de uma execução. A tendência pede vários documentos (relatórios do M4) ou um
histórico no contrato, que dependeria de aprovação.

**Família de mutação.** Code Mutation Score e Specification Mutation Score ficam juntos dentro
de um quadro "Mutação" (**novo**), com a mesma anatomia, o subtítulo "Código" ou
"Especificação", um gráfico de barra empilhada com os estados dos mutantes (de `counts`, na
ordem do núcleo: Killed, Survived, Equivalent, Invalid, Indeterminado, Não medido, Sem
classificação; cada rótulo da legenda traz o número) e a lista `mismatched_inputs` quando o
indicador está desatualizado.

### 3.4 N/A com motivo (ajuste 3)

Regra: quando `metric.value` é `null`, ou `availability` é `ausente`, `invalido` ou
`nao_aplicavel`, o valor é `metric.display` (que o núcleo já grava como `"N/A"`) e o motivo
aparece logo abaixo, em texto: `availability_reason.message` com o `code` em fonte mono. Nunca
"Nenhum", nunca 0.

| Caso no documento simulado | O que aparece |
|---|---|
| `specification_mutation_score`: disponível, `classification = null`, `metric.value = null` | small-box cinza "N/A" com "nenhum mutante Killed ou Survived"; card com "N/A" e "Motivo: ... (`sem_mutantes_pontuaveis`)" |
| `test_pass_rate.secondary_metrics[0]` (Manual Pass Rate) com `value = null` | "Manual Pass Rate: N/A (nenhum roteiro manual passou ou falhou)" |

Zero continua zero quando é medida: "0 alertas" e "Critérios bloqueados: 0" são contagens que
o núcleo mediu.

**Lacuna do contrato (não alterada).** Uma métrica secundária com valor nulo não aponta para o
seu motivo. Nesta proposta o motivo do Manual Pass Rate foi ligado à mão
(`reasons[0]`, código `sem_roteiros_executados`). No M3 isso vira uma tabela fixa no frontend
(nome da métrica → código do motivo); se o Tony preferir, a ligação pode entrar no contrato
numa versão futura, com aprovação.

### 3.5 Tipos de problema: confirmado, em investigação, sobrevivente (ajuste 4)

| Tipo | Origem no documento | Ícone e texto | Observação |
|---|---|---|---|
| Não conformidade confirmada | `counts.nao_conforme_confirmado`, item `nao_conforme_confirmado` | `bi-x-octagon-fill` "confirmada por pessoa" + selo `bi-person-check` Revisada | único que é defeito confirmado |
| Falha em investigação | `counts.falha_em_investigacao` | `bi-search` "Em investigação (não confirmada)" | teste falhou, sem revisão humana válida |
| Não verificado | `counts.nao_verificado` | texto "Não verificado" | sem evidência de conformidade |
| Teste que falhou | `test_pass_rate.counts.falhou` | `bi-x-octagon-fill` "teste automático falhou" | "falha de teste ainda não é defeito confirmado" |
| Mutante sobrevivente | `counts.survived` | `bi-bug` "Lacuna nos testes, não defeito confirmado" | mostra que o teste não pega a mudança; não prova defeito |

## 4. Padrões de estado

Todos aparecem em [`estados.html`](../../design-system/adminlte-design-system/assets/sdqe/estados.html),
com exemplos ilustrativos marcados como simulados e os códigos e mensagens reais do núcleo.

| Eixo | Campo | Canal visual |
|---|---|---|
| Classificação | `classification` | cor da borda superior ou do fundo, ícone e selo com texto |
| Disponibilidade | `availability` | estilo da borda e tratamento do valor |
| Atualidade | `freshness` | marcador com relógio |
| Origem | `data_origin` | ribbon, faixa no topo e marcador |
| Inferência | `metric.inferred`, `metric.bounds`, `items[].inferred_fields` | "≈" antes do valor, intervalo e sublinhado tracejado |
| Evidência | `items[].evidence_level` | selo no item |

| Estado | Ícone | Forma | Cor | Tipo |
|---|---|---|---|---|
| Adequado | `bi-check-circle-fill` | borda superior sólida | success | extraído |
| Atenção | `bi-exclamation-triangle-fill` | borda superior sólida | warning (`warning-text-emphasis` no texto) | extraído |
| Crítico | `bi-x-octagon-fill` | borda superior sólida | danger | extraído |
| Sem classificação (`null`) | `bi-dash-circle` | borda neutra | secondary | adaptado |
| Disponível | `bi-check2-circle` | marcador | neutro | novo |
| Incompleto | `bi-hourglass-split` | laterais e base tracejadas; a borda de cima mantém a classificação; valor e `bounds` mantidos | cinza | novo |
| Inválido | `bi-shield-x` | hachura diagonal, borda cinza, valor N/A, motivo | cinza, nunca vermelho | novo |
| Ausente (sem dados) | `bi-cloud-slash` | borda pontilhada, valor N/A, motivo | cinza | novo |
| Não se aplica | `bi-dash-circle` | valor N/A, motivo | cinza | novo; o núcleo 0.1.3 não produz este estado, a forma fica pronta |
| Atual / Desatualizado | `bi-clock` / `bi-clock-history` | marcador; `mismatched_inputs` no card | neutro / info | novo |
| Simulado | `bi-cone-striped` | ribbon "Simulado" e faixa listrada | warning | adaptado do ribbon |
| Real | `bi-database-check` | marcador | neutro | novo |
| Origem não declarada | `bi-question-diamond` | marcador contornado | secondary | novo |
| Inferido | `bi-lightbulb` | "≈", intervalo, sublinhado tracejado | info | novo |
| Revisada / Experimental | `bi-person-check` / `bi-flask` | selo | success-subtle / neutro | adaptado do badge |

Avisos da página inteira vêm de `snapshot` e ficam no quadro "Situação dos dados":
`snapshot.temporal.consistent`, `snapshot.completeness`, `snapshot.quality.by_classification`.
`snapshot.quality.unresolved_critical` e `snapshot.newer_failed_attempts` ficam no relatório
do Quality Gate (M4).

## 5. Identidade

| Token | Valor | Tipo | Motivo |
|---|---|---|---|
| Barra lateral | AdminLTE escura; texto `#94A3B8`, ativo `#F8FAFC` com fundo `rgba(56,189,248,.14)` e marcador `#38BDF8` à esquerda | adaptado | cores dos SVGs do SDQE |
| Marca | `docs/assets/logo.svg` e "SDQE" | adaptado | troca o logo do AdminLTE |
| `$primary` (tema claro) | `#0369A1` | adaptado | `#38BDF8` sobre branco tem 2,1:1 |
| Links e primário no escuro | `#38BDF8`, hover `#7DD3FC` | adaptado | identidade |
| Fundos do escuro | `#0D1117`, `#161B22`, `#11161D`; borda `#30363D` | adaptado | identidade |
| `$code-color` | `#9D174D` | adaptado | o rosa do Bootstrap (`#D63384`) tem 4,3:1 no fundo terciário e reprova no axe |
| Cores de status | as do Bootstrap | extraído | o AdminLTE já calibra |
| Fonte | Source Sans 3 Variable, local | extraído | sai do CDN |
| IDs, hashes, run_id, códigos | `.sdqe-mono`, pilha mono do Bootstrap | novo | identificadores legíveis |
| Raio, sombra, grid, espaçamento | os do AdminLTE | extraído | sem motivo para mudar |

## 6. Campos usados (ajuste 9)

Todo valor e todo estado das páginas tem o JSON Pointer no próprio HTML (`data-campo` e
`data-estado-de`). O validador `design-system/ferramentas/scripts/validar-navegador.mjs` abre a
página e confere cada um contra o documento simulado: **95 campos e 29 estados, todos iguais**
nos temas claro e escuro. Nenhum campo fora do contrato é usado.

Chaves de `counts` conferidas no núcleo 0.1.3:

| Indicador | `counts` |
|---|---|
| `specification_quality` | `criteria`, `blocked`, `alerts` |
| `requirement_coverage` | `covered`, `partial`, `without_test`, `blocked`, `manual`, `not_measured`, `reviewed`, `eligible` |
| `specification_compliance` | `conforme`, `conforme_parcial`, `falha_em_investigacao`, `indicio_conformidade`, `nao_conforme_confirmado`, `nao_verificado`, `total` |
| `test_pass_rate` | `passou`, `falhou`, `nao_executou`, `total`, `without_criterion`, `manual_passou`, `manual_falhou`, `manual_pendente` |
| `code_mutation_score`, `specification_mutation_score` | `killed`, `survived`, `invalid`, `equivalent`, `indeterminate`, `not_measured`, `unclassified`, `total` |
| `quality_gate` | sem `counts`; status em `gate` |

Indicador sem medida tem `counts = {}`; nesse caso o atalho mostra N/A e o motivo, não 0.

## 7. Dados simulados

`assets/sdqe/dados/indicators.v1.simulado.json` é a **saída real** do `sdqe indicadores` 0.1.3
sobre uma cópia de `exemplos/demo-estoque-python` (cujo `data_origin` já é `simulado`), com
dois defeitos injetados no código (`quantidade < estoque` e frete grátis com `valor >= 100`) e
revisões humanas feitas por uma "Revisora simulada". Nada foi escrito à mão no documento.
O build valida o documento (identificadores, schema e `data_origin = simulado` no projeto e em
todos os indicadores) antes de gravar `dados.js`.

Os exemplos de `estados.html` para estados que o documento não exercita (Inválido, Ausente,
Incompleto, Aprovado, Real, Inferido) são ilustrativos, marcados como simulados, e usam códigos
e mensagens reais do núcleo.

## 8. Telas (M4, não implementadas)

| Tela | Origem no documento |
|---|---|
| Quality Report | `specification_quality`, `specification_compliance`, `code_mutation_score` |
| Traceability Matrix | `requirement_coverage.items`, `evidence` |
| Test Execution Report | `test_pass_rate.items`, `source`, `runs` |
| Specification Mutation Report | `specification_mutation_score.items` |
| Change Impact Report | `critical_history`, `resolution`, `latest_attempt` |
| Quality Gate | `quality_gate.gate`, `snapshot` |

## 9. Aprovação

Aprovados em 04/12/2026: Overview SDQE (`assets/sdqe/index.html`), padrões de estado
(`assets/sdqe/estados.html`) e a aba Components do catálogo. O M3 começa só com autorização.
