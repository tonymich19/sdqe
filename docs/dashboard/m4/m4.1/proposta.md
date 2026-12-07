# M4.1 Quality Report: proposta v2 para aprovação

Data: 06/12/2026. Branch `claude/project-thread-4kxgn7`, PR #22 (rascunho; main congelada).
Status: **proposta; nada implementado no painel.** O núcleo e o contrato não mudam no M4.1.

A v1 (05/12, PR #10) foi escrita sobre o contrato 1.0 e tinha 11 lacunas (L-01 a L-11). O M4.0,
aprovado em 06/12/2026 21:15 UTC, publicou no contrato 1.1 o que faltava. Esta v2 refaz a
especificação sobre o 1.1, mantém o 1.0 funcionando e traz:

1. Especificação e critérios de aceitação: [`requisitos.md`](requisitos.md) v2.
2. O que mudou desde a v1 e como cada lacuna foi resolvida (seção 2).
3. Mapeamento dos campos novos do 1.1 (seção 3).
4. Decisões (seção 4).
5. Proposta visual navegável gerada dos documentos reais, com capturas (seção 5).
6. Plano de testes (seção 6).
7. Revisão da spec pelo SDQE (seção 7).

## 1. Especificação

[`requisitos.md`](requisitos.md), v2: 10 requisitos (RF-000 a RF-009) e 80 critérios (CA-001 a
CA-080), no formato que o SDQE lê.

| Requisito | Conteúdo | Critérios |
|---|---|---|
| RF-000 | regras comuns; 1.0 e 1.1; ausente × null × lista vazia; glossário do documento | CA-001 a CA-009 |
| RF-001 | Specification Quality: contagens por severidade, tabela de alertas com código, canal, requisito, critério, linha e mensagem; reclassificação separada; bloqueados; problemas do motor | CA-010 a CA-020 |
| RF-002 | Specification Compliance: requisito, texto, testes, motivos com glossário; revisões e rastreabilidade com `used_for_state`; exceção humana | CA-021 a CA-030 |
| RF-003 | Code Mutation: estados por operador, operador, local, original, mutado, testes que detectaram | CA-031 a CA-038 |
| RF-004 | estados do indicador e integridade (inclui referência quebrada dentro do `detail`) | CA-039 a CA-045 |
| RF-005 | filtros (código, canal, operador), pesquisa no detalhe, ordenação | CA-046 a CA-057 |
| RF-006 | painel lateral do item, agrupado por fonte, e das evidências com trecho | CA-058 a CA-064 |
| RF-007 | navegação a partir do Overview | CA-065 a CA-070 |
| RF-008 | tema, acessibilidade, offline, CSP, XSS no detalhe, texto longo, volume | CA-071 a CA-078 |
| RF-009 | grupo "Tabelas, filtros e painel lateral" no catálogo (D-04) | CA-079 a CA-080 |

**Documentos de teste**, todos já no repositório:

- `frontend/testes/dados/demo-python-1.1.json`: saída real do núcleo 1.1 sobre o cenário
  congelado da demo Python (conformidade, mutação com detalhe e `breakdown`, glossário com 3
  códigos).
- `docs/dashboard/m4/m4.0/exemplos/revisao-m1-indicators-1.1.json`: saída real sobre a revisão do
  M1 (15 alertas com código, mensagem, sugestão e linha; 3 critérios bloqueados).
- O simulado do M2 (contrato 1.0), para o caminho de compatibilidade.
- Variantes só para o que os documentos reais não têm: reclassificação humana, revisão de
  falha usada e outra só como histórico, exceção humana, problema do motor, código fora do
  glossário, campo indisponível, referência quebrada no `detail`, XSS no `detail` e no trecho,
  texto longo. As variantes são dados de teste e nunca aparecem como registro humano real.

**Convenção dos critérios.** Os itens de critério dos documentos têm ids `CA-nnn`, iguais aos
destes critérios. Para o SDQE não ler um dado como dependência entre critérios, os critérios
citam esses itens como "item 001" (o RF-000 define). Na v1 isso não aparecia porque havia menos
critérios.

## 2. O que mudou desde a v1

| Lacuna da v1 | Situação no 1.1 | Como a v2 trata |
|---|---|---|
| L-01 contagem por severidade | `counts.critical`, `.warning`, `.info`, `.critical_problems` | mostra os números copiados (CA-010); em 1.0, "não disponibilizado no documento (contrato 1.0)" |
| L-02 mensagem, código, critério, sugestão do alerta | `detail` do alerta, com fonte por campo | colunas novas e painel (CA-012, CA-013) |
| L-03 categoria do alerta | continua sem fonte (D-M40-01) | N/A com motivo; filtro por código (CA-019, CA-050) |
| L-04 lista de bloqueados | itens `criterio`/`bloqueado` | tabela própria (CA-015) |
| L-05 operador de mutação | `detail.operator` e `breakdown.by_operator` | coluna, filtro e tabela por operador, sem extrair do id (CA-032, CA-035, CA-051) |
| L-06 mensagem dos códigos | `glossary.reasons` | código + mensagem do glossário; sem mensagem, o código e o aviso (CA-007, CA-008) |
| L-07 testes por critério | `detail.tests` | coluna Testes (CA-023, CA-024) |
| L-08 trecho da evidência | `excerpt` preenchido em 4 ponteiros | trecho no painel (CA-059) |
| L-09 abrir o artefato | continua fora (file:// e CSP) | caminho e hash, sem link (CA-064) |
| L-10 tendência | fora (D-M40-03) | só a distribuição do instante |
| L-11 Info sem motivo | `counts.info` | número copiado; Info na tabela |

Também novos na v2, pelos 10 ajustes do M4.0: ausente × null × lista vazia (CA-009); severidade
original e reclassificação humana separadas (CA-014); registro humano inválido ou
desatualizado só como histórico (CA-027); exceção humana nunca como comprovação (CA-028);
referência quebrada dentro do `detail` conta para o aviso de integridade (CA-044); documento
de volume (CA-078); compatibilidade 1.0 (CA-006, CA-016, CA-035, CA-060).

## 3. Campos novos usados (contrato 1.1)

A origem de cada campo do `detail` está em [`docs/indicadores-detalhe.md`](../../../indicadores-detalhe.md)
(gerado do núcleo). O painel só copia.

| Seção | Campos |
|---|---|
| Specification Quality | `counts.critical`, `.warning`, `.info`, `.critical_problems`; itens `alerta` com `detail` (`type` alerta ou problema): `code`, `source`, `message`, `requirement_id`, `criterion_id`, `line`, `suggestion`, `term`, `reclassification`, `obligation_id`; itens `criterio`/`bloqueado` |
| Specification Compliance | `detail` (`criterio_conformidade`): `requirement_id`, `requirement_title`, `text`, `status`, `kind`, `open_parts`, `note`, `extent`, `maturity`, `exception`, `tests[]`, `manual_result`, `traceability[]`, `failure_reviews[]` (com `evidence` e `used_for_state`) |
| Code Mutation | `breakdown.by_operator`; `detail` (`mutante_codigo`): `operator`, `file`, `line`, `column`, `original`, `replacement`, `killing_tests`, `equivalence_justification`, `duration_s` |
| Comum | `detail.sources[]` (papel, evidência e campos), `detail.unavailable_fields`, `evidence[].excerpt`, `glossary.reasons`, `glossary.undefined`, `schema_version` |

## 4. Decisões

Nenhuma decisão nova precisa de você para aprovar esta v2. As da v1 ficam assim:

| # | v1 | Agora |
|---|---|---|
| D-01 | números por severidade só com mudança de contrato | resolvida pelo M4.0 (`counts`) |
| D-02 | detalhe dos alertas e lista de bloqueados fora do M4.1 | resolvida pelo M4.0 (`detail`, itens bloqueados) |
| D-03 | operador: id inteiro, sem extrair | mantida para o 1.0; no 1.1 vem de `detail.operator` |
| D-04 | componentes do AdminLTE copiado fora da aba Components | aprovada em 06/12; vira o RF-009 |

Decisões autônomas e reversíveis da v2 (seção 11 da diretriz de 06/12):

| # | Decisão | Motivo |
|---|---|---|
| D-41-01 | O código original e o mutado aparecem no relatório, como texto | o roadmap pede "quando disponíveis e seguros para apresentar"; o documento já traz esse conteúdo e tem a mesma sensibilidade do código (RX-03 em `m4.0/riscos-exposicao.md`); o painel não envia nada para fora |
| D-41-02 | Texto do critério inteiro na tabela, com quebra de linha, sem corte | cortar exigiria CSS novo ou esconder texto; a CSP não permite estilo inline |
| D-41-03 | O painel do item agrupa os campos por fonte (`detail.sources`), não por tipo de campo | mostra de onde vem cada valor, que é o ajuste 1 do M4.0 |
| D-41-04 | As opções dos filtros de código, canal e operador vêm dos valores do documento, sem contagem por opção | contar seria calcular no frontend |
| D-41-05 | `rastreabilidade` e `failure_reviews` mostram primeiro as entradas usadas no estado e depois o "Histórico (não usado no estado)" | ajuste 3 do M4.0 |

## 5. Proposta visual

Esboço estático em [`proposta-visual/`](proposta-visual/), gerado por `gerar_proposta.py` a
partir dos documentos (`sh docs/dashboard/m4/m4.1/proposta-visual/gerar.sh`), com o CSS, os
ícones e o Chart.js aprovados no M2, sem CDN e sem estilo inline (CSP do M3).
`conferir_campos.py` confere cada valor com o documento: **1.205 campos, 0 diferentes**. Não é
o painel: filtros e painel lateral aparecem no estado de cada captura, sem interação.

| Página | Documento | O que mostra |
|---|---|---|
| `1-demo-python-completo.html` | demo Python (1.1) | as três seções, estados por operador, colunas novas, glossário |
| `2-demo-python-detalhe-criterio.html` | demo Python | painel do item 001: fontes requisito e critério, trecho, testes |
| `3-demo-python-sobreviventes.html` | demo Python | atalho "Ver sobreviventes" e painel do mutante (original, mutado, lista vazia) |
| `4-revisao-m1-alertas.html` | revisão do M1 (1.1) | 15 alertas com código, mensagem e linha; contagens por severidade; bloqueados |
| `5-revisao-m1-critical-detalhe.html` | revisão do M1 | filtro Critical e painel do AL-001 (sugestão, termo N/A, reclassificação indisponível) |
| `6-variante-reclassificacao.html` | variante | AL-004 Warning com o selo à parte "Reclassificado por pessoa: Critical" |
| `7-variante-historico.html` | variante | revisão de falha usada no estado e outra só como histórico; exceção humana no item 002 |
| `8-simulado-m2-contrato-1.0.html` | simulado do M2 (1.0) | caminho de compatibilidade: avisos de contrato 1.0 e painel só com evidências |

Capturas em `proposta-visual/capturas/` (1440 × 900; claro e escuro nas páginas 1, 2 e 4). As
páginas abrem por `file://` sem erro no console, sem requisição externa e sem rolagem lateral.

**Estrutura.** A mesma da v1 (cabeçalho e barra lateral do M3, breadcrumb, faixa de origem, abas
das três seções; em cada seção, resumo `card-outline`, contagens com o nome do campo, gráfico de
estados com tabela acessível, motivos e limitações, tabela de itens). Novo: tabela "Estados por
operador", colunas do `detail`, botão "Detalhe" (painel do item) no lugar de "Evidência" nas
linhas, selo separado de reclassificação, tabela de bloqueados, filtros de código, canal e
operador. Componentes: os aprovados no M2, os do M3 e os do RF-009; nenhuma cor nova.

## 6. Plano de testes (TDD)

Cada critério ganha teste com o número no nome antes do código, como no M3. Testes em
`frontend/testes/unit/qualidade-*.test.ts` e `frontend/testes/e2e/qualidade.spec.ts`.

| Camada | O que cobre | Critérios |
|---|---|---|
| Vitest (jsdom) | cada número e texto contra o documento por `data-campo`, nos três documentos e nas variantes; avisos de 1.0; ausente × null × vazio; glossário; reclassificação; histórico; exceção; bloqueados; problema do motor; integridade | CA-001, 003, 005 a 045 |
| Vitest | `lerHash` com as chaves novas (`codigo`, `canal`, `operador`, `tipo=bloqueado`), valores ignorados, busca no detalhe, filtros de 1.1 ignorados em 1.0 | CA-046 a CA-057 |
| Vitest | painel do item: fontes, campos, indisponíveis, entradas, evidência e trecho, referência quebrada, artefato ausente | CA-058 a CA-061, CA-064 |
| Vitest | código-fonte sem `innerHTML` e afins | CA-002 |
| Playwright (Chromium, `file://`) | cliques nos atalhos e cards do Overview, filtros pela interface, Esc e foco do painel, `item=` no hash, rota provisória, barra lateral | CA-056, 062, 063, 065 a 070 |
| Playwright + axe-core | claro e escuro, painel aberto, três documentos | CA-071 |
| Playwright offline e `unshare -rn` | sem requisição externa, gráficos desenhados | CA-072 |
| Playwright | XSS no documento, no `detail` e no trecho; console e CSP; texto longo sem rolagem lateral | CA-057, 073, 074, 077 |
| Playwright | documento de volume (escala 1): seção pronta, tempo registrado na entrega | CA-078 |
| Regressão visual | Overview igual às referências do M3 (local e CI) com 1.0 e 1.1; Quality Report com referências novas | CA-004, 075 |
| CI `@compat` | Firefox e WebKit offline | CA-076 |
| Catálogo | grupo novo no catálogo e tema sem variável nova | CA-079, 080 |

Cobertura do frontend mantém a meta do M3 (90% linhas e funções, 85% ramos). O
`scripts/verificar.sh` do núcleo continua rodando sem mudança. Ordem de implementação: catálogo
(RF-009), rotas e filtros, seções, painel do item, navegação a partir do Overview,
acessibilidade, volume e visual.

## 7. Revisão da spec pelo SDQE

| Rodada | Spec | Critérios | Critical | Warning | Info | Pendentes |
|---|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, 0.1.3 build `6b17187`) | v1 | 62 | 0 | 0 | 0 | — |
| estrutural (`sdqe analisar --sem-ia`, build `b89f856`) | v2 | 80 | 0 | 0 | 0 | 0 |
| IA | v2 | 80 | não rodada | | | |

A primeira rodada estrutural da v2 deixou 2 critérios pendentes: citavam ids de dados (`CA-047`,
`CA-082`) que o SDQE leu como dependências entre critérios. Isso levou à convenção "item nnn".
A rodada com IA roda no seu computador por Remote Control, com custo; não rodei sem pedido. A
v6 do M3 e a v3 do M4.0 também foram aprovadas sem a última rodada de IA.

## 8. Fora do escopo

M4.2 a M4.6, mudanças no núcleo ou no contrato, `sdqe painel` (M5), tag e release. A correção
da rota `#/mutacao-spec` (`NaoMedido`) fica no M4.4.
