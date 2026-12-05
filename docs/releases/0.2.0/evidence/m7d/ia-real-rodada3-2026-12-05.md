# IA real — rodada 3 dos 33 casos de desenvolvimento sobre a candidata congelada 0b90477 (05/12/2026)

Transcrição do relatório da execução no Windows do Tony (Remote Control). Arquivos originais em
`C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada3-0512` (não copiados):

- `golden-v2-relatorio.json` (85.306 bytes) SHA-256 7ea9bdae82023dff8ad2c5da3e46c9a30469f05e568e0bc106f3cd5c7a12e218
- `golden-v2-detalhe.json` (127.278 bytes) SHA-256 35f8dc43ba1c7a10d20fe14732f3f19bc34e5beea0e851fe1b3900cc7bbc9f70
- `diagnosticar-rodada3.txt`, `rodada3-console.txt`

Nada foi mudado depois desta rodada; não há rodada 4.

## Ambiente

- Commit 0b90477 (HEAD destacado, sem alterações). `sdqe 0.1.3 (build git 0b90477b2f8b)`.
- CLI 2.1.336 do prefixo próprio; modelo efetivo claude-opus-5-5; `sdqe diagnosticar`: isolada.
- `%USERPROFILE%\.claude\projects`: 40 antes, 40 depois do diagnóstico, 40 depois do Golden.
- 48 chamadas, todas ok e isoladas; custo informado US$ 2,5168. Reservada não executada.

## Resultado contra a expectativa proposta (placar 0/0: nada aprovado)

24 passaram, 9 falharam, 0 não avaliados, 0 fixture inválida, 0 não executados (33 casos).

| Campo | Concordância | Campo | Concordância |
| --- | --- | --- | --- |
| decision | 25/33 | obligation | 35/47 |
| testability | 29/33 | obrigacoes (quantidade, informativo) | 27/33 |
| coverage.extent | 28/33 | dependencias | 2/2 |
| criterios_reconhecidos | 30/30 | finding | 16/16 |
| critical_inesperado | 32/33 | ids_unicos | 33/33 |
| trechos_conferidos | 33/33 | excluidos, motivo, texto original, origem, denominador | 1/1 cada |
| necessidades_operacionais | 2/3 | disponibilidade_ambiente | 3/3 |
| classificacao, sem_teste_funcional, descartado | 1/1, 1/1, 2/2 | nao_aplicavel_inesperado | 32/32 |

## Os 9 que falharam

| Caso | Divergência | Direção |
| --- | --- | --- |
| G2-004 | "o status deve mudar para Cancelada" parcial (esperado total) | conservadora |
| G2-007 v2 | obrigação "exibir … Salvo" não proposta como esperado; "gravar o registro" parcial; caso pendente | conservadora |
| G2-008 | "O relatório deve ser gerado" pendente (esperado liberado parcial) | conservadora |
| G2-011 | uma das duas partes parcial (esperado total) | conservadora |
| G2-012 | parte material perdida pela decomposição da IA ("não deve permitir duas reservas…"); caso pendente | conservadora (o motor também viu a perda) |
| G2-017 | pendente/parcial e necessidades a mais (relógio, processo externo, dados) | conservadora |
| G2-019 v2 | painel e qualificador pendentes (esperado liberado/bloqueado); "O usuário deve conseguir" reprovado pelo avaliador como resultado a mais (OBS-R3-01) | conservadora + falso negativo do avaliador |
| G2-042 | as duas partes parciais (esperado total) | conservadora |
| G2-046 | IA emitiu Critical para "entre R$ 100 e R$ 500": bloqueado/indeterminada (esperado Warning, liberado parcial) | conservadora (DV-14) |

Nenhuma falha libera o que a expectativa bloqueia, nenhuma cobertura parcial aparece como
integral, nenhum resultado inventado foi aceito, nenhum Critical esperado sumiu.

Os defeitos da rodada 3 se confirmam na IA real: G2-031 (DEF-RUN-003), G2-029 (DEF-GHK-001) e
G2-003, 015, 040 (OBS-G2-RF-01) passaram; IDs únicos 33/33; trechos conferidos 33/33.

Série no split de desenvolvimento: 12349c2 9/15/4 (28) → 92bf869 20/8/0 (28) → 0c2a28b 22/6/0
(28) → c3996f7 19/14/0 (33, avaliador mais estrito) → 0b90477 24/9/0 (33, avaliador D-19).
