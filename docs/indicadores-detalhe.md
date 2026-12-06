# Detalhe dos itens (indicators 1.1): campo → fonte

> Gerado por `scripts/gerar_tabela_detalhe.py` a partir de `src/sdqe/indicadores/detalhe.py`. Não edite à mão: o teste `tests/unit/test_indicadores_detalhe_doc.py` falha se o documento divergir do código.

Regras (M4.0, ajustes 1, 2 e 5 do Tony):

- Cada campo de `detail` vem de um único papel (`role`), e cada papel tem a própria evidência em `detail.sources[].evidence`, com a lista `fields` dos campos copiados dele. O detalhe nunca usa "a primeira evidência do item".
- O valor é copiado do objeto de origem, sem cálculo. Uma chave ausente na origem não é inventada: o campo vai para `detail.unavailable_fields` (ausente ≠ zero ≠ vazio). Um valor `null` ou `[]` presente na origem é copiado como está.
- O `sdqe indicadores --verificar` relê cada fonte pela mesma tabela e acusa `detalhe_divergente` ou `detalhe_sem_fonte`.
- Registros humanos (`traceability`, `failure_reviews`) são listas de entradas, cada uma com a própria evidência e `used_for_state`. Entrada inválida, incompatível ou desatualizada aparece só como histórico (`used_for_state: false`), nunca como confirmação.

## `alerta` (specification_quality)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `code` | alerta | analysis.json | `/alerts/{i}` | `code` | valor integral |
| `source` | alerta | analysis.json | `/alerts/{i}` | `source` | valor integral |
| `message` | alerta | analysis.json | `/alerts/{i}` | `message` | valor integral |
| `requirement_id` | alerta | analysis.json | `/alerts/{i}` | `location/requirement_id` | valor integral |
| `criterion_id` | alerta | analysis.json | `/alerts/{i}` | `location/criterion_id` | valor integral |
| `line` | alerta | analysis.json | `/alerts/{i}` | `location/line` | valor integral |
| `suggestion` | alerta | analysis.json | `/alerts/{i}` | `suggestion` | valor integral |
| `term` | alerta | analysis.json | `/alerts/{i}` | `term` | valor integral |
| `reclassification` | alerta | analysis.json | `/alerts/{i}` | `severity_reclassification` | só original, to, by, on, origin, confirmed_by |

## `problema` (specification_quality)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `code` | problema | analysis.json | `/semantic_problems/{j} (ref do problema)` | `code` | valor integral |
| `criterion_id` | problema | analysis.json | `/semantic_problems/{j} (ref do problema)` | `criterion_id` | valor integral |
| `obligation_id` | problema | analysis.json | `/semantic_problems/{j} (ref do problema)` | `obligation_id` | valor integral |
| `message` | problema | analysis.json | `/semantic_problems/{j} (ref do problema)` | `message` | valor integral |

## `criterio` (requirement_coverage)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `requirement_id` | requisito | coverage.json | `/requirements/{r}` | `requirement_id` | valor integral |
| `requirement_title` | requisito | coverage.json | `/requirements/{r}` | `title` | valor integral |
| `text` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `text` | valor integral |
| `status` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `status` | valor integral |
| `kind` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `kind` | valor integral |
| `open_parts` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `open_parts` | valor integral |
| `note` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `note` | valor integral |
| `extent` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `extent` | valor integral |
| `maturity` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `maturity` | valor integral |
| `exception` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `exception` | valor integral |
| `tests` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `tests` | só test_id, name, file, outcome |
| `manual_result` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `manual_result` | só status, path, observed, executed_by, executed_at |

## `criterio_conformidade` (specification_compliance)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `requirement_id` | requisito | coverage.json | `/requirements/{r}` | `requirement_id` | valor integral |
| `requirement_title` | requisito | coverage.json | `/requirements/{r}` | `title` | valor integral |
| `text` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `text` | valor integral |
| `status` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `status` | valor integral |
| `kind` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `kind` | valor integral |
| `open_parts` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `open_parts` | valor integral |
| `note` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `note` | valor integral |
| `extent` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `extent` | valor integral |
| `maturity` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `maturity` | valor integral |
| `exception` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `exception` | valor integral |
| `tests` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `tests` | só test_id, name, file, outcome |
| `manual_result` | criterio | coverage.json | `/requirements/{r}/criteria/{c}` | `manual_result` | só status, path, observed, executed_by, executed_at |
| `traceability[]` | entrada | registros_humanos.json | uma evidência por entrada | `/traceability/{n}` | só 7 chaves: test, criteria, coverage, origin, author, valid, invalid_reasons + `evidence`, `used_for_state` |
| `failure_reviews[]` | entrada | registros_humanos.json | uma evidência por entrada | `/failure_reviews/{n}` | só 7 chaves: item, kind, confirmed_origin, reviewed_by, reviewed_at, valid, invalid_reasons + `evidence`, `used_for_state` |

## `teste` (test_pass_rate)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `name` | resultado | execution.json | `/results/{k}` | `name` | valor integral |
| `file` | resultado | execution.json | `/results/{k}` | `file` | valor integral |
| `outcome` | resultado | execution.json | `/results/{k}` | `outcome` | valor integral |
| `message` | resultado | execution.json | `/results/{k}` | `message` | valor integral |
| `duration_s` | resultado | execution.json | `/results/{k}` | `duration_s` | valor integral |
| `criterion_ids` | resultado | execution.json | `/results/{k}` | `criterion_ids` | valor integral |
| `quality` | qualidade | test_quality.json (execução complementar) | `/tests/{q}` | `(objeto inteiro)` | só level, defects (só code, detail), detects_violation |

## `mutante_codigo` (code_mutation_score)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `operator` | mutante | mutation.json | `/mutants/{k}` | `family` | valor integral |
| `file` | mutante | mutation.json | `/mutants/{k}` | `file` | valor integral |
| `line` | mutante | mutation.json | `/mutants/{k}` | `line` | valor integral |
| `column` | mutante | mutation.json | `/mutants/{k}` | `column` | valor integral |
| `original` | mutante | mutation.json | `/mutants/{k}` | `original` | valor integral |
| `replacement` | mutante | mutation.json | `/mutants/{k}` | `replacement` | valor integral |
| `killing_tests` | mutante | mutation.json | `/mutants/{k}` | `killing_tests` | valor integral |
| `equivalence_justification` | mutante | mutation.json | `/mutants/{k}` | `equivalence_justification` | valor integral |
| `duration_s` | mutante | mutation.json | `/mutants/{k}` | `duration_s` | valor integral |

## `mutante_spec` (specification_mutation_score)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `requirement_id` | mutante | spec_mutation.json | `/mutants/{k}` | `mutant/requirement_id` | valor integral |
| `criterion_id` | mutante | spec_mutation.json | `/mutants/{k}` | `mutant/criterion_id` | valor integral |
| `operator` | mutante | spec_mutation.json | `/mutants/{k}` | `mutant/operator` | valor integral |
| `original_text` | mutante | spec_mutation.json | `/mutants/{k}` | `mutant/original_text` | valor integral |
| `mutated_text` | mutante | spec_mutation.json | `/mutants/{k}` | `mutant/mutated_text` | valor integral |
| `rationale` | mutante | spec_mutation.json | `/mutants/{k}` | `mutant/rationale` | valor integral |
| `invalid_reason` | mutante | spec_mutation.json | `/mutants/{k}` | `invalid_reason` | valor integral |
| `relevant_tests` | mutante | spec_mutation.json | `/mutants/{k}` | `relevant_tests` | valor integral |
| `killing_tests` | mutante | spec_mutation.json | `/mutants/{k}` | `killing_tests` | valor integral |
| `needs_human_review` | mutante | spec_mutation.json | `/mutants/{k}` | `needs_human_review` | valor integral |
| `equivalence_justification` | mutante | spec_mutation.json | `/mutants/{k}` | `equivalence_justification` | valor integral |
| `ai_equivalence_claim` | mutante | spec_mutation.json | `/mutants/{k}` | `ai_equivalence_claim` | valor integral |
| `implementation_origin` | mutante | spec_mutation.json | `/mutants/{k}` | `implementation_origin` | valor integral |

## `impacto` (change_impact)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `previous` | impacto | impact.json | `(raiz)` | `previous` | só 18 chaves: spec_path, spec_sha256, app_sha256, tests_sha256, git_commit, prd_sha256, label, config_sha256, approvals_sha256, test_approvals_sha256, suite_approval_sha256, manual_results_sha256, failure_reviews_sha256, equivalences_sha256, spec_equivalences_sha256, traceability_sha256, spec_mutants_sha256, prd_decisions_sha256 |
| `current` | impacto | impact.json | `(raiz)` | `current` | só 18 chaves: spec_path, spec_sha256, app_sha256, tests_sha256, git_commit, prd_sha256, label, config_sha256, approvals_sha256, test_approvals_sha256, suite_approval_sha256, manual_results_sha256, failure_reviews_sha256, equivalences_sha256, spec_equivalences_sha256, traceability_sha256, spec_mutants_sha256, prd_decisions_sha256 |
| `requirements` | impacto | impact.json | `(raiz)` | `requirements` | valor integral |
| `criteria` | impacto | impact.json | `(raiz)` | `criteria` | valor integral |
| `tests_to_review` | impacto | impact.json | `(raiz)` | `tests_to_review` | valor integral |
| `unchanged` | impacto | impact.json | `(raiz)` | `unchanged` | valor integral |
| `prd_rules_changed` | impacto | impact.json | `(raiz)` | `prd_rules_changed` | valor integral |
| `criteria_to_revalidate` | impacto | impact.json | `(raiz)` | `criteria_to_revalidate` | valor integral |

## `contexto_gate` (quality_gate.gate_context)

| Campo | Papel | Artefato | Origem | Caminho | Projeção |
|---|---|---|---|---|---|
| `risk_gate` | manifest | manifest.json | `(raiz)` | `risk_gate` | valor integral |
| `exceptions` | cobertura | coverage.json | `(raiz)` | `exception_criteria` | valor integral |

## Trecho (`evidence[].excerpt`)

Copiado do objeto apontado pela evidência, cortado em 500 caracteres com "…". Outros artefatos e ponteiros ficam com `excerpt: null`.

| Artefato | Ponteiro | Campo |
|---|---|---|
| coverage.json | `^/requirements/\d+/criteria/\d+$` | `text` |
| execution.json | `^/results/\d+$` | `message` |
| mutation.json | `^/mutants/\d+$` | `original` |
| spec_mutation.json | `^/mutants/\d+$` | `mutant/original_text` |
