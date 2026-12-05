# IA real — rodada final dos 33 casos de desenvolvimento sobre a candidata c3996f7 (05/12/2026)

Transcrição do relatório da execução no Windows do Tony (Remote Control). Arquivos originais em
`C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada-final2-0512` (não copiados):

- `golden-v2-relatorio.json` (75.951 bytes) SHA-256 1893befb2500c79fb2d7a3a7b02de45d50ccd98a27614e15f10e6fe583300ffc
- `golden-v2-detalhe.json` (125.635 bytes) SHA-256 3059e37543fbee0aa2e1d6414965d7911178cfd137cc40a9a61bb04dc169f0f1
- `diagnosticar-exe-final2-0512.txt`, `rodada-final2-0512-console.txt`

Nada foi mudado depois desta rodada: as duas rodadas de correção do §29 já foram usadas.

## Ambiente

- Commit c3996f7 (HEAD destacado, sem alterações). `sdqe 0.1.3 (build git c3996f7f5ca9)`.
- CLI 2.1.336 do prefixo próprio; modelo efetivo claude-opus-5-5; `sdqe diagnosticar`: isolada.
- `%USERPROFILE%\.claude\projects`: 40 antes, 40 depois do diagnóstico, 40 depois do Golden.
- 42 chamadas, todas ok e isoladas; custo informado US$ 2,2841. Reservada não executada.

## Resultado contra a expectativa proposta (placar 0/0: nada aprovado)

19 passaram, 14 falharam, 0 não avaliados, 0 fixture inválida, 0 não executados (33 casos).

| Campo | Concordância |
| --- | --- |
| decision | 25/33 |
| testability | 30/33 |
| coverage.extent | 30/33 |
| criterios_reconhecidos | 30/30 |
| obrigacoes (quantidade) | 25/33 |
| obligation | 33/44 |
| dependencias | 1/2 |
| finding | 15/16 |
| critical_inesperado | 30/33 |
| trechos_conferidos | 32/33 |
| excluidos, motivo_exclusao, nao_aplicavel_inesperado | 1/1, 1/1, 32/32 |
| necessidades_operacionais, disponibilidade_ambiente | 3/3, 3/3 |
| classificacao, sem_teste_funcional, descartado | 1/1, 1/1, 2/2 |

## As 14 falhas, por causa

| Grupo | Casos | Causa observada no detalhe |
| --- | --- | --- |
| A. Granularidade (DV-18) | G2-001, 011, 012, 034, 042 | a IA dividiu em mais obrigações do que a expectativa lista (ex.: "a API deve responder 422" e "não criar o cliente"); o comparador novo exige a mesma quantidade e o pareamento um a um |
| B. Defeito do avaliador achado nesta rodada | G2-031 | `trechos_conferidos` confere também a obrigação do critério não aplicável, cujo texto leva o marcador movido pelo parser; o comportamento do SDQE está certo (CA-002 reconhecido, excluído, com motivo) — DEF-RUN-003 |
| C. Defeito do motor achado nesta rodada | G2-029 | duas obrigações com o mesmo ID (mesmo trecho "Then a reserva deve ser <resultado>") num cenário com Examples — DEF-GHK-001; necessidade operacional citando o Background vira `trecho_nao_conferido` |
| D. Parte não resolvida com obrigação implícita | G2-003, 015, 040 | a IA não propôs obrigação e pôs o critério inteiro em `unresolved`; o filtro do AC-216 não vê a obrigação implícita e o critério fica pendente em vez de bloqueado (OBS-G2-RF-01, agora em 3 casos) |
| E. Divergências já em decisão | G2-007, 019, 040 | DV-01 (Critical × Warning), DV-13 (dependência obrigatória × informativa), DV-12 (impossível × indeterminada) |
| F. Variação do modelo e expectativas propostas | G2-014, 046 | G2-014 v2: a IA declarou "em qual operação a senha é informada" como ausente (parcial) e o revisor divergiu; G2-046: a IA não viu fronteira aberta em "entre R$ 100 e R$ 500" (DV-14) |

Comparação no mesmo split: 12349c2 9/15/4 (28) → 92bf869 20/8/0 (28) → 0c2a28b 22/6/0 (28)
→ c3996f7 19/14/0 (33, avaliador mais estrito). Dos 28 casos antigos, 15 passaram agora; dos 5
novos (G2-042..046), 3 passaram.

## Leitura

- Isolamento, resíduos e custo estáveis. Nenhum resultado foi ajustado.
- Toda falha resulta em `pendente_revisao`, `liberado_parcialmente` ou mais obrigações: nenhuma
  libera o que a expectativa bloqueia, nenhuma cobertura parcial aparece como integral, nenhum
  Critical some.
- O avaliador mais estrito mostrou problemas que o antigo escondia (grupos A, B e C).
