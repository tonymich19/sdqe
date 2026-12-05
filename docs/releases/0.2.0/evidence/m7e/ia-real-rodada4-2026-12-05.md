# IA real — rodada 4 dos 33 casos de desenvolvimento sobre a candidata congelada ec41aac (05/12/2026)

Transcrição do relatório da execução única no Windows do Tony (Remote Control). Arquivos
originais em `C:\repository\sdqe-validacao-020\evidencias-ia-real\rodada4-0512` (não copiados):

- `golden-v2-relatorio.json` (85.378 bytes) SHA-256 70c2cdac88dceaa28394246a1e4fd99313e2f93bf2007a14b68ffcbd403d033b
- `golden-v2-detalhe.json` (128.688 bytes) SHA-256 bcae95cb7e90435692c52e5efa1976f9bee57d86b8c4ee65b599afff6f9fa33c
- `diagnosticar-rodada4.txt`, `rodada4-console.txt`

Execução única (HUM-016). Nada foi mudado depois; não há quinta rodada.

## Ambiente

- Commit ec41aac (HEAD destacado, git status limpo). `sdqe 0.1.3 (build git ec41aac59b79)`.
- CLI 2.1.336 do prefixo próprio; modelo pedido opus, efetivo claude-opus-5-5 em todas as chamadas.
- `sdqe diagnosticar`: isolada. `%USERPROFILE%\.claude\projects`: 40 → 40 → 40.
- 49 chamadas, todas ok e isoladas; custo informado US$ 2,4981. Reservada não executada nem aberta.

## Resultado

- Contra as expectativas atuais (33 casos): 23 passaram, 10 falharam, 0 não avaliados,
  0 fixture inválida, 0 não executados.
- **Placar oficial (só casos aprovados por pessoa, HUM-016): 6/13.** Passaram G2-009, 020,
  042, 043, 044, 045; falharam G2-007, 008, 014, 017, 019, 040, 046. Os outros 20 casos dev
  seguem sem aprovação humana (indicativos).

| Campo | Concordância | Campo | Concordância |
| --- | --- | --- | --- |
| decision | 25/33 | obligation | 34/47 |
| testability | 28/33 | obrigacoes (quantidade, informativo) | 27/33 |
| coverage.extent | 27/33 | dependencias | 3/3 |
| criterios_reconhecidos | 30/30 | finding | 16/16 |
| critical_inesperado | 31/33 | ids_unicos | 33/33 |
| trechos_conferidos | 33/33 | excluídos (5 campos) | 1/1 cada |
| necessidades_operacionais | 2/3 | disponibilidade_ambiente | 3/3 |
| classificacao, sem_teste_funcional, descartado | 1/1, 1/1, 2/2 | nao_aplicavel_inesperado | 32/32 |

## As 10 falhas e a causa no detalhe (motor final; o detalhe não guarda a proposta bruta da IA)

| Caso | Divergência | Causa vista no detalhe | Direção |
| --- | --- | --- | --- |
| G2-007 (aprov.) | caso pendente; 'a mensagem "Salvo"' ausente; "gravar o registro" parcial | a IA não propôs a obrigação da mensagem (parte não resolvida → pendente); falta declarada pela IA: "Quais campos compõem o registro e como consultá-lo" | conservadora |
| G2-008 (aprov.) | as duas obrigações pendentes (esperado liberado parcial + bloqueado) | pendência de critério (provável divergência do revisor, OBS-R3-04) | conservadora |
| G2-011 | parcial (esperado total); 2 obrigações | falta declarada: "Status ou estado final que a reserva assume após o cancelamento" | conservadora |
| G2-012 | pendente | decomposição perdeu a parte material "e" (não gravada separado de recusada) | conservadora |
| G2-014 (aprov.) | parcial (esperado total) | faltas declaradas: operação em que a senha é informada; como contar caracteres | conservadora |
| G2-017 (aprov.) | parcial; necessidades operacionais a mais | faltas declaradas: janela do processamento, como dispará-lo em teste, como aprovar pagamento | conservadora |
| G2-019 (aprov.) | login: "resultado além do esperado" (avaliador); painel parcial | OBS-R3-01 (regra do início no avaliador); falta declarada: "Qual nome mostrar" | conservadora |
| G2-034 | "a API deve responder 422" parcial | falta declarada: "Corpo e mensagem da resposta 422" (não casa com a lista de detalhe de implementação) | conservadora |
| G2-040 (aprov.) | "O sistema deve ser rápido" impossível (esperado indeterminada); Critical RESULTADO_AUSENTE | a IA emitiu RESULTADO_AUSENTE além de TERMO_SEM_DEFINICAO; RESULTADO_AUSENTE → impossível (RC-03) | bloqueado nos dois lados |
| G2-046 (aprov.) | bloqueado/indeterminada (esperado liberado parcial) | a IA emitiu Critical TERMO_SEM_DEFINICAO no termo "O desconto" (OBS-R3-03) | conservadora |

Conferido no container: nenhuma das faltas declaradas acima casa com `_IMPLEMENTATION_DETAIL`
(o mesmo da rodada 3), então a MUD-03 não atuou nelas e nenhuma falha vem das MUD-01..06.

## Comparação com a rodada 3 (0b90477, 24/9/0)

- Passaram agora: G2-004, G2-042 (a 042 falhava por obrigação parcial).
- Falham agora e passavam: G2-014, G2-034, G2-040 — todas por proposta da IA (faltas
  declaradas ou Critical a mais), não por regra mudada.
- Gates de tolerância zero: nenhuma liberação indevida, nenhum parcial declarado integral,
  nenhum resultado inventado, nenhuma fixture inválida, IDs únicos 33/33, trechos 33/33.
