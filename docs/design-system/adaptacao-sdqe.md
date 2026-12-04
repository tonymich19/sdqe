# Proposta de adaptação visual: AdminLTE 4 para o Dashboard SDQE (M2.1)

Status: **proposta para aprovação**. Nada desta página está implementado. A base extraída
está em [`design-system/adminlte-design-system/`](../../design-system/adminlte-design-system/README.md).

Cada decisão abaixo diz se é **extraída** (vem do AdminLTE sem mudança), **adaptada** (vem
do AdminLTE com outro valor ou outro uso) ou **nova** (não existe no AdminLTE).

## 1. Princípios

1. **Hub de investigação.** O Overview responde "onde olhar primeiro". Cada card leva ao
   relatório do indicador já filtrado nos pontos que pedem atenção.
2. **O frontend só lê `indicators.v1`.** Valor, classificação, contagens, motivos e gate vêm
   prontos do documento. O frontend filtra, ordena e mostra; não soma, não divide, não
   reclassifica. Onde o documento traz uma contagem (`counts`), o número exibido é ela.
3. **Nenhum estado só por cor.** Todo estado tem texto e ícone, e os eixos diferentes usam
   canais visuais diferentes (seção 4).
4. **Dado simulado sempre identificado.** Qualquer tela ou exemplo com dado que não veio de
   uma execução real leva a marca "Dados simulados".

## 2. Identidade

A identidade do SDQE já existe nos SVGs do README (`docs/assets/*.svg`): fundo `#0D1117` e
`#161B22`, bordas `#30363D`, destaque azul-céu `#38BDF8`, verde `#16A34A`, texto secundário
`#94A3B8`. A proposta leva essa identidade para o "cromo" do painel (barra lateral, marca,
links) e mantém a paleta de status do Bootstrap, que o AdminLTE já calibra para contraste.

| Token | Valor proposto | Tipo | Motivo |
|---|---|---|---|
| Barra lateral | fundo `#161B22`, borda `#30363D`, texto `#94A3B8`, item ativo `#38BDF8` | adaptado | identidade do SDQE; `#38BDF8` sobre `#161B22` tem contraste 8,1:1 |
| Marca | logo do SDQE (`docs/assets/logo.svg`) e "SDQE" | adaptado | troca o logo do AdminLTE |
| `--bs-primary` (links e botões no tema claro) | `#0369A1` | adaptado | `#38BDF8` sobre branco tem 2,1:1 e reprova; `#0369A1` tem 5,9:1 e é da mesma família |
| Primário no tema escuro | `#38BDF8` | adaptado | 8,1:1 sobre o fundo escuro do SDQE |
| Fundo do conteúdo | claro: `#fff` e `#f8f9fa`; escuro: `#0D1117` e `#161B22` | adaptado | tema escuro passa a usar as cores do SDQE |
| Cores de status | success `#198754`, warning `#ffc107`, danger `#dc3545`, secondary `#6c757d`, info `#0dcaf0` | extraído | já usadas pelo AdminLTE; texto pequeno usa as variações `-text-emphasis` |
| Fonte do texto | Source Sans 3 Variable, empacotada localmente | extraído | mantém o AdminLTE; deixa de vir do CDN |
| Fonte de IDs, hashes e run_id | pilha mono do sistema (`ui-monospace`, `SFMono-Regular`, `Menlo`, `Consolas`) | nova | os SVGs do SDQE já usam mono para identificadores |
| Raio, sombra, grid, espaçamento | os do AdminLTE (README da extração) | extraído | sem motivo para mudar |

## 3. Overview: o hub de investigação

Esboço da ordem dos blocos (largura `lg` ou maior):

```
┌ barra lateral ┐┌──────────────────────────────────────────────────────────────┐
│ SDQE          ││ Overview · execução de referência · as_of · gerador · origem │
│ Overview      │├──────────────────────────────────────────────────────────────┤
│ Qualidade     ││ QUALITY GATE  [ícone] Reprovado · perfil oficial             │
│ Rastreab.     ││ motivos do gate (gate.reasons)               Abrir o gate →  │
│ Execução      │├──────────────────────────────────────────────────────────────┤
│ Mutação spec  ││ PONTOS DE ATENÇÃO (seis atalhos com contagem e filtro)       │
│ Impacto       │├───────────────────┬───────────────────┬──────────────────────┤
│ Quality Gate  ││ Qualidade da spec │ Cobertura de req. │ Conformidade à spec  │
│               │├───────────────────┼───────────────────┴──────────────────────┤
│               ││ Taxa de aprovação │ MUTAÇÃO  Código  │  Especificação        │
│               │├───────────────────┴──────────────────────────────────────────┤
│               ││ Situação dos dados: completude, consistência temporal,       │
│               ││ críticos não resolvidos, tentativas mais novas que falharam  │
└───────────────┘└──────────────────────────────────────────────────────────────┘
```

### 3.1 Quality Gate em destaque

Card de largura total no topo (**adaptado** do callout com borda esquerda grossa). Mostra
`quality_gate.gate.status` (aprovado, reprovado ou incompleto) com ícone grande e texto,
`gate.profile`, os motivos de `gate.reasons` e o link para a tela do Quality Gate.

| `gate.status` | Ícone | Texto | Cor da borda |
|---|---|---|---|
| aprovado | `bi-shield-check` | Aprovado | success |
| reprovado | `bi-shield-x` | Reprovado | danger |
| incompleto | `bi-shield-exclamation` com borda tracejada | Incompleto | warning |

### 3.2 Pontos de atenção (os seis filtros)

Uma faixa de seis atalhos (**adaptado** do info-box). Cada um mostra o número tirado de
`counts` do indicador, sem somar, e abre o relatório com o filtro aplicado. Quando a contagem
é zero, o atalho aparece neutro com "Nenhum".

| Atalho | Indicador | Número exibido (`counts`) | Filtro aplicado nos `items` | Tela |
|---|---|---|---|---|
| Problemas na especificação | `specification_quality` | `alerts` e `blocked`, lado a lado | `kind = alerta`, por severidade (Critical, Warning, Info) | Quality Report |
| Critérios sem cobertura | `requirement_coverage` | `without_test` (e `partial` ao lado) | `state = sem_teste` (opcional `coberto_parcial`) | Traceability Matrix |
| Problemas de conformidade | `specification_compliance` | `nao_conforme_confirmado`, `falha_em_investigacao`, `nao_verificado`, separados | `state` em um desses três | Quality Report |
| Falhas na execução de testes | `test_pass_rate` | `falhou` (e `nao_executou` ao lado) | `state = falhou` | Test Execution Report |
| Mutantes de código sobreviventes | `code_mutation_score` | `survived` | `state = Survived` | Quality Report, seção de mutação |
| Mutantes de especificação sobreviventes | `specification_mutation_score` | `survived` | `state = Survived` | Specification Mutation Report |

O filtro vai na URL (por exemplo `#/rastreabilidade?estado=sem_teste`), para que o link possa
ser copiado e aberto offline.

### 3.3 Cards dos indicadores

Anatomia (**adaptada** do small-box com o `card-outline` do AdminLTE: borda superior de 3px
na cor da classificação, fundo claro em vez de fundo sólido colorido):

1. Rótulo (`label`) e selo da classificação (ícone e texto).
2. Valor grande: `metric.display`, exatamente como vem.
3. Linha de apoio: `metric.numerator` de `metric.denominator`, quando existirem.
4. Fila de marcadores: disponibilidade, atualidade, origem dos dados, inferência.
5. Rodapé com dois links: "Abrir relatório" e "N pontos de atenção" (filtro da seção 3.2).

Os sete indicadores aprovados no M1 continuam os mesmos; o Quality Gate é o card do topo e
os outros seis ficam no grid.

**Família de mutação.** Code Mutation Score e Spec Mutation Score ficam juntos sob o cabeçalho
"Mutação", com a mesma anatomia, o mesmo ícone de família (`bi-bug`) e só o subtítulo
diferente ("Código" e "Especificação"). A mesma regra vale nas telas de detalhe.

## 4. Padrões de estado

Cada eixo tem um canal visual próprio, para que dois estados de eixos diferentes nunca se
confundam (um indicador pode ser "Atenção" e "Desatualizado" ao mesmo tempo).

| Eixo | Campo em `indicators.v1` | Canal visual |
|---|---|---|
| Classificação | `classification` | cor da borda superior, ícone e selo com texto |
| Disponibilidade | `availability` | estilo da borda e tratamento do valor |
| Atualidade | `freshness` | marcador com relógio |
| Origem dos dados | `data_origin` (indicador, execução e projeto) | faixa no canto (ribbon) e marcador |
| Inferência | `metric.inferred`, `metric.bounds`, `items[].inferred_fields` | sinal "≈", intervalo e marcador |
| Evidência do item | `items[].evidence_level` | selo no item |

| Estado | Quando (`indicators.v1`) | Ícone | Texto | Forma | Cor |
|---|---|---|---|---|---|
| Adequado | `classification = adequado` | `bi-check-circle-fill` | Adequado | borda superior sólida | success |
| Atenção | `classification = atencao` | `bi-exclamation-triangle-fill` | Atenção | borda superior sólida | warning, texto em `warning-text-emphasis` |
| Crítico | `classification = critico` | `bi-x-octagon-fill` | Crítico | borda superior sólida e lista dos itens críticos | danger |
| N/A | `availability = nao_aplicavel` | `bi-dash-circle` | Não se aplica | valor "—", card sem sombra | secondary |
| Incompleto | `availability = incompleto` | `bi-hourglass-split` | Incompleto | borda inteira tracejada; valor mantido (a classificação nunca é Adequado) | cinza com a cor da classificação na borda superior |
| Inválido | `availability = invalido` | `bi-shield-x` | Inválido | fundo com hachura diagonal cinza, valor "—", motivo de `availability_reason` visível | cinza escuro, nunca vermelho, para não parecer Crítico |
| Sem dados | `availability = ausente` | `bi-cloud-slash` | Sem dados | borda pontilhada, valor "—" | secondary |
| Desatualizado | `freshness = desatualizado` | `bi-clock-history` | Desatualizado | marcador e lista de `mismatched_inputs` no detalhe | info, texto em `info-text-emphasis` |
| Evidência experimental | `evidence_level = experimental` | `bi-flask` | Experimental | selo contornado | secondary |
| Evidência revisada | `evidence_level = revisada` | `bi-person-check` | Revisada | selo preenchido | success-subtle |
| Dados simulados | `data_origin = simulado` | `bi-cone-striped` | Dados simulados | ribbon no canto do card; faixa no topo da página se `project.data_origin = simulado` | warning |
| Origem não declarada | `data_origin = nao_declarada` | `bi-question-diamond` | Origem não declarada | marcador contornado | secondary |
| Dados inferidos | `metric.inferred = true` ou campo em `inferred_fields` | `bi-lightbulb` | Inferido | "≈" antes do valor, intervalo "entre low e high" de `bounds`, sublinhado tracejado no campo inferido | info |

Os ribbons, callouts, badges e bordas vêm do AdminLTE (**extraído**). Os ícones citados existem no Bootstrap Icons 1.13.2 (conferido no pacote npm). Hachura, tracejado,
pontilhado e o sinal "≈" são **novos**.

Avisos que valem para a tela inteira usam callouts no topo:
`snapshot.completeness.complete = false`, `snapshot.temporal.consistent = false`,
`snapshot.newer_failed_attempts` e `snapshot.quality.unresolved_critical`.

## 5. Telas

| Tela | O que mostra | Origem no documento | Componentes do AdminLTE |
|---|---|---|---|
| Overview | gate, seis atalhos, seis cards, situação dos dados | `indicators.*`, `snapshot`, `reference`, `as_of` | callout, info-box, small-box adaptado, card-outline |
| Quality Report | qualidade da spec, conformidade e mutação de código, com motivos e limitações | `specification_quality`, `specification_compliance`, `code_mutation_score` | cards, tabelas, badges, callouts |
| Traceability Matrix | critério por teste, cobertura, nível de evidência | `requirement_coverage.items`, `evidence` | tabela com filtros, badges |
| Test Execution Report | testes por resultado, execução de origem | `test_pass_rate.items`, `source`, `runs` | tabela, barra de progresso empilhada |
| Specification Mutation Report | mutantes da spec, sobreviventes, alegações de equivalência pendentes | `specification_mutation_score.items` (`equivalence_claim_pending`) | tabela, badges, ribbon |
| Change Impact Report | itens revalidados ou com spec alterada, histórico de críticos | `critical_history`, `resolution`, `latest_attempt` | timeline, tabela |
| Quality Gate | status, perfil, motivos e o que falta para aprovar | `quality_gate.gate`, `snapshot` | callout grande, lista de motivos |

Em toda tela de detalhe, cada linha leva à evidência (`evidence[].artifact`, `pointer`,
`line`, `excerpt`) em um painel lateral, com o ID em fonte mono.

## 6. Interação e responsividade

* **Estados interativos** (extraídos do Bootstrap): hover com fundo `rgba(0,0,0,.1)` na barra
  lateral, foco com o anel do Bootstrap, item ativo destacado. Na barra escura do SDQE o
  ativo usa `#38BDF8` com marcador à esquerda, não só a cor.
* **Responsivo** (extraído): a barra lateral recolhe abaixo de 992px. Os cards vão de 3 por
  linha (`lg`) para 2 (`md`) e 1 (`sm`). A família de mutação fica sempre lado a lado a
  partir de `md`. As tabelas usam `table-responsive`.
* **Temas claro e escuro**: o seletor de tema do AdminLTE fica. O escuro usa as cores do
  SDQE (seção 2).

## 7. Dados de exemplo no Design System

O catálogo de componentes (fase 2) vai precisar de exemplos. A proposta é gerar esses
exemplos com o próprio `sdqe indicadores` sobre os projetos de demonstração do repositório e,
quando um estado não aparecer nas demos (por exemplo Inválido), usar um documento montado à
mão marcado com `data_origin = simulado` e a faixa "Dados simulados".

## 8. Decisões para aprovar

1. Identidade: cromo com as cores do SDQE e status do Bootstrap (seção 2).
2. Overview com o Quality Gate no topo e os seis atalhos logo abaixo (seção 3).
3. Card claro com borda superior colorida, em vez do small-box de fundo sólido (seção 3.3).
4. Tabela de padrões de estado (seção 4), em especial Inválido em cinza com hachura e não em
   vermelho.
5. Filtros na URL, para abrir links de investigação offline (seção 3.2).
