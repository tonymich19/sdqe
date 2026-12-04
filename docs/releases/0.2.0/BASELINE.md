# SDQE 0.2.0 — Baseline (estado anterior à implementação)

Medido em 04/12/2026, 22:00 UTC, no container de nuvem, antes de qualquer alteração de código.

## 1. Identificação

| Item | Valor |
| --- | --- |
| Commit de partida | `864b61bcde989cd01f4f1d418b9a0b0d681acf45` (`main`, merge do PR #4) |
| Versão | `0.1.3` (`pyproject.toml`); `sdqe --version` → `sdqe 0.1.3 (build git 864b61bcde98)` |
| Branch da iniciativa | `claude/project-thread-hogd83` (igual à `main` no início) |
| PRs anteriores | #1 (0.1.0), #2 (0.1.1), #3 (0.1.2), #4 (0.1.3/M1 dashboard), #5 (README): todos na `main`. #6 (M2 Design System) aberto em rascunho, fora desta iniciativa |
| Python local / CI | 3.13.18 / 3.12 |
| Claude Code CLI no container | 2.1.337 (não validado; lista validada = {2.1.336}) |

## 2. Suíte do próprio SDQE (`scripts/verificar.sh`)

| Verificação | Resultado |
| --- | --- |
| `ruff check` | sem problemas |
| `ruff format --check` | 95 arquivos formatados |
| `mypy src` (strict) | sem problemas em 53 arquivos |
| `pytest --cov --cov-fail-under=90` | **925 passaram, 1 pulado** (o teste com CLI real, `-m live`), 97 s |
| Cobertura de linhas+ramos | **93,53%** (6.949 instruções, 326 não cobertas) |

Saída bruta: `evidence/m0/baseline-verificar.txt`. Nenhum teste com IA real foi rodado no M0.

## 3. Mapa de funcionalidades

### Implementadas (com testes)

| Comando / módulo | Função | Testes principais |
| --- | --- | --- |
| `sdqe analisar` / `spec_analyzer.py` | estrutura RF/CA + revisão semântica por perguntas fixas por critério; severidade por categoria; bloqueio por critério | `tests/unit/test_spec.py` |
| `sdqe prd` / `prd_analysis.py` | perguntas do PRD antes da spec; decisões versionadas (`- Regra:`, `- Versão:`) | `tests/integration/test_fluxo_prd.py` |
| `sdqe ciclo` / `pipeline.py` | análise → geração → execução → cobertura → impacto; estados e Quality Gate | `tests/integration/test_cycle.py`, `tests/unit/test_estados.py`, `tests/unit/test_quality_gate.py` |
| `aprovar`, `aprovar-testes`, `aprovar-suite` | classificação e aprovação humana | `tests/integration/test_aprovacao_testes.py` |
| `sdqe impacto` | diferença entre specs | `test_cycle.py` |
| `sdqe mutar` / `mutation/engine.py` | mutação do código | `tests/integration/test_adapters_and_mutation.py`, `tests/unit/test_mutation_rules.py` |
| `sdqe mutar-spec` | mutação da spec | `tests/integration/test_spec_mutation.py`, `tests/unit/test_spec_mutation_rules.py` |
| `sdqe qualificar` | escada de qualificação dos testes | `tests/integration/test_quality_ladder.py` |
| `sdqe golden` | Golden Dataset (26 casos, `golden/casos.json` 2026-12-04.3) | `tests/unit/test_golden.py` |
| `sdqe benchmark` | estabilidade da análise, referência humana, TP/TN/FP/FN | `tests/integration/test_benchmark.py` |
| `sdqe normalizar-alertas` | agrupamento lexical de termos entre execuções | `tests/unit/test_alert_normalization.py` |
| `sdqe divergencias` | histórico de decisões por critério | `tests/unit/test_decision_log.py` |
| `sdqe diagnosticar` / `llm/isolamento.py` | sonda sintética de isolamento | `tests/unit/test_isolamento.py`, `test_estados.py` |
| `sdqe revisar-falha`, `sdqe rastrear` | origem de falha e revisão de asserções por pessoa | `tests/integration/test_revisar_falha.py`, `test_rastrear.py` |
| `sdqe indicadores` | `indicators.v1` + `--verificar` | `tests/unit/test_indicadores*.py`, `tests/integration/test_indicadores_cli.py` |
| Adaptadores | `python-pytest`, `node-test`, `comando` (Kotlin/Gradle, Jest) | `test_adapters_and_mutation.py`, `test_command_adapter.py` |
| Empacotamento | `scripts/empacotar.sh`, `scripts/instalar.sh`, `BUILD` | `test_estados.py::test_build_*` |

### Parcialmente implementadas

| Item | Estado | Fonte |
| --- | --- | --- |
| `sdqe testabilidade` | relatório com classes automático/manual/híbrido/indeterminado; **não ligado à geração** | `docs/decisoes-de-implementacao.md` §6.5 |
| Cobertura parcial | por critério (`coberto_parcial` com `open_parts`), não por obrigação | §6.8, rodada 6 |
| Normalização de alertas | lexical, entre execuções; não agrupa causa raiz dentro de uma execução | §6.7 |
| Comparação com PRD | uma fonte complementar (PRD); sem registro de fontes nem autoridade declarada | `spec_analyzer._prd_*` |
| Classificação humana de mutantes (N-05) | não existe | `encerramento-m1.md` |

### Planejadas / inexistentes (alvo da 0.2.0)

Classificação documental, normalização sem perda de outros formatos (Gherkin, casos manuais,
planos), registro de fontes, decomposição em obrigações, dimensões separadas
(severidade/testabilidade/decisão/viabilidade), revisor independente, deduplicação por causa
raiz, perguntas específicas, dependências entre critérios, critérios não aplicáveis,
reaproveitamento de decisões revisadas, cobertura por obrigação.

## 4. Regressões históricas que já têm teste

- D-01..D-15, D-17..D-22: cada um com teste nomeado em `docs/mudancas-0.1.2.md`; os 23 nomes
  foram conferidos e **existem** em `tests/unit/test_estados.py` (ver `REGRESSION_PLAN.md`).
- D-16: **sem teste automatizado** (só validação real de autenticação).
- P-01..P-15 (0.1.1): testes por arquivo, não por nome; mapeados um a um em `REGRESSION_PLAN.md`.
  P-08 (resíduos em `~/.claude/projects`) e P-13 (Quickstart) só têm validação manual/real.

## 5. Divergências entre documentação e implementação

| ID | Divergência | Onde | Destino |
| --- | --- | --- | --- |
| DIV-01 | O console imprime "Critérios bloqueados por Critical: … (os demais seguem)" mesmo quando todos estão bloqueados | `src/sdqe/pipeline.py` (resumo da análise) | SEM-005 |
| DIV-02 | `docs/decisoes-de-implementacao.md` §6.6 diz "Tokens não são medidos porque o CLI informa custo"; o benchmark mede tokens desde a 0.1.1 (`benchmark.py` `TOKEN_KEYS`) | doc desatualizada | corrigir na 0.2.0 (OBS-DOC-01) |
| DIV-03 | §6.5: `sdqe testabilidade` não alimenta a geração; o guia apresenta a testabilidade como etapa do fluxo | `docs/decisoes-de-implementacao.md`, `docs/guia.md` | SEM-002 / M3 |
| DIV-04 | §9 registra como débito técnico "critérios com termos amplos" (pedir esclarecimento da parte indefinida, cobertura parcial) sem prazo | `docs/decisoes-de-implementacao.md` §9 | SEM-002 |
| DIV-05 | O docstring de `spec_analyzer.py` diz que a severidade sai da categoria por regra fixa; a 0.2.0 pede dimensões separadas — não é divergência hoje, mas conflita com a política de 14:03 | `spec_analyzer.py` | HD-01 |
| DIV-06 | Perguntas de esclarecimento são moldes fixos ("O que exatamente X inclui…?", "Como a rejeição deve ser sinalizada?") | `spec_analyzer._checks_to_findings` | SEM-004, SEM-006 |

## 6. Linha de base semântica disponível

- Benchmark de 30 execuções (spec `invoice-spec-v6`, 18 critérios, referência humana de
  04/12 14:03/14:37): ver `docs/evidencias/benchmark-0.1.1.md`. Concordância de bloqueio 99,6%
  (Opus), severidade 86,5%, 15 de 18 critérios oscilam, revocação de Critical **não medida**.
- Esse benchmark é da **0.1.1**. A 0.1.2 não mudou a análise semântica (mudanças de estado,
  métricas, mensagens); a baseline da 0.2.0 deve ser medida de novo com a 0.1.2/0.1.3 e com a
  referência nova (ver `BENCHMARK_PROTOCOL.md`).
- A "avaliação semântica da 0.1.2" citada no prompt (documentos de naturezas diferentes) **não
  foi encontrada** no repositório nem nos arquivos do projeto. Os achados SEM-* estão
  registrados a partir do prompt e corroborados no código quando possível (ver
  `HISTORICAL_FINDINGS.md`). Pedido ao Tony em HD-05.
