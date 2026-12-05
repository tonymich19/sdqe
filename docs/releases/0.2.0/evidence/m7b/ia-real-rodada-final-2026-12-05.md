# IA real — rodada final dos 28 casos de desenvolvimento sobre a candidata congelada (05/12/2026, ~03:10 UTC)

Transcrição do relatório da execução no Windows do Tony (Remote Control). Arquivos originais em
`C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada-final-0512` (não copiados para cá):

- `golden-v2-relatorio.json` (35.788 bytes) SHA-256 cf2d2c7a790f249885e9b1987400cb1eaa3a2b67cab0ea1d7af20c4e40c6ad86
- `golden-v2-detalhe.json` (108.488 bytes) SHA-256 ca16b9dec7fd0c061222582929867796808fefca96806e59f5bc2b5635d19822
- `diagnosticar-exe-final-0512.txt`, `rodada-final-0512-console.txt`

Nenhuma expectativa, regra ou código foi mudado depois desta rodada (candidata congelada em
`congeladas.txt`; o commit 0c2a28b só acrescenta esse arquivo a 454cfcb).

## Ambiente

- Commit 0c2a28bf7f6bf0227ba331b91426bdf8016c0f0e (HEAD destacado, sem alterações locais).
  `sdqe --version`: `sdqe 0.1.3 (build git 0c2a28bf7f6b)`.
- CLI 2.1.336 pelo `claude.exe` do prefixo próprio; modelo efetivo claude-opus-5-5.
- `sdqe diagnosticar`: isolada (saída 0). `%USERPROFILE%\.claude\projects`: 40 antes, 40 depois
  do diagnóstico, 40 depois do Golden.
- Divisão reservada **não** executada.
- 39 chamadas, todas ok e isoladas; custo informado US$ 1,9566.

## Resultado contra a expectativa proposta (sem aprovação humana; placar 0/0)

22 passaram, 6 falharam, 0 não executados.

| Campo | Concordância |
| --- | --- |
| decision | 22/28 |
| testability | 26/28 |
| coverage.extent | 26/28 |
| obligation | 32/38 |
| finding | 14/15 |
| critical_inesperado | 25/28 |
| classificacao, sem_teste_funcional, descartado | 1/1, 1/1, 2/2 |

Histórico no mesmo split: 12349c2 9/15/4 → 92bf869 20/8/0 → 0c2a28b (congelada) 22/6/0.

Entre 92bf869 e 0c2a28b: passaram a passar G2-001, 003, 017, 034 (ajuste único, DEC-12.6);
seguem falhando G2-007, 011, 012, 019; passaram a falhar G2-008 e G2-040 (variação do modelo,
ver abaixo). Não houve ajuste depois desta rodada.

## Falhas e causa observada no detalhe

| Caso | Diferença | Causa no detalhe |
| --- | --- | --- |
| G2-007 | pendente em vez de liberado_parcialmente; Critical em "rapidamente" | DV-01 (Critical × Warning). A IA propôs "a mensagem \"Salvo\"" sem verbo (descartada) e deixou "deve exibir … a mensagem" sem obrigação (`parte_material_sem_obrigacao`) |
| G2-008 | pendente, sem cobertura possível | revisor independente divergiu nas obrigações (HUM-013); a IA também marcou "O relatório" como termo sem definição (Critical) e declarou informação ausente na geração |
| G2-011 | pendente, parcial | `missing_info` "Nome do status que a reserva recebe depois de cancelada" (`classificacao_incoerente`) e divergência do revisor |
| G2-012 | pendente | a IA não cobriu "não deve permitir duas reservas da mesma …" (`parte_material_sem_obrigacao`); "não gravada" agora é aceita |
| G2-019 | pendente; Critical em "de forma conveniente" | DV-01 e divergência do revisor em CA-002 e CA-003; `missing_info` (qual nome, para onde vai após sair) |
| G2-040 | CA-002 impossível e pendente | a IA emitiu RESULTADO_AUSENTE (Critical) além do termo "rápido"; pela TAX-01/TAX-05 "impossível" vence (DV-12). A IA não propôs obrigação e pôs o critério em `unresolved`; a obrigação implícita criada depois não é vista pela regra AC-216 (OBS-G2-NE-04) |

## Leitura

- Isolamento, custo e ausência de resíduos iguais às rodadas anteriores.
- Nenhuma falha vem de condição por ID do Golden; nenhuma expectativa foi ajustada.
- As 6 falhas caem em três grupos já registrados: decomposição pela IA (parte material sem
  obrigação), divergência do revisor que leva a pendente (HUM-013, comportamento conservador
  desejado) e conflito da taxonomia aprovada com a adjudicação proposta (DV-01, DV-12).
- Todas resultam em `pendente_revisao`: nenhuma libera algo que a expectativa bloqueia, nenhuma
  cobertura parcial aparece como integral.
