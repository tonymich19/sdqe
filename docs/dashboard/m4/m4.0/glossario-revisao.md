# M4.0 — Glossário dos códigos de motivo, para revisão do Tony

Decisão D-M40-02: o glossário fica no núcleo (`src/sdqe/indicadores/glossario.py`), é escrito por pessoa e revisado pelo Tony. A IA nunca escreve estas mensagens e o painel não traduz código por conta própria. O documento 1.1 leva só os códigos que aparecem nele (`glossary.reasons`); um código emitido que não está na tabela vai para `glossary.undefined`.

Escopo: códigos de `items[].reasons`, `items[].limitations` e `limitations` do indicador. Os motivos do indicador (`reasons[]` com `code`/`text`) já trazem o próprio texto desde o 1.0 e não entram aqui.

Como revisar: marque cada linha como **ok**, **trocar por: …** ou **remover**. Nenhum texto foi publicado como aprovado; enquanto o Tony não revisar, a tabela vale como proposta.

Códigos dinâmicos: `roteiro_{status}` vem do status do resultado manual (`pendente`, `falhou`, `invalido`, `desatualizado`); `rastreabilidade_*` vem da checagem do registro de rastreabilidade.

## Motivo do estado do critério (specification_compliance, `items[].reasons`)

| Código | Mensagem proposta | Aparece nos exemplos | Decisão do Tony |
|---|---|---|---|
| `teste_com_defeito` | A falha foi revisada por pessoa e atribuída ao teste, não ao código. | — | |
| `spec_em_revisao` | A falha foi revisada por pessoa e atribuída à especificação, que está em revisão. | — | |
| `sem_teste` | Critério automatizável sem teste ligado. | demo-python, demo-ts | |
| `nao_medido` | Critério não medido nesta execução. | — | |
| `bloqueado_critical` | Critério bloqueado por alerta Critical na especificação. | — | |
| `teste_nao_executou` | Ao menos um teste do critério não executou. | — | |
| `evidencia_experimental` | Coberto só por teste de origem experimental (sem aprovação humana). | demo-python, demo-ts | |
| `evidencia_nao_verificavel` | A conformidade não pode ser conferida: falta o hash do coverage.json ou dos registros humanos no manifest. | — | |
| `assercoes_nao_revisadas` | Nenhuma pessoa registrou o que as asserções do teste verificam para este critério. | — | |
| `rastreabilidade_nao_verificavel` | O registro de rastreabilidade não tem hash do teste: não há como conferir se é o teste executado. | — | |
| `rastreabilidade_desatualizada` | O registro de rastreabilidade deixou de valer: o teste ou o critério mudou depois da revisão. | — | |
| `rastreabilidade_incompativel` | O registro de rastreabilidade não corresponde ao arquivo de teste executado nesta execução. | — | |
| `excecao_humana` | Liberado por exceção humana autorizada: não é comprovação de conformidade. | — | |
| `roteiro_ausente` | Critério manual sem resultado de roteiro registrado. | — | |
| `roteiro_sem_evidencia` | Roteiro manual marcado como aprovado sem evidência ou sem quem executou. | — | |
| `roteiro_pendente` | Roteiro manual pendente de execução. | — | |
| `roteiro_falhou` | Roteiro manual executado com falha. | — | |
| `roteiro_invalido` | Resultado de roteiro manual inválido. | — | |
| `roteiro_desatualizado` | Resultado de roteiro manual desatualizado: o critério mudou depois da execução. | — | |

## Limitação do indicador (`limitations`)

| Código | Mensagem proposta | Aparece nos exemplos | Decisão do Tony |
|---|---|---|---|
| `registros_humanos_ausentes` | A execução não tem registros_humanos.json: revisões de falha e de rastreabilidade não puderam ser lidas. | — | |
| `tpr_nao_mede_cobertura` | Test Pass Rate mede só os testes executados; não mede cobertura da especificação. | demo-python, demo-ts | |

Exemplos: `docs/dashboard/m4/m4.0/exemplos/` (gerados por `tests/fixtures/indicadores-1.0/gerar_exemplos.py`). Nos três cenários congelados `glossary.undefined` está vazio.
