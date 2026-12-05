# IA real — rodada consolidada dos 28 casos de desenvolvimento (05/12/2026, ~02:45 UTC)

Transcrição do relatório da execução no Windows do Tony (Remote Control). Arquivos originais em
`C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada-rc-0512` (não copiados para cá):

- `golden-v2-relatorio.json` SHA-256 B7ADC6113C1F6B1FB65BBA3874703C133DE281DC01EC5C9302E16766A6BBABB8
- `golden-v2-detalhe.json` SHA-256 75C6A7D7241CF9F6B878D1B2F9D85F8A9B15DAAAF7FBE39265817A221BBC8EBA
- `diagnosticar-exe-rc-0512.txt`, `rodada-rc-0512-console.txt`

## Ambiente

- Commit 92bf869 (HEAD destacado, sem alterações locais, sem commit). CLI 2.1.336 pelo
  `claude.exe` do prefixo próprio. Modelo pedido opus, efetivo claude-opus-5-5.
- `sdqe diagnosticar`: isolada. `%USERPROFILE%\.claude\projects`: 40 entradas antes, 40 depois.
- `golden/semantica-v2.json` SHA-256 e1169800…797695d; `decision_rules_version` 0.2.0-m7.1.
- Divisão reservada **não** executada.
- 40 chamadas, todas ok e isoladas; custo informado US$ 1,9978; 6 tokens de entrada e 392 a
  1825 de saída por chamada (entrada vem quase toda do cache).

## Resultado contra a expectativa proposta (sem aprovação humana; placar 0/0)

20 passaram, 8 falharam, 0 não executados (antes, na rodada de 00:45 com 12349c2: 9/15/4).

| Campo | Concordância |
| --- | --- |
| decision | 21/28 |
| testability | 24/28 |
| coverage.extent | 24/28 |
| obligation | 34/38 |
| finding | 13/15 |
| critical_inesperado | 26/28 |
| classificacao, sem_teste_funcional, descartado | 1/1, 1/1, 2/2 |

Passaram: G2-004, 006, 008, 009, 014, 015, 016, 020, 022, 023, 025, 026, 028, 029, 031, 033,
036, 037, 039, 040.

## Falhas e causa observada no detalhe

| Caso | Diferença | Causa no detalhe |
| --- | --- | --- |
| G2-001 | CA-002 parcial | `missing_info` "Como a recusa é sinalizada (código, mensagem)" → `classificacao_incoerente` |
| G2-011 | parcial | `missing_info`: sinal da recusa, status após cancelar, quando a reserva "começou" (fronteira) |
| G2-034 | parcial | `missing_info` "Forma de consultar os clientes existentes" (meio de observação) |
| G2-012 | pendente, parcial | IA propôs "não gravada" (sem verbo de obrigação, descartada) e deixou "não deve permitir…" sem obrigação; sinal da recusa em `missing_info` |
| G2-003 | pendente em vez de bloqueado | a IA repetiu o critério inteiro em `unresolved_parts`, além da obrigação já bloqueada |
| G2-007 | pendente; Critical | IA propôs "a mensagem \"Salvo\"" (sem verbo) para tirar "rapidamente"; parte material sem obrigação; DV-01 |
| G2-017 | achado `assincrono_incompleto` ausente | "processamento noturno" não está no vocabulário de assíncrono; IA não declarou `asynchronous` |
| G2-019 | pendente; Critical | revisor independente divergiu (HUM-013 → pendente); DV-01 |
