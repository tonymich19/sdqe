# M4.1 Quality Report: proposta para aprovação

Data: 05/12/2026. Branch `claude/project-thread-4kxgn7`. Status: **proposta; nada implementado
no painel**. O núcleo e o contrato `indicators.v1` não foram alterados.

O que esta entrega traz:

1. Especificação técnica e critérios de aceitação: [`requisitos.md`](requisitos.md).
2. Mapeamento dos campos do contrato (seção 2).
3. Informações que faltam no `indicators.v1` (seção 3) e decisões pedidas (seção 4).
4. Proposta visual navegável, com capturas (seção 5).
5. Plano de testes (seção 6).
6. Revisão da spec pelo próprio SDQE (seção 7).

## 1. Especificação

[`requisitos.md`](requisitos.md), v1: 9 requisitos (RF-000 a RF-008) e 62 critérios (CA-001 a
CA-062), no formato que o SDQE lê.

| Requisito | Conteúdo | Critérios |
|---|---|---|
| RF-000 | regras comuns: só copia campos, `data-campo` em todo número, N/A com motivo, Overview intacto, origem simulada marcada | CA-001 a CA-005 |
| RF-001 | Specification Quality: Validation Readiness, contagens, alertas por severidade, critérios citados por Critical, bloqueados, ambiguidades | CA-006 a CA-015 |
| RF-002 | Specification Compliance: seis estados separados, tabela de critérios, inferência marcada, histórico de Critical, gráfico | CA-016 a CA-022 |
| RF-003 | Code Mutation: score, secundárias, todos os estados, tabela de mutantes, sem operador inventado, gráfico | CA-023 a CA-028 |
| RF-004 | estados do indicador: ausente, incompleto, inválido, não se aplica, desatualizado, integridade da evidência | CA-029 a CA-034 |
| RF-005 | filtros, pesquisa e ordenação no hash | CA-035 a CA-044 |
| RF-006 | painel lateral de evidências | CA-045 a CA-050 |
| RF-007 | navegação: atalhos e cards do Overview abrem o relatório filtrado | CA-051 a CA-056 |
| RF-008 | tema claro e escuro, acessibilidade, offline, CSP, XSS, regressão visual, Firefox e WebKit | CA-057 a CA-062 |

Documentos de teste: o simulado do M2 (conformidade e mutação com dados) e um documento novo,
**real**, com alertas ([`dados/indicators.v1-revisao-m1-alertas.json`](dados/LEIAME.md)):
saída do `sdqe indicadores` sobre a rodada de IA da revisão da spec do M1, com 15 alertas
(3 Critical, 10 Warning, 2 Info) e 3 critérios bloqueados. Nenhum documento do repositório
tinha alertas; sem ele, a tabela de alertas só seria testada com dados montados à mão.

## 2. Mapeamento dos campos

Base: `/indicators/<id>`. Tudo abaixo já existe no `indicators.v1` e no núcleo 0.1.3.

### 2.1 Comum às três seções

| Elemento da tela | Campo |
|---|---|
| Título da seção | `label` |
| Selo de classificação (cor da borda do card) | `classification` |
| Marcador de disponibilidade e motivo | `availability`, `availability_reason.code`, `availability_reason.message` |
| Marcador de atualidade e entradas divergentes | `freshness`, `mismatched_inputs[]` |
| Marcador de origem | `data_origin` (e `project.data_origin` para a faixa de simulado) |
| Valor principal | `metric.display`, `metric.label`, `metric.numerator`, `metric.denominator` |
| Inferido e intervalo | `metric.inferred`, `metric.bounds.low`, `metric.bounds.high` |
| Execução de origem | `source.run_id`, `source.command`, `source.artifacts[]` |
| Motivos e limitações | `reasons[].code`, `.message`, `.items[]`, `.evidence[]`; `limitations[]` |
| Última tentativa (quando existe) | `latest_attempt.run_id`, `.finished_at`, `.run_status`, `.artifact_availability` |
| Aviso de integridade (regra do M3) | ids de `evidence` que não existem em `/evidence` ou cujo `artifact` não existe em `/artifacts` |

### 2.2 Specification Quality

| Elemento | Campo |
|---|---|
| Validation Readiness | `metric` (`validation_readiness`): critérios não bloqueados / critérios |
| Critérios, bloqueados, alertas | `counts.criteria`, `counts.blocked`, `counts.alerts` |
| Tabela de alertas | `items[]` com `kind = "alerta"`: `id`, `state` (Critical, Warning, Info), `evidence[0]` |
| Coluna Linha | `/evidence/<k>/line` da primeira evidência do alerta |
| Critérios citados por alertas Critical | `reasons[code = "critical"].items` |
| Alertas sem requisito nem critério | `reasons[code = "critical_global"]` |
| Warning | `reasons[code = "warning"].items` (ids dos alertas) |
| Revisão só estrutural | `reasons[code = "somente_estrutural"]` |
| PRD | `reasons[code = "prd_regra_pendente" ou "spec_prematura"]` |

### 2.3 Specification Compliance

| Elemento | Campo |
|---|---|
| Conformidade comprovada | `metric` (`proven_compliance`) |
| Seis estados e total | `counts.conforme`, `.indicio_conformidade`, `.conforme_parcial`, `.nao_conforme_confirmado`, `.falha_em_investigacao`, `.nao_verificado`, `.total` |
| Tabela de critérios | `items[]` (`kind = "criterio"`): `id`, `state`, `evidence_level`, `origin`, `probable_origin`, `confirmed_origin`, `inferred_fields[]`, `reasons[]`, `limitations[]`, `evidence[]` |
| Histórico de Critical | `critical_history[]`: `run_id`, `finished_at`, `items[]`, `resolved`, `resolution` |
| Gráfico | os seis valores de `counts` |

### 2.4 Code Mutation

| Elemento | Campo |
|---|---|
| Code Mutation Score | `metric` (`code_mutation_score`), com `bounds` quando há não classificados |
| Proporção classificada e pontuável | `secondary_metrics[]` (`classified_ratio`, `scorable_ratio`) |
| Estados | `counts.killed`, `.survived`, `.invalid`, `.equivalent`, `.indeterminate`, `.not_measured`, `.unclassified`, `.total` |
| Tabela de mutantes | `items[]` (`kind = "mutante"`): `id`, `state` (Killed, Survived, Invalid, Equivalent, Indeterminado, Não medido, sem_classificacao), `evidence[]` |
| Sobreviventes | `reasons[code = "sobreviventes"].items` |
| Suíte experimental, referência que falhou, originais alterados | `reasons[code = "suite_experimental" / "referencia_mutacao_falhou" / "originals_intact"]` |

### 2.5 Painel de evidências

| Elemento | Campo |
|---|---|
| Evidência | `/evidence/<k>`: `id`, `artifact`, `pointer`, `line`, `excerpt` |
| Artefato | `/artifacts/<k>` com o mesmo id: `kind`, `run_id`, `path`, `sha256` |

## 3. O que falta no `indicators.v1`

Levantado lendo o schema, o núcleo (`src/sdqe/indicadores/calculos.py`) e os artefatos de
análise reais da revisão do M1. Nenhuma destas lacunas foi contornada com cálculo ou invenção:
a proposta mostra N/A, um aviso ou o dado bruto.

| # | Pedido do M4.1 | O que o contrato tem | O que falta | Como a proposta trata |
|---|---|---|---|---|
| L-01 | Contagens de Critical, Warning e Info | `counts.alerts` (total) e um item por alerta com a severidade em `state` | contagem por severidade | lista agrupada e filtrável, sem número por severidade (ver D-01) |
| L-02 | Motivos e evidências dos alertas | `id`, `state`, evidência com `pointer` e `line` | `message`, `code`, `criterion_id`, `requirement_id`, `suggestion`, `term` de cada alerta (existem no `analysis.json`) | aviso "O documento não traz a mensagem…" e evidência com artefato, ponteiro e linha (ver D-02) |
| L-03 | Ambiguidades e inconsistências | nada | a categoria do alerta (`TERMO_SEM_DEFINICAO`, `CONTRADICAO`, `DETALHE_EM_ABERTO`, `CASO_NAO_COBERTO`…) | bloco com N/A e "categoria do alerta não disponibilizada no documento" |
| L-04 | Critérios bloqueados | `counts.blocked` e a evidência `/blocked_criteria` | a lista dos critérios bloqueados | número + aviso; os critérios dos alertas Critical aparecem à parte, com esse nome, porque bloqueio também pode vir de `spec_prematura` |
| L-05 | Operadores de mutação | o `id` do mutante, que no núcleo 0.1.3 tem a forma `arquivo:linha:coluna:operador:original->mutado` | campo `operator` (o formato do id não é declarado no schema) | id inteiro, sem extrair o operador, com aviso (ver D-03) |
| L-06 | Motivos por critério | `items[].reasons[]` como códigos (`evidencia_experimental`, `sem_teste`, `assercoes_nao_revisadas`…) | mensagem de cada código | o código, em fonte mono |
| L-07 | Evidência de conformidade | ponteiros para `coverage.json` e `registros_humanos` | os testes ligados a cada critério | o painel mostra as evidências; testes por critério ficam para M4.2 e M4.3 |
| L-08 | Trecho da evidência | `excerpt` | o núcleo 0.1.3 grava `excerpt = null` em todas | "trecho não disponibilizado no documento" |
| L-09 | Abrir a evidência | `path` relativo ao projeto e `sha256` | conteúdo do artefato | o painel mostra caminho e hash, diz que não os verificou e não cria link (file:// e CSP) |
| L-10 | Gráficos | `counts` de um instante | série histórica de scores | só gráficos de distribuição do instante; tendência fica fora (o documento é uma fotografia) |
| L-11 | Info nos motivos | Critical e Warning viram `reasons`; Info não | motivo para Info | Info aparece só na tabela de alertas |

**Achado no M3 (para o M4.4):** a lista de filtros da rota `#/mutacao-spec` aceita
`NaoMedido`, mas o estado gravado pelo núcleo é `Não medido`. O M4.1 usa o valor real na rota
`#/qualidade`; a rota do M4.4 será corrigida no M4.4.

## 4. Decisões pedidas

| # | Pergunta | Recomendação |
|---|---|---|
| D-01 | Mostrar números por severidade (Critical, Warning, Info) contando os itens? | **Não.** Contar itens no painel é calcular uma contagem que o núcleo não publicou. A tela agrupa e filtra por severidade, e o total vem de `counts.alerts`. Se quiser os números, o caminho é o núcleo publicar `counts.critical`, `counts.warning` e `counts.info` (mudança de contrato, só com sua autorização) |
| D-02 | Detalhe dos alertas (mensagem, código, critério, sugestão) e lista de bloqueados | **M4.1 sem eles**, com os avisos da spec. Registrar como proposta de extensão do contrato (itens `alerta` com `code`, `message`, `criterion_id`, `requirement_id`; lista `blocked`), para você decidir junto com o M5 |
| D-03 | Operador de mutação | **Mostrar o id inteiro, sem extrair.** Extrair do id seria interpretar um formato que o schema não declara. Alternativa, se preferir: coluna "Operador (lido do id)" com o marcador de inferido |
| D-04 | Componentes fora da aba Components do catálogo | **Aprovar o uso.** Tabela (`table table-sm table-hover`), painel lateral (`offcanvas-end`), busca e seleção (`input-group`, `form-control`, `form-select`) e abas (`nav-pills`) não foram extraídos para a aba Components, mas estão no AdminLTE copiado pela skill extract-ds (`assets/overview/tables/simple.html`, `UI/general.html`, `forms/elements.html`) e já estão no `sdqe.min.css` aprovado. Antes de implementar, acrescento um grupo "Tabelas, filtros e painel lateral" ao catálogo (`gerar-catalogo.py`) |

A barra de filtros não mostra "N de M linhas", pela mesma regra do D-01.

## 5. Proposta visual

Esboço estático e navegável em [`proposta-visual/`](proposta-visual/), montado com o CSS, os
ícones, a fonte e o Chart.js aprovados no M2 (sem CDN, CSP sem `unsafe-inline`). As páginas são
geradas por `gerar_proposta.py` a partir dos documentos (`sh proposta-visual/gerar.sh` na raiz
do repositório), e `conferir_campos.py` confere todos os valores: **424 campos, 0 diferentes**.
Não é o painel: os filtros e o painel lateral aparecem no estado de cada captura, sem interação.

| Página | Documento | O que mostra |
|---|---|---|
| `1-simulado-completo.html` | simulado do M2 | as três seções; Specification Quality sem alertas (estado vazio); Code Mutation desatualizado |
| `2-simulado-painel-evidencias.html` | simulado do M2 | `#/qualidade?indicador=specification_compliance&item=CA-002`: painel lateral com as 3 evidências |
| `3-simulado-sobreviventes.html` | simulado do M2 | atalho "Ver sobreviventes" do Overview: só os 2 Survived |
| `4-revisao-m1-alertas.html` | revisão do M1 (real) | 15 alertas, 3 Critical, 3 bloqueados, desatualizado, conformidade e mutação "Sem dados" |
| `5-revisao-m1-critical-evidencia.html` | revisão do M1 (real) | filtro de severidade Critical e painel lateral do AL-001 (linha 125) |

Capturas em `proposta-visual/capturas/` (1440 × 900; claro e escuro nas páginas 1, 2 e 4).

**Estrutura da tela.** Cabeçalho e barra lateral do M3 (Quality Report ativo), breadcrumb,
faixa de simulado ou origem, abas das três seções (filtro `indicador`). Em cada seção: card de
resumo `card-outline` com a cor da classificação (o mesmo do Overview), quadros de contagem com
o nome do campo, gráfico de barras dos estados (só Compliance e Mutation, a partir de `counts`,
com tabela acessível), motivos e limitações, e a tabela de itens com busca, filtro de estado ou
severidade, ordenação e o botão Evidência.

| Origem | Componentes |
|---|---|
| Aprovados no M2 | app-header, app-sidebar, breadcrumb, card, card-outline, badge, `sdqe-selo`, `sdqe-marcador`, `sdqe-inferido`, `sdqe-faixa-simulado`, `sdqe-mono`, tema claro e escuro, Chart.js com o preset do AdminLTE |
| Reaproveitados do M3 | validação e carregamento do documento, estados da página, rotas no hash e aviso de filtros ignorados, rótulos de disponibilidade, `SEM_MOTIVO`, aviso de integridade, textos de mutante sobrevivente e de falha em investigação, `h()` sem HTML |
| Do AdminLTE copiado, fora da aba Components (D-04) | `table`, `offcanvas`, `input-group`, `form-select`, `nav-pills` |
| Novos | nenhum componente visual; só classes utilitárias do Bootstrap |

**Cores dos estados de conformidade.** Comprovada = success; Não conformidade confirmada =
danger com `bi-x-octagon-fill`; Falha em investigação = warning com `bi-search` (nunca a cor de
confirmada); Indício e Parcial = info; Não verificado = secondary. Survived = warning com
"Possível lacuna nos testes — requer investigação".

## 6. Plano de testes (TDD)

Cada critério ganha teste com o número no nome antes do código (`grep -r CA-0NN`), como no M3.
A spec do M4.1 vive em `docs/dashboard/m4/m4.1/requisitos.md` e os testes ficam em
`frontend/testes/unit/qualidade-*.test.ts` e `frontend/testes/e2e/qualidade.spec.ts`.

| Camada | O que cobre | Critérios |
|---|---|---|
| Vitest (jsdom) | cada número contra o documento por `data-campo` (os dois documentos e as variantes); textos de aviso; N/A; estados; ordem; marcadores | CA-001, 003, 005 a 034 |
| Vitest | `lerHash` com as chaves novas (`severidade`, `busca`, `ordem`, `item`), valores ignorados, busca com texto livre | CA-035 a 044 |
| Vitest | painel de evidências: campos, referência quebrada, artefato ausente | CA-045 a 047, 050 |
| Vitest | código-fonte sem `innerHTML` e afins | CA-002 |
| Playwright (Chromium, `file://`) | cliques nos atalhos e cards do Overview, filtros pela interface, Esc e foco do painel, rota provisória dos outros relatórios, barra lateral | CA-043, 048, 049, 051 a 056 |
| Playwright + axe-core | claro e escuro, painel aberto | CA-057 |
| Playwright offline e `unshare -rn` | sem requisição externa, gráficos desenhados | CA-058 |
| Playwright | XSS pelo documento e pelo hash; console e CSP | CA-044, 059, 060 |
| Regressão visual | Overview igual às referências do M3 (local e CI); Quality Report com referências novas | CA-004, 061 |
| CI `@compat` | Firefox e WebKit offline | CA-062 |

Documentos: o simulado do M2, o documento da revisão do M1, as demos Python e TypeScript e as
variantes do M3; variantes novas só onde faltar caso (bounds em Code Mutation já existe em
`estados`; nova: item de conformidade citando `ev-inexistente`). Cobertura do frontend mantém a
meta do M3 (90% linhas, 90% funções, 85% ramos). O `scripts/verificar.sh` do núcleo continua
rodando sem mudança. Ordem de implementação: rotas e filtros, seções, painel, navegação a
partir do Overview, acessibilidade e visual.

## 7. Revisão da spec pelo SDQE

| Rodada | Spec | Critérios | Critical | Warning | Info |
|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, 0.1.3 build `6b17187`) | v1 | 62 | 0 | 0 | 0 |
| IA (computador do Tony, Remote Control) | v1 | 62 | pendente | | |

Projeto da revisão em [`revisao-sdqe/`](revisao-sdqe/). A rodada com IA roda no seu computador,
como no M3; o resultado e a v2 da spec entram aqui antes da aprovação.

## 8. Fora do escopo

M4.2 a M4.6, mudanças no núcleo ou no contrato, `sdqe painel` (M5), tag e release.
