# M4.0 Enriquecimento do contrato de dados: proposta técnica

Data: 06/12/2026. Branch `claude/project-thread-4kxgn7`. Status: **proposta; nada implementado**
no núcleo, no contrato nem no painel. A main está congelada até o fim do hackathon
(`docs/hackathon/CONGELAMENTO.md`): a implementação, depois de aprovada, fica em branch e PR em
rascunho, e o merge só depois do evento.

Pedido do Tony (06/12/2026 20:16 UTC): o dashboard é uma central de investigação, e o contrato
deve trazer o que já existe nos artefatos originais, de uma vez, para os seis relatórios do M4.

## 1. Resumo

* **Versão:** `indicators` 1.1. Só acréscimos opcionais. `kind` e `indicators_version`
  (`indicators.v1`) não mudam. O schema aceita 1.0 e 1.1, e o painel lê as duas (seção 4).
* **Onde entram os dados:**
  * um objeto `detail` em cada item (alerta, critério, teste, mutante), copiado do objeto que a
    primeira evidência do item aponta;
  * contagens novas feitas pelo núcleo: Critical, Warning e Info, e mutantes por operador;
  * três blocos novos: `glossary.reasons` (mensagens dos códigos), `change_impact` (cópia do
    `impact.json`) e `quality_gate.gate_context` (gate por risco e exceções humanas);
  * `runs[].quality_gate_status`, o status do gate de cada execução;
  * `evidence[].excerpt` preenchido a partir de campos literais dos artefatos.
* **O que não muda:** fórmulas, classificações, `counts` que já existem, motivos e regras do
  Quality Gate. Isso é conferido pelo CA-113, que compara a 1.0 e a 1.1 sobre os mesmos
  artefatos.
* **Integridade:** `sdqe indicadores --verificar` passa a conferir cada campo novo contra o
  artefato de origem (`detalhe_divergente`, `trecho_divergente`, `contagem_divergente`).
* **Spec:** [`requisitos.md`](requisitos.md), RF-010 a RF-016, critérios CA-110 a CA-136.
  Continua a numeração de `docs/requisitos-indicadores.md` (que vai até CA-109) e entra nele
  quando a proposta for aprovada.

## 2. Matriz de dados dos relatórios M4.1 a M4.6

Disponibilidade atual: **Sim** (já está no `indicators.v1` 1.0), **Parcial** ou **Não**.
"Artefato de origem" é o arquivo da execução em `.sdqe/runs/<run_id>/`. Toda alteração é
aditiva e opcional; a coluna Compatibilidade diz o que muda para leitores da 1.0.

| # | Informação | Relatório | Artefato de origem | Hoje | Alteração (versão 1.1) | Compatibilidade |
|---|---|---|---|---|---|---|
| 1 | Contagem de Critical, Warning e Info | 4.1 | `analysis.alerts[].severity` | Não (só `counts.alerts`) | `counts.critical`, `.warning`, `.info` (RF-011) | as chaves em si cabem no schema 1.0 (`counts` aceita chaves livres) |
| 2 | ID do alerta | 4.1 | `analysis.alerts[].id` | Sim | — | — |
| 3 | Código do alerta | 4.1 | `alerts[].code` | Não | `detail.code` | campo novo no item (rejeitado pelo schema 1.0) |
| 4 | Categoria do alerta | 4.1 | **não existe** nas fontes (há `code` e `source`) | Não | `detail.category = null` (D-M40-01) | idem |
| 5 | Mensagem do alerta | 4.1 | `alerts[].message` | Não | `detail.message` | idem |
| 6 | Requisito e critério do alerta | 4.1, 4.2 | `alerts[].location` | Não | `detail.requirement_id`, `detail.criterion_id`, `detail.line` | idem |
| 7 | Sugestão de correção | 4.1 | `alerts[].suggestion` | Não | `detail.suggestion` | idem |
| 8 | Termo citado | 4.1 | `alerts[].term` | Não | `detail.term` e `excerpt` da evidência | idem |
| 9 | Canal do alerta (estrutural, semântica, PRD) | 4.1 | `alerts[].source` | Não | `detail.source` | idem |
| 10 | Reclassificação humana de severidade (P2) | 4.1, 4.6 | `alerts[].severity_reclassification` | Não | `detail.reclassification` (o `state` continua o original) | idem |
| 11 | Problemas Critical do motor publicados como alerta | 4.1 | `analysis.findings` | Parcial (item sem detalhe) | `detail.source = "problema"`, `counts.critical_problems` | idem |
| 12 | Lista de critérios bloqueados | 4.1, 4.2 | `analysis.blocked_criteria` | Não (só `counts.blocked`) | itens `criterio` / `bloqueado` em specification_quality (RF-012) | valores novos de `kind`/`state` já aceitos pelo schema 1.0 |
| 13 | Texto do critério | 4.1, 4.2 | `coverage.requirements[].criteria[].text` | Não | `detail.text` e `excerpt` | campo novo no item |
| 14 | Requisito e título do requisito | 4.2 | `coverage.requirements[]` | Não | `detail.requirement_id`, `detail.requirement_title` | idem |
| 15 | Status, partes em aberto, nota, extensão e maturidade | 4.2 | `coverage` critério | Parcial (`state`) | `detail.status`, `open_parts`, `note`, `extent`, `maturity` | idem |
| 16 | Testes associados aos critérios (e resultado) | 4.1, 4.2, 4.3 | `coverage` critério `tests[]` | Não | `detail.tests[]` (`test_id`, `outcome`, `origin`) | idem |
| 17 | Critério manual e resultado do roteiro | 4.2, 4.3 | `coverage` critério `kind`, `manual_result` | Parcial (`counts.manual_*`) | `detail.kind`, `detail.manual_result` | idem |
| 18 | Exceção humana no critério | 4.2, 4.6 | `coverage` critério `exception` | Parcial (motivo `excecao_humana`) | `detail.exception` | idem |
| 19 | Rastreabilidade humana teste–critério | 4.1, 4.2 | `registros_humanos.traceability` | Não (só o estado) | `detail.traceability[]` em specification_compliance | idem |
| 20 | Revisões de falha (origem confirmada, revisor, validade) | 4.1, 4.3 | `registros_humanos.failure_reviews` | Parcial (`confirmed_origin`) | `detail.failure_reviews[]` | idem |
| 21 | Nome, arquivo, mensagem e duração do teste | 4.3 | `execution.results[]` | Não | `detail.name`, `file`, `message`, `duration_s` (RF-013) | idem |
| 22 | Critérios ligados a cada teste (e testes sem critério) | 4.2, 4.3 | `execution.results[].criterion_ids` | Parcial (`counts.without_criterion`) | `detail.criterion_ids` | idem |
| 23 | Qualidade do teste (nível, defeitos, detecta violação) | 4.3 | `test_quality.json` (fonte complementar já aceita) | Não | `detail.quality` (null sem complemento aceito) | idem |
| 24 | Operador de mutação de código | 4.1 | `mutation.mutants[].family` | Não (dentro do id) | `detail.operator` (RF-014) | idem |
| 25 | Localização do mutante | 4.1 | `mutants[].file`, `line`, `column` | Não | `detail.file`, `line`, `column` | idem |
| 26 | Conteúdo original e mutado | 4.1 | `mutants[].original`, `replacement` | Não | `detail.original`, `detail.replacement` e `excerpt` | idem |
| 27 | Testes que mataram o mutante | 4.1, 4.3 | `mutants[].killing_tests` | Não | `detail.killing_tests` | idem |
| 28 | Justificativa de equivalência | 4.1, 4.4 | `mutants[].equivalence_justification` | Não | `detail.equivalence_justification` | idem |
| 29 | Estados por operador | 4.1, 4.4 | contagem do `mutation.json`; `spec_mutation.by_operator` | Não | `breakdown.by_operator` (núcleo conta no Code; cópia no Spec) | campo novo no indicador |
| 30 | Mutante da spec: operador, requisito, critério, texto original e mutado, justificativa | 4.4 | `spec_mutation.mutants[].mutant` | Não | `detail.operator`, `requirement_id`, `criterion_id`, `original_text`, `mutated_text`, `rationale` | campo novo no item |
| 31 | Motivo de inválido, testes relevantes e que mataram | 4.4 | `spec_mutation.mutants[]` | Não | `detail.invalid_reason`, `relevant_tests`, `killing_tests` | idem |
| 32 | Alegação de equivalência da IA e revisão humana pendente | 4.4 | `ai_equivalence_claim`, `needs_human_review` | Parcial (`equivalence_claim_pending`) | `detail.ai_equivalence_claim`, `needs_human_review`, `implementation_origin` | idem |
| 33 | Mensagens dos motivos dos itens | todos | tabela de mensagens do núcleo | Parcial (só `reasons` do indicador têm mensagem) | `glossary.reasons` (RF-015, D-M40-02) | bloco novo no documento |
| 34 | Trechos das evidências | todos | campos literais (`text`, `term`, `message`, `original`, `original_text`) | Não (`excerpt` sempre null) | `evidence[].excerpt` preenchido pela tabela fixa (RF-016) | campo já existe; só passa a ter valor |
| 35 | Requisitos e critérios alterados, com antes e depois | 4.5 | `impact.json` | Não | `change_impact.requirements[]`, `criteria[]` | bloco novo |
| 36 | Testes a revisar, lacuna de cobertura, regras do PRD alteradas, critérios a revalidar | 4.5 | `impact.json` | Não | `change_impact.tests_to_review`, `criteria[].coverage_gap`, `prd_rules_changed`, `criteria_to_revalidate` | bloco novo |
| 37 | Histórico de Critical e resolução | 4.5, 4.6 | já calculado pelo núcleo | Sim | — | — |
| 38 | Última tentativa e tentativas mais novas que falharam | 4.5, 4.6 | já calculado | Sim | — | — |
| 39 | Tendência dos indicadores entre execuções | 4.5 | **não existe** num único documento | Não | fora do M4.0 (D-M40-03) | — |
| 40 | Status, perfil, código e motivos do gate | 4.6 | `manifest.quality_gate` | Sim | — | — |
| 41 | Gate por risco (P2) | 4.6 | `manifest.risk_gate` | Não | `quality_gate.gate_context.risk_gate` | campo novo no indicador |
| 42 | Exceções humanas (quem, quando, justificativa, confirmação) | 4.6 | `coverage.exception_criteria`, `obligations[].override` | Parcial | `gate_context.exceptions[]` | idem |
| 43 | Críticos sem resolução e completude | 4.6 | já calculado | Sim | — | — |
| 44 | Status do gate em cada execução | 4.5, 4.6 | `manifest.quality_gate` de cada execução | Não | `runs[].quality_gate_status` | campo novo em `runs[]` |
| 45 | Obrigações da 0.2.0 por critério e propostas para sobreviventes | 4.2, 4.4 | `analysis.obligations`, `spec_mutation.survivor_proposals` | Não | fora do M4.0 (D-M40-05) | — |

## 3. Decisões pedidas

| # | Pergunta | Recomendação |
|---|---|---|
| D-M40-01 | "Categoria" do alerta (ambiguidade, inconsistência…) não existe em nenhum artefato. Criar? | **Não criar agora.** Publicar `code` e `source`; o relatório agrupa por código. Criar categoria exige uma tabela nova código → categoria no núcleo, que é regra nova e pede sua aprovação item por item |
| D-M40-02 | Mensagens para códigos que hoje são só código (`sem_teste`, `assercoes_nao_revisadas`…) | **Sim**, numa tabela fixa do núcleo (`glossario.py`). Na implementação eu proponho os textos e você revisa a tabela antes do merge |
| D-M40-03 | Tendência dos indicadores entre execuções | **Fora do M4.0.** Precisaria recalcular indicadores de execuções antigas ou guardar documentos anteriores. O M4.0 entrega só o status do gate de cada execução (linha 44), que é dado gravado |
| D-M40-04 | Versão do contrato | **1.1 aditiva** (como manifest e mutation na 0.1.3). A alternativa `indicators.v2` obrigaria a mudar `kind`/`indicators_version` sem quebra real |
| D-M40-05 | Obrigações da 0.2.0 e propostas para sobreviventes | **Fora do M4.0**, para não prender o contrato a estruturas da 0.2.0 que ainda mudam. Entram numa 1.2 se um relatório precisar |

Aprovadas pelo Tony em 06/12/2026 20:35 UTC (D-M40-01..05). Decisões tomadas na implementação,
reversíveis, sob a autonomia da seção 11 da diretriz de 06/12 (a aprovação final do M4.0 as
confirma ou derruba):

| # | Decisão | Motivo |
|---|---|---|
| D-M40-06 | `sdqe indicadores` grava JSON canônico **compacto** (`sort_keys`, sem indentação) | Na escala de volume 1 o documento indentado tinha 23 MB, acima do limite de 20 MB do painel; compacto, 12,25 MB. Os hashes e a projeção 1.0 não dependem da formatação. Ver `volume.md` |
| D-M40-07 | Sem segundo mascaramento no `indicadores` | O detalhe é cópia verificável da fonte; o mascaramento fica na gravação do artefato. Ver `riscos-exposicao.md` |

## 4. Versionamento e compatibilidade

| Leitor | Documento 1.0 | Documento 1.1 |
|---|---|---|
| `IndicatorsDocument` e schema novos | aceita | aceita |
| `sdqe indicadores --verificar` novo | verifica como hoje | verifica também os campos novos (RF-016) |
| Schema 1.0 congelado e SDQE até `d6c3aca` | aceita | **rejeita** (campos novos com `additionalProperties: false`, `schema_version` fixo em 1.0) |
| Painel do M3 (`frontend/` na main) | aceita | **rejeita**: aceita só `schema_version` "1.0" |
| Painel do M4 | aceita; mostra "detalhe não disponível: documento 1.0" onde faltar | aceita |

A compatibilidade é só para frente, como na 0.1.3; `docs/compatibilidade.md` ganha a seção
"Indicadores 1.1" (CA-112). Por causa da linha do painel do M3, o M4.0 atualiza no mesmo PR o
validador do painel (`npm run gerar`, aceitar 1.0 e 1.1), sem mudar telas, para que o passo 7 do
roteiro da demo continue funcionando com o núcleo novo.

## 5. Impactos

* **Núcleo:** `src/sdqe/contracts/indicators.py` (modelos `detail` por tipo de item,
  `breakdown`, `glossary`, `change_impact`, `gate_context`, `quality_gate_status`),
  `src/sdqe/indicadores/calculos.py` (cópia dos campos e contagens novas, sem tocar nas
  fórmulas), `selecao.py` (impact e status do gate por execução), `integridade.py` (três
  violações novas), `glossario.py` (novo), `scripts/exportar_schemas.py` e o schema.
* **Painel:** só o validador gerado e a constante de versões aceitas; telas sem mudança.
* **Tamanho do documento:** cresce com os textos copiados (critérios, mensagens, antes e depois
  do impacto). Medido nas demos durante a implementação; o painel aceita até 20 MB.
* **Integridade:** cada campo novo tem origem verificável. `excerpt` deixa de ser sempre null.
* **Determinismo:** os campos novos seguem a ordem dos artefatos; o documento continua idêntico
  para as mesmas entradas (teste existente do RF-007).
* **Congelamento:** nada entra na main antes do fim do hackathon. O roteiro da demo não muda.
* **Constituição:** nenhum campo novo é gerado por IA. A reclassificação e as exceções humanas
  aparecem como dado informativo, sem mudar o gate (Arts. V e VI).

## 6. Plano de testes (TDD)

Cada critério ganha teste com o número no nome antes do código, nos arquivos existentes do
núcleo, com os construtores de `tests/unit/indicadores_base.py`.

| Camada | Cobertura | Critérios |
|---|---|---|
| Unidade (`tests/unit/test_indicadores_m40.py`) | detalhe e contagens de cada tipo de item, glossário, trechos, impacto, contexto do gate, status por execução | CA-115 a CA-131, CA-136 |
| Equivalência 1.0 × 1.1 | os cenários de `test_indicadores.py` e as demos calculados no código de `d6c3aca` (fixture congelada) e no novo; campos da 1.0 iguais | CA-113 |
| Schema e compatibilidade | documento 1.1 no schema novo; simulado 1.0 no schema novo; 1.1 rejeitado pelo schema 1.0 congelado em `tests/fixtures/schemas-indicators-1.0/`; texto de `docs/compatibilidade.md` | CA-110 a CA-112 |
| Integridade | adulterar `detail`, `excerpt` e contagens e conferir `--verificar` com código 1; documentos 1.0 e 1.1 íntegros com código 0 | CA-114, CA-132 a CA-134 |
| Integração (CLI) | cópias das demos Python e TS: `ciclo --sem-ia`, `mutar`, `mutar-spec --sem-ia`, `indicadores`, `--verificar` | CA-135 |
| Painel | `npm run verificar` com um documento 1.1 das demos: o validador aceita, o Overview sai igual às referências do M3 | regressão do M3 |
| Suíte completa | `scripts/verificar.sh` (ruff, mypy strict, pytest, cobertura ≥ 90%) e os três jobs do CI | — |

## 7. Revisão da spec pelo SDQE

| Rodada | Spec | Critérios | Critical | Warning | Info |
|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, main `92b7614`) | v1 | 27 | 0 | 0 | 0 |
| IA (computador do Tony) | v1 | 27 | pendente | | |

## 8. Relação com o M4.1

A proposta do M4.1 (`../m4.1/`) foi escrita sobre o contrato 1.0. Depois da aprovação do M4.0,
a spec do M4.1 passa para a v2: as lacunas L-01 a L-09 deixam de existir (exceto a categoria,
D-M40-01, e a tendência, D-M40-03), e a tela ganha mensagem, sugestão, critério, operador,
localização, original e mutado, testes associados e trechos. D-04 está aprovada: o grupo
"Tabelas, filtros e painel lateral" entra no catálogo do Design System no início do M4.1.
