# Etapa 2 — Validação Python → Claude Code CLI → Pydantic

**Executada em 03/12/2026** no container de nuvem desta sessão (não no computador do Tony).
Ambiente: Claude Code CLI 2.1.335, Python 3.13.18, Pydantic 2.14.4.
Evidência bruta: `docs/evidencias/validacao-cli-2026-12-03.json`. Script: `scripts/validar_integracao_cli.py`.

Comando usado (escolha de implementação): `claude -p --output-format json --no-session-persistence --tools "" --json-schema <schema do modelo Pydantic>`, prompt pela entrada padrão, diretório de trabalho temporário vazio.

| Caso | Resultado real | Tempo |
| --- | --- | --- |
| 1. Resposta simples com schema | OK; `structured_output` = `{"status":"ok","numero":42}` validado por Pydantic | 2,3 s |
| 2. Pydantic mais estrito que o JSON Schema (validador "número par", pedido 7) | CLI devolveu 7 (o schema não carrega validadores Python); Pydantic rejeitou: `resposta_invalida` | 2,1 s |
| 3. Tempo limite de 0,5 s | `cli_tempo_esgotado` | 0,5 s |
| 4. Executável ausente | `cli_nao_encontrado`, sem tentar de novo | 0 s |
| 5. Modelo inexistente | Saída inesperada: código 1, envelope JSON com `is_error=true` porém `subtype="success"`; tratado como `cli_erro_reportado` com a mensagem do CLI | 1,4 s |
| 6. Revisão real de um trecho de especificação | OK; 9 alertas válidos (2 Critical, 4 Warning, 3 Info) | 12,7 s |

## Observações que viram regra no código

- O JSON Schema enviado ao CLI não expressa validadores customizados do Pydantic; por isso a validação Pydantic é sempre refeita no lado Python (caso 2).
- `subtype` não é confiável para detectar erro; o SDQE usa `is_error` e o código de saída (caso 5).
- O campo `structured_output` contém o objeto; `result` traz o mesmo conteúdo como texto e serve só de fallback.
- No caso 6, o modelo devolveu identificadores livres (ex.: "CA-001 — Mensurabilidade"). Por isso o contrato do Agente 1 exige `requirement_id`/`criterion_id` separados e o SDQE descarta alertas que citem IDs inexistentes.
- Custo observado por chamada simples: cerca de US$ 0,04 (campo `total_cost_usd`).
