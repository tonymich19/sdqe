# SDQE 0.2.0 — Auditoria do avaliador do Golden v2 (05/12/2026)

Pedido do Tony de 05/12 (02:14 UTC), item 10. Antes desta auditoria o avaliador
(`src/sdqe/golden_v2.py` em 4c9af7e) comparava decisão, testabilidade, extensão da cobertura,
obrigações (por trecho, com pareamento frouxo), achados (só pelo canal de alertas, com
problemas aceitos sem severidade), descartes e Critical inesperado. `excluded`, viabilidade e
dependências ficavam "registrados, não comparados": foi assim que o G2-031 passou sem o
CA-002 (DEF-GOLDEN-002). O mutation testing do avaliador antigo detectou 5 de 12 mutações
materiais (`evidence/m7c/mutacao-avaliador.txt`).

## Estados do resultado

| Estado | Quando | Conta no placar? |
| --- | --- | --- |
| `passou` (Passed) | todo campo obrigatório comparado e igual | sim, se aprovado por pessoa |
| `falhou` (Failed) | algum campo obrigatório divergente | sim, se aprovado |
| `nao_avaliado` (Not evaluated) | nenhum divergente, mas algum campo obrigatório sem comparador | sim, como não aprovado |
| `nao_executado` (Not executed) | sem IA, ou análise não gerada | não (aparece à parte) |
| `fixture_invalida` (Invalid fixture) | a própria expectativa tem defeito (ver abaixo) | sim, como não aprovado |
| `pendente_revisao_humana` (Pending human review) | campo `approval` do resultado, independente do estado: expectativa sem aprovação humana presa à versão | não |

Fixture inválida: resposta simulada fora do contrato; trecho de obrigação esperado que não
está no documento; critério citado na expectativa (exclusão, dependência, `criteria`) que não
existe na entrada; fonte de evidência esperada que o caso não declara.

## Ausente, nulo e lista vazia

Não são equivalentes. `depends_on`, `evidence_sources`, `coverage.excluded`, `criteria` e
`operational` são `None` quando a expectativa não fala do assunto e lista (talvez vazia)
quando fala. A tabela diz o que acontece em cada caso.

## Matriz de comparação

| Campo | Tipo | Obrigatoriedade | Semântica | Comparador | Normalização | Valor ausente | Divergência | Teste de regressão |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `decision` | enum | obrigatório | decisão agregada do caso | igualdade com `case_decision` | nenhuma | não se aplica (sempre presente) | falhou | test_golden_v2_runner, M08 |
| `testability` | enum | obrigatório | testabilidade agregada | igualdade com `case_testability` | nenhuma | não se aplica | falhou | M08 |
| `coverage` | objeto | obrigatório | cobertura possível | ver subcampos | — | — | — | — |
| `coverage.extent` | enum | obrigatório | extensão possível da cobertura | igualdade com `coverage_extent` (NA fora do denominador) | nenhuma | não se aplica | falhou | M08 |
| `coverage.excluded` | lista de `{criterion, reason}` | obrigatório quando presente | critérios marcados não aplicáveis na spec | conjunto igual ao dos critérios `nao_aplicavel` | IDs exatos | `None`: check `nao_aplicavel_inesperado` exige nenhuma exclusão; `[]`: compara vazio | falhou | M01, test_runner_contrato |
| `coverage.excluded.criterion` | ID | obrigatório | critério excluído | parte do conjunto acima | exato | — | falhou | M01 |
| `coverage.excluded.reason` | texto | obrigatório | motivo escrito na spec | igualdade com `not_applicable_reason` | `_norm` (aspas, espaços, caixa, pontuação final) | motivo obtido ausente ou vazio = divergente | falhou | M11 |
| `coverage.feasibility` | texto (formato antigo) | obrigatório quando presente | viabilidade num valor só | sem comparador | — | — | caso `nao_avaliado` até revisar para `operational` | test_runner_contrato |
| `coverage.note` | texto | informativo | explicação | nenhum | — | — | — | declarado no resumo |
| `criteria` | lista de IDs | obrigatório (functional_spec) | critérios reconhecidos | igualdade com `criteria_found` | ordenado | `None`: deriva das linhas `- CA-000` da entrada; tipo não funcional sem critério escrito: não se aplica | falhou | M01, test_nao_aplicavel_cabecalho |
| `obligations` | lista | obrigatório | obrigações esperadas, exaustiva | quantidade igual (sem as NA) + pareamento um a um | — | lista vazia = nenhuma obrigação | falhou | M07, M12 |
| `obligations.excerpt` | texto literal | obrigatório | trecho do resultado | igual; ou esperado contido no obtido; ou obtido contido no esperado cobrindo ≥ 80% dele; cada obtido serve a um esperado só | `_norm` | trecho fora do documento = fixture inválida | falhou | M12 |
| `obligations.decision` | enum | obrigatório | decisão da obrigação | igualdade | nenhuma | — | falhou | M04 |
| `obligations.testability` | enum | obrigatório | testabilidade da obrigação | igualdade | nenhuma | — | falhou | M03 |
| `obligations.depends_on` | lista de `{id, kind}` | obrigatório quando presente | dependências da obrigação | conjunto `id:kind` igual | exato | `None`: não avaliado (declarado); `[]`: nenhuma dependência | falhou | M05 |
| `obligations.depends_on.id` | ID | idem | critério de que depende | parte do conjunto | exato | ID inexistente na entrada = fixture inválida | falhou | M05 |
| `obligations.depends_on.kind` | enum | idem | obrigatória ou informativa | parte do conjunto | exato | — | falhou | M05 |
| `obligations.evidence_sources` | lista de IDs | obrigatório quando presente | fontes que sustentam a obrigação | conjunto igual ao das evidências obtidas | exato | `None`: não avaliado; fonte não declarada no caso = fixture inválida | falhou | M09 |
| `obligations.missing_info` | lista de texto | informativo | o que falta | nenhum | — | — | — | declarado no resumo |
| (obtido) trechos e evidências | — | obrigatório sempre | toda obrigação obtida está no documento e toda evidência na fonte citada | `trechos_conferidos` | `_norm` | — | falhou | M10 |
| `findings` | lista | obrigatório | achados esperados | presença na lista canônica (alertas e problemas) | código em minúsculas; `FINDING_CODES` | lista vazia = só o Critical inesperado é conferido | falhou | M02 |
| `findings.category` | código | obrigatório | categoria do achado | igualdade de código canônico | minúsculas | — | falhou | M02 |
| `findings.severity` | enum | obrigatório | severidade | algum achado do código com a severidade esperada | — | — | falhou | M02 |
| `findings.about` | texto | informativo | do que se trata | nenhum | — | — | — | declarado no resumo |
| (obtido) Critical inesperado | — | obrigatório sempre | nenhum Critical fora dos esperados, em qualquer canal | `critical_inesperado` | código canônico | — | falhou | test_achados_canonicos |
| `operational` | objeto | obrigatório quando presente | viabilidade operacional (REQ-23) | ver subcampos | — | `None` sem formato antigo: viabilidade fora desta expectativa (declarado) | — | M06 |
| `operational.needs` | lista de enum | idem | o que a execução precisa controlar | conjunto igual à união das necessidades obtidas | — | — | falhou | M06 |
| `operational.availability` | enum | idem | disponibilidade no ambiente | todas as obrigações com o valor esperado | — | padrão `nao_determinada` | falhou | M06 |
| `input.document` | texto | obrigatório | entrada | base dos trechos e critérios | — | — | — | — |
| `input.document_type` | enum | obrigatório | tipo do documento | igualdade com `intake.effective_type` em tipo não funcional | — | ausente = functional_spec | falhou | test_golden_v2_runner |
| `input.sources` | lista | opcional | fontes declaradas | base das evidências | — | — | — | test_fontes |
| `input.simulated_ai_answer` | objeto | opcional | resposta fixa no contrato da análise | validação pelo contrato | — | fora do contrato = fixture inválida | — | test_golden_v2_runner |
| `input.expected_discarded` | lista | obrigatório quando presente | o que deve sumir | ausência no resultado | caixa | — | falhou | test_golden_v2_runner |
| `input.expected_feasibility` | texto (formato antigo) | obrigatório quando presente | viabilidade | sem comparador | — | — | `nao_avaliado` | test_runner_contrato |
| `approval` | objeto | — | aprovação humana presa à versão | `effective_approval` | — | sem registro = `pendente_revisao_humana` | — | test_golden_v2_runner |
| `version` / `history` | inteiro / lista | — | versão comparada e anteriores | o relatório usa só a versão atual | — | — | — | test_golden_020 |
| `split` | enum | — | desenvolvimento ou avaliação | a reservada só roda com `--incluir-reservada` | — | — | — | test_golden_v2_runner |
| `justification` | texto | informativo | argumento da expectativa | nenhum | — | — | — | declarado no resumo |

## Campos que o Golden ainda não tem

Contradições têm categoria própria de achado (`contradicao`, comparada como achado). Estado de
revisão por obrigação é a decisão `pendente_revisao`. Comportamentos inseparáveis são
conferidos pela quantidade de obrigações e pelo pareamento um a um (M12). Origem das
evidências: `evidence_sources` e `trechos_conferidos`. Nenhum desses exige campo novo.
