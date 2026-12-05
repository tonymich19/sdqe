# SDQE 0.2.0 — Arquitetura proposta e contratos

Proposta (M1). Segue a seção 7 do prompt como mapa de responsabilidades, **não** como um serviço
ou agente por etapa. Reaproveita os módulos atuais sempre que possível.

## 1. Responsabilidades × módulos

| Responsabilidade (§7) | Hoje (0.1.3) | 0.2.0 |
| --- | --- | --- |
| Document Intake + Classification | — | novo `src/sdqe/intake/` (classificação determinística por marcadores + tipo declarado) |
| Lossless Normalization | `spec/parser.py` (RF/CA), `prd/parser.py` | `intake/normalizacao.py` com elementos rastreáveis; `spec/parser.py` continua para RF/CA |
| Source Registry | `prd` no `sdqe.json` | `intake/fontes.py` (`sources[]` com hash e autoridade) |
| Semantic Analysis + Behavior Decomposition | `agents/spec_analyzer.py` (perguntas fixas por critério) | o mesmo agente pede obrigações (contrato `obligations.v1`); uma chamada por spec, como hoje |
| Testability Engine | `agents/testability.py` (relatório separado) | `semantica/motor.py`: validação determinística (REQ-08) e as quatro dimensões; `testability.py` alimenta a viabilidade |
| Independent Decision Review | — | `semantica/revisor.py`: seleção, chamada isolada, comparação |
| Deterministic Quality Gate | `blocked_sets`, `pipeline` gate | `semantica/decisao.py` (decisão por obrigação, dependências) + gate atual estendido |
| Test Generation / Execution | `agents/test_generator.py`, `test_executor.py` | recebe obrigações liberadas; o teste cita OB-ids |
| Coverage & Traceability | `coverage_impact.py`, `rastreabilidade.py` | cobertura por obrigação (extensão × maturidade) |
| Qualification & Mutation | `test_quality.py`, `mutation/*` | sem mudança de regra; consomem OB-ids quando houver |
| Human Approval | `approvals.py`, `failure_reviews.py`, decisões do PRD | respostas a perguntas como decisões versionadas; reaproveitamento (REQ-16) |
| Quality Evidence | manifest, `indicators.v1` | manifest 1.2 com fontes, decisões e revisões; `indicators.v1` inalterado |

## 2. Fluxo de dados

```text
sdqe.json (sources[], tipos declarados)
   → intake: classifica, normaliza, registra fontes (hash)          [determinístico]
   → análise semântica: obrigações + achados + trechos               [IA isolada]
   → motor: confere trechos/refs, dimensões, dependências, dedup     [determinístico]
   → revisor: só decisões sensíveis, sem ver a decisão inicial       [IA isolada, teto]
   → decisão por obrigação + perguntas agrupadas                     [determinístico]
   → geração só das obrigações liberadas → execução → cobertura por obrigação
   → gate (padrão/oficial) → aprovações humanas → manifest/indicadores
```

A decisão final é sempre do Python. A IA propõe; nada que ela escreva vira resultado esperado
sem trecho conferido numa fonte com autoridade.

## 3. Contratos novos (rascunho; schemas publicados na M3)

### `Obligation`

```text
id: "OB-<CA>-<hash8>"         criterion_id, requirement_id
excerpt: str (literal do critério)       line_start, line_end
precondition, action, expected_result: str | null
observation: list[str]                   constraints: list[str]
depends_on: list[{id, kind: obrigatoria|informativa}]
missing_info: list[str]                  evidence: list[{source_id, excerpt, line}]
applicability: aplicavel|nao_aplicavel   inseparable: bool
severity: Critical|Warning|Info|null     testability, decision, feasibility (REQ-07)
decision_origin: nova|reaproveitada      decision_rules_version: str
```

### `Source`

```text
id, path, type, purpose, authority: define_comportamento|esclarece|contexto|localizacao
sha256, declared_by: pessoa|padrao
```

### `ClarificationQuestion`

```text
id, version (hash), missing, why, obligations[], decision_needed, source{id,line,excerpt}
group_key (causa), status: aberta|respondida
```

### `ReviewRecord`

```text
decision_id, trigger, model_effective, tokens, cost_usd, latency_s,
initial: {...}, reviewer: {...}, divergent: bool, reason, outcome: mantida|pendente_revisao
```

## 4. Compatibilidade

- `AnalysisReport` mantém `alerts`, `blocked_criteria`, `blocked_requirements`,
  `clarifications`; ganha `obligations`, `sources`, `questions`, `cause_groups`, `reviews`
  (opcionais). `blocked_criteria` passa a listar só critérios com decisão `bloqueado` (todas as
  obrigações bloqueadas); critérios `liberado_parcialmente` vão num campo novo
  (`partially_released_criteria`). Leitores 0.1.x continuam válidos.
- `CoverageReport` mantém `status` por critério; ganha `obligations` e `extent`/`maturity`.
- `indicators.v1` e seu schema não mudam (dashboard, PR #6).
- `schema_version` 1.2 nos documentos estendidos; leitores aceitam 1.0–1.2.

## 5. Custos e limites

- Análise: continua uma chamada por spec (mais tokens de saída pelas obrigações).
- Revisor: até 1 chamada por decisão sensível, teto por execução (HD-04).
- Sem laços entre agentes; nenhuma chamada repetida por falta de concordância.
