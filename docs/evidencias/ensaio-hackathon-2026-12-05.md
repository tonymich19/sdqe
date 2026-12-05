# Ensaio geral do SDQE para o hackathon (P0 de estabilidade)

**Data:** 05/12/2026, entre 19:54 e 20:15 UTC. **Pedido:** Tony, 05/12 19:53 UTC.
**Commit:** `58c5e9a` (main com os PRs 7, 8, 10 e 11). Nenhum código foi alterado. Nenhum ato
humano (`aprovar`, `aprovar-suite`, `decidir`) foi executado. Só dados sintéticos das demos.

## Resultado

**O fluxo completo roda na main sem erro.** Não houve traceback, timeout ou erro do CLI, e não
houve execução incompleta (código 2). Os códigos 1 de `analisar` e `ciclo` são o Quality Gate
documentado em `docs/guia.md`: Critical em CA-005 ("prazo razoável") e classificação sem aprovação.

## Container de nuvem (sem IA, Python 3.13, Node 22.23.5)

| Verificação | Resultado |
| --- | --- |
| `scripts/verificar.sh` | 0 · 1310 passaram, 2 pulados, 1 xfail · cobertura 94,09% |
| CI da main em `58c5e9a` | `verificar`, `painel`, `visual`: sucesso |
| Demo Python: `ciclo --sem-ia` / `mutar` / `indicadores` | 1 (esperado) · 5/5 · MS 75,0% · 0 |
| Demo TS: `ciclo --sem-ia` / `mutar` | 1 (esperado) · 5/5 · MS 77,8% |

## Windows do Tony com IA real (Claude CLI 2.1.336, Python 3.12.10, Node 22.23.2)

`sdqe diagnosticar`: 0, isolada, modelo efetivo `claude-opus-5-5`.

| Demo | `analisar` | `ciclo` | `mutar` | `mutar-spec --sem-ia` | `indicadores` |
| --- | --- | --- | --- | --- | --- |
| Python | 1 · C1 W3 I2 | 1 · C1 W4 I1 · 5/5 (2º ciclo: 1 · 5/5, testes mantidos) | 0 · 75,0% | 0 · N/A | 0 · Gate reprovado/crítico |
| TS | 1 · C1 W4 I1 | 1 · C1 W5 I1 · 5/5 | 0 · 77,8% | 0 · N/A | 0 · Gate reprovado/crítico |

- IA: 16 chamadas com dados do projeto, 0 falhas, cerca de US$ 0,93 (preço de tabela); "isolada
  em todas as sessões verificadas" em todas as execuções com IA.
- Estabilidade entre os dois ciclos Python: mesma decisão por critério e mesmo Critical; os 4
  Warnings mudam de conteúdo (variação de texto da IA, não de decisão).
- Painel: `npm ci` e `npm run build` com 0; `node scripts/build.mjs --dados <indicators.v1.json>`
  gerou o painel com os dados reais da demo Python (não aberto no navegador). Não existe
  `sdqe painel` (é do M5).

Saídas completas no Windows do Tony: `C:\repository\sdqe-validacao-020\ensaio-0512\saidas\` e
`resumo.md`.

## Observações (não corrigidas; nenhuma impede o evento)

| ID | Observação | Efeito |
| --- | --- | --- |
| ENS-01 | `sdqe --version` diz 0.1.3 num commit que já tem a 0.2.0 | Só rótulo; a versão não foi trocada porque não houve release |
| ENS-02 | CA-005 aparece como "bloqueados" no 1º ciclo Python e como "pendentes de revisão" nas outras execuções, com o mesmo Critical | Rótulo instável no console; pode confundir numa demonstração |
| ENS-03 | O 1º `ciclo`, logo depois de `analisar`, diz "especificação sem mudanças desde o último ciclo" | Mensagem imprecisa: o estado anterior veio do `analisar` |
| ENS-04 | `mutar-spec --sem-ia` dá N/A (9 Invalid `sem_implementacao`) nas demos | Esperado pelo código; para mostrar um score é preciso rodar com IA |
| ENS-05 | "Critical sem resolução" = 5 (Python) e 3 (TS), com 1 Critical por execução | Parece contar o histórico; não investigado |
| ENS-06 | Specification Compliance 0,0% com Test Pass 100% | Correto: a suíte é experimental, sem aprovação humana |
| ENS-07 | Mutantes sobreviventes no limite `>`→`>=` e `0`→`1` nas duas linguagens | Lacuna real da suíte gerada |
| ENS-08 | `npm ci` do painel avisa 7 vulnerabilidades (5 moderadas, 2 críticas) | Só devDependencies do painel; não investigado |
