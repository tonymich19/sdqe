# P1: `especificar-testes` com IA real no Windows do Tony

**Data:** 05/12/2026, por volta de 23:15 UTC. **Commit:** `14cb630` (main com o PR #19).
**Onde:** `C:\repository\sdqe-validacao-020\p1-14cb630\` (clone, venv novo e cópias das demos;
saídas em `saidas\`, resumo em `resumo.md`). Claude CLI 2.1.336 (`claude.exe` do prefixo
`cli336`). Nenhum ato humano (`aprovar-test-spec`, `aprovar`, `decidir`) foi executado.

## Resultado

| Passo | Python | TS |
| --- | --- | --- |
| `diagnosticar` | 0 · isolada | 0 · isolada |
| `analisar` | 1 (Critical CA-005, esperado) · 2 chamadas · US$ 0,1765 | 1 · 1 chamada · US$ 0,0763 |
| `especificar-testes` | 0 · 5 critérios, 6 cenários, 0 descartados · 2 chamadas · US$ 0,0622 | 0 · 5 critérios, 6 cenários, 0 descartados · 2 chamadas · US$ 0,0497 |
| `especificar-testes` (2ª) | 0 · 5 inalterados · nenhuma chamada | 0 · igual |
| `recomendar` | 0 · 15 lacunas, 3 exploratórios, 3 E2E/API | 0 · igual |

Isolamento confirmado em todas as chamadas. CA-005 ficou fora da Test Spec (bloqueado). Nenhum
valor numérico inventado: 5, 6, 99, 100 e 150 estão na spec.

## Achados e o que mudou depois (branch `claude/project-thread-vo0ah6`)

| Achado | Tratamento |
| --- | --- |
| Passos e pré-condições sem respaldo na spec ("item cadastrado", "verificar registro de reserva", fluxo de carrinho com login) | Prompt `test-spec-2`: só entidades, ações e dados escritos na spec; proíbe fluxo de tela, carrinho, login, cadastro ou persistência não descritos. A revisão humana continua sendo a barreira (D-TS-03). |
| Estratégia `api`/`e2e` para funções puras, gerando sugestões E2E sem sentido | Prompt: na dúvida, o nível mais baixo; `api`/`e2e` só quando a spec descreve essa interface ou fluxo. Tony decidiu em 05/12 23:22 UTC: a Test Spec continua vendo só a spec, sem `app_context` (D-TS-06). |
| Recusa classificada como `valor_limite` em vez de `negativo`; cenário repetido com outro rótulo | Prompt: recusa = `negativo`; `valor_limite` só no ponto exato de fronteira escrita; um cenário por comportamento. |
| CA-005 (bloqueado) some do `RECOMENDACOES.md` | Nova lacuna `bloqueado_critical`. |
| `sdqe-test-spec.json` regravado sem mudança (só `generated_at`) | Sem mudança de conteúdo, o arquivo não é regravado. |
| Warning `CASO_NAO_COBERTO` não vira exploratório | Mantido: só `FRONTEIRA_ABERTA` e `DETALHE_EM_ABERTO` viram exploratório (D-TS-05). |

As mudanças de prompt ainda não rodaram com IA real; entram no ensaio geral depois do P2.
