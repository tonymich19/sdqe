# P1 — Test Specification e Test Recommendations

**Data:** 05/12/2026. **Status:** desenho aprovado pelo Tony em 05/12/2026 22:50 UTC ("Aprovar como proposto", D-TS-01 a D-TS-05).
**Base:** Constituição 1.0.0 (CONST-001), Artigos III, IV, V e VII; roadmap P1; lacunas do
`docs/constituicao/ADERENCIA.md` (Art. III parcial, Art. IV falta, C-6).

## Objetivo

Criar a etapa 2 do Art. III como artefato próprio, revisável por pessoa **antes** da
implementação dos testes, e um relatório de recomendações (manuais, exploratórias, E2E e lacunas).

Fluxo: Product Spec → **Test Spec** (`sdqe especificar-testes`) → revisão humana
(`sdqe aprovar-test-spec`) → Test Implementation (`sdqe ciclo`) → Execution → Qualification →
**Recomendações** (`sdqe recomendar`).

## Decisões de desenho (pedem aprovação do Tony)

- **D-TS-01 Quem escreve a Test Spec.** O Agente 2 propõe com IA, num passo separado da geração
  de código. Cada cenário cita um trecho literal do critério ou da descrição do requisito; o
  Python confere o trecho, e cenário sem trecho conferido é descartado e listado. Valor que a spec
  não escreve nunca entra no cenário. Com `--sem-ia`, sai um esqueleto determinístico: um cenário
  por critério, tipo `nao_classificado` e estratégia `nao_definida`, para a pessoa completar.
- **D-TS-02 Formato.** Fonte única versionada `sdqe-test-spec.json`, editável por pessoa, e
  `test-spec/TEST-SPEC.md` gerado para leitura. Rodar de novo só propõe para critério sem Test
  Spec ou cujo texto mudou; `--refazer CA-xxx` força. Uma Test Spec aprovada nunca é sobrescrita.
- **D-TS-03 Revisão humana.** `sdqe aprovar-test-spec CA-001 --por "Nome" [--motivo]` grava em
  `sdqe-test-spec-aprovacoes.json` quem, quando, o hash do critério e o hash dos cenários.
  A aprovação expira se o critério ou os cenários mudarem. Respeita `approval.approvers`.
  Nenhum agente aprova; nada é promovido sozinho.
- **D-TS-04 Ligação com a geração (opcional).** Sem Test Spec, o `ciclo` faz exatamente o que faz
  hoje (a demo não muda). Com Test Spec aprovada, os cenários aprovados entram no pedido ao
  gerador. Com `"test_spec": {"exigir_aprovacao": true}` no `sdqe.json`, critério sem Test Spec
  aprovada não recebe teste gerado e aparece como "aguardando Test Spec", nunca como coberto.
  Padrão: `false`.
- **D-TS-05 Recomendações determinísticas.** `sdqe recomendar` não chama IA: lê a Test Spec e a
  última execução (análise, cobertura, mutação quando houver) e grava
  `.sdqe/runs/<id>/recommendations.json` e `RECOMENDACOES.md`. Recomendação não é aprovação nem
  cobertura e não muda o código de saída.

## Modelo do cenário

| Campo | Valores |
| --- | --- |
| `id` | `CEN-CA-001-01` |
| `criterion_id`, `requirement_id` | da spec |
| `dimension` | `funcional` ou `nao_funcional` |
| `behavior` (funcional, Art. IV) | `caminho_feliz`, `caminho_alternativo`, `negativo`, `erro`, `valor_limite`, `regra_de_negocio`, `transicao_de_estado`, `nao_classificado` |
| `quality` (não funcional) | `desempenho`, `seguranca`, `usabilidade`, `acessibilidade`, `confiabilidade`, `compatibilidade`, `manutenibilidade`, `portabilidade` |
| `strategy` (Art. IV, independente do comportamento) | `manual`, `exploratorio`, `unitario`, `componente`, `integracao`, `api`, `e2e`, `nao_definida` |
| `quote` | trecho literal conferido |
| `preconditions`, `steps`, `expected` | condições, passos e resultado esperado tirados da spec |
| `origin` | `ia`, `sem_ia`, `humano` |

## Recomendações (D-TS-05)

Cada item traz critério, cenário quando houver, motivo e o artefato que o originou.

- **Manuais:** cenários com estratégia `manual`; critérios classificados manuais sem resultado
  registrado.
- **Exploratórias:** cenários `exploratorio`; critérios com `fronteira_aberta` ou
  `detalhe_em_aberto`; cenários não funcionais; critérios com exceção humana (Human Override).
- **E2E:** cenários `e2e` ou `api` sem teste automático passando. É sugestão; o SDQE não gera E2E.
- **Lacunas:** critério sem teste, com cobertura parcial, só com teste experimental, com falha, não
  medido, sem Test Spec, com Test Spec não aprovada ou expirada, e mutantes sobreviventes.
  Comportamentos do Art. IV ausentes na Test Spec aparecem como "verificar se aplicável", nunca
  como defeito.

## Critérios de aceite (TDD)

- TS-CA-01: `especificar-testes --sem-ia` cria um cenário por critério elegível, `nao_classificado`/`nao_definida`, sem chamar IA.
- TS-CA-02: critério com Critical que bloqueia não recebe cenário e aparece em `skipped` com o motivo.
- TS-CA-03: cenário proposto pela IA com trecho que não está no critério nem na descrição é descartado e listado.
- TS-CA-04: valores fora das listas fechadas de `behavior`, `quality` e `strategy` são rejeitados na validação.
- TS-CA-05: rodar de novo não altera a Test Spec de critério inalterado; `--refazer` força; Test Spec aprovada nunca é sobrescrita.
- TS-CA-06: `aprovar-test-spec` exige `--por`, respeita `approvers` e grava hashes; não há aprovação sem comando humano.
- TS-CA-07: editar um cenário ou o critério expira a aprovação.
- TS-CA-08: sem Test Spec, o pedido ao gerador e a impressão digital ficam idênticos aos de hoje.
- TS-CA-09: com Test Spec aprovada, os cenários aprovados entram no pedido ao gerador.
- TS-CA-10: com `exigir_aprovacao=true`, critério sem Test Spec aprovada não recebe teste e não conta como coberto.
- TS-CA-11: `recomendar` gera as quatro listas a partir dos artefatos, sem IA, e funciona sem Test Spec (só lacunas e manuais da cobertura).
- TS-CA-12: `recomendar` sem execução anterior avisa e não inventa cobertura.
- TS-CA-13: `TEST-SPEC.md` mostra a situação de revisão por critério (pendente, aprovada, expirada).

## Fora do escopo

Dashboard e indicadores; cobertura por cenário (os testes continuam ligados por `CA-xxx`);
execução de testes não funcionais; Golden para a Test Spec.

## Decisão posterior

- **D-TS-06 (Tony, 05/12/2026 23:22 UTC):** a Test Spec continua recebendo só a spec, nunca o
  `app_context` nem o código. A estratégia sai pela regra do nível mais baixo do prompt
  `test-spec-2` e a pessoa corrige na revisão.
