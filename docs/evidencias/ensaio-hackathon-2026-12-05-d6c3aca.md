# Ensaio geral único do SDQE para o hackathon (main com P1 e P2)

**Data:** 05/12/2026, a partir de 23:50 UTC. **Commit:** `d6c3aca` (main com o merge do PR #18,
P2, e do PR #20, P1). Mesmo roteiro do ensaio em `e8a1951`, mais os comandos novos
`especificar-testes`, `recomendar`, `calibrar` e `ciclo --gate-risco`. Nenhum ato humano foi executado
(`aprovar`, `aprovar-suite`, `decidir`, `reclassificar`, `aprovar-test-spec`); entrada padrão vazia;
só dados sintéticos das demos.

## Resultado

**Sem regressão contra `e8a1951`.** Mesmos códigos de saída, 5/5 testes, mutation scores (75,0% e
77,8%), indicadores e Quality Gate reprovado/crítico. Nenhum traceback, timeout, erro `cli_*` ou
falha de IA. O único código 2 é `ciclo --gate-risco`, esperado porque as demos não declaram o bloco
`risk`.

## Container de nuvem (sem IA, Python 3.13)

| Verificação | Resultado |
| --- | --- |
| `scripts/verificar.sh` em `d6c3aca` | 0 · 1416 passaram, 2 pulados, 1 xfail · cobertura 94,02% |
| Demo Python: `ciclo --sem-ia` / `mutar` / `indicadores` / `calibrar` / `especificar-testes --sem-ia` / `recomendar` / `ciclo --sem-ia --gate-risco` | 1 · 75,0% · 0 · 0 · 0 · 0 · 2 |
| Demo TS: mesmos comandos | 1 · 77,8% · 0 · 0 · 0 · 0 · 2 |

## Windows do Tony com IA real (Claude CLI 2.1.336, `claude.exe` do prefixo `cli336`)

Clone e venv novos em `C:\repository\sdqe-validacao-020\ensaio-d6c3aca\` (saídas em `saidas\`,
resumo em `resumo.md`). `sdqe --version`: `0.1.3 (build git d6c3aca9cba9)`. `diagnosticar`: 0,
isolada, efetivo `claude-opus-5-5`.

| Comando | Python | TS |
| --- | --- | --- |
| `analisar` | 1 · C1 W6 I1 | 1 · C1 W5 I2 |
| `especificar-testes` (IA, prompt test-spec-2) | 0 · 5 critérios com proposta, 1 cenário cada, CA-005 sem Test Spec (Critical), 5 pendentes de aprovação | 0 · igual |
| `recomendar` | 0 · 16 lacunas (5 cobertura não medida, 5 comportamento ausente, 5 Test Spec pendente, 1 bloqueado por Critical), 3 exploratórias | 0 · 16 lacunas, 3 exploratórias |
| `ciclo` | 1 · C1 W5 I1 · 5/5 (2º ciclo: 1 · 5/5, testes mantidos) | 1 · C1 W5 I1 · 5/5 |
| `mutar` | 0 · 75,0% | 0 · 77,8% |
| `mutar-spec --sem-ia` | 0 · N/A | 0 · N/A |
| `indicadores` | 0 · Gate reprovado/crítico | 0 · Gate reprovado/crítico |
| `calibrar` | 0 · Critical que não bloqueia 0; consistência 4/6 em 3 execuções | 0 · Critical que não bloqueia 1 (ver ENS-10); consistência 5/6 |
| `ciclo --sem-ia --gate-risco` | 2 · "exige o bloco 'risk'" | 2 · idem |

- IA: 19 chamadas, 0 falhas, cerca de US$ 0,97 (e8a1951: 17, US$ 0,95). As chamadas a mais são do
  `especificar-testes` (2 por demo, cerca de US$ 0,05 cada); o 2º ciclo Python fez 3 chamadas (antes 5).
- Painel: `npm ci`, `npm run build` e `build.mjs --dados` com código 0.
- Warning e Info variam ±1 entre execuções (texto da IA); o Critical CA-005 apareceu em todas.

## Observações novas

| ID | Observação | Efeito |
| --- | --- | --- |
| ENS-10 | Quando a IA deixa o CA-005 como `pendente_revisao` (ENS-02), o `calibrar` o conta em "Critical que não bloqueia", porque a métrica conta toda obrigação Critical com decisão diferente de `bloqueado`. No mesmo ciclo o critério não recebeu testes e a cobertura o contou como bloqueado | É rótulo, não liberação indevida. Ao vivo o número pode sair 0 ou 1. Separar `pendente_revisao` de liberado na métrica fica para depois do evento, com autorização do Tony |
| ENS-11 | `especificar-testes` não imprime as linhas de custo de IA e de isolamento que `analisar` e `ciclo` imprimem | Os dados estão no `manifest.json` da execução |
