# Ensaio geral do SDQE para o hackathon, repetido na main com o Human Override

**Data:** 05/12/2026, entre 21:42 e 21:55 UTC. **Pedido:** Tony, 05/12 21:41 UTC.
**Commit:** `e8a1951` (main com o merge do PR #15, Human Override). Mesmo roteiro do ensaio em
`58c5e9a` (`ensaio-hackathon-2026-12-05.md`). Nenhum código do núcleo foi alterado. Nenhum ato
humano (`aprovar`, `aprovar-suite`, `decidir`, `decidir --confirmar`) foi executado; entrada padrão
vazia em todos os comandos. Só dados sintéticos das demos.

## Resultado

**Sem regressão contra `58c5e9a`.** Mesmos códigos de saída, mutation scores e indicadores; nenhum
traceback, timeout, erro `cli_*` ou código 2. Sem decisão humana, o Quality Gate é `reprovado`, sem
exceções, e nenhuma linha do Human Override aparece.

## Container de nuvem (sem IA, Python 3.13)

| Verificação | Resultado |
| --- | --- |
| `scripts/verificar.sh` | 0 · 1348 passaram, 2 pulados, 1 xfail · cobertura 94,22% |
| CI da main em `e8a1951` | `verificar`, `painel`, `visual`: sucesso |
| Demo Python: `ciclo --sem-ia` / `mutar` / `indicadores` | 1 (esperado) · 5/5 · MS 75,0% · 0 (gate reprovado/crítico) |
| Demo TS: `ciclo --sem-ia` / `mutar` / `indicadores` | 1 (esperado) · 5/5 · MS 77,8% · 0 (gate reprovado/crítico) |

## Windows do Tony com IA real (Claude CLI 2.1.336, Python 3.12.10, Node 22.23.2)

Clone e venv novos em `C:\repository\sdqe-validacao-020\ensaio-e8a1951\`. `sdqe --version`:
`0.1.3 (build git e8a1951c8958)`. `diagnosticar`: 0, isolada, efetivo `claude-opus-5-5`.

| Demo | `analisar` | `ciclo` | `mutar` | `mutar-spec --sem-ia` | `indicadores` |
| --- | --- | --- | --- | --- | --- |
| Python | 1 · C1 W4 I2 | 1 · C1 W5 I1 · 5/5 (2º ciclo: 1 · 5/5, testes mantidos) | 0 · 75,0% | 0 · N/A | 0 · Gate reprovado/crítico |
| TS | 1 · C1 W5 I1 | 1 · C1 W6 I1 · 5/5 | 0 · 77,8% | 0 · N/A | 0 · Gate reprovado/crítico |

- IA: 17 chamadas, 0 falhas, cerca de US$ 0,95 (0512: 16 chamadas, US$ 0,93); isolada em todas.
- O Critical é o mesmo (CA-005, "prazo razoável") e as decisões por critério são as mesmas. Cada
  execução com IA trouxe 1 Warning a mais (variação de texto da IA). O 2º ciclo Python fez 5
  chamadas (antes 4).
- Campos novos, aditivos, todos vazios: `analysis.json`/`coverage.json` 1.3,
  `coverage.exception_criteria = []`, `requirement_coverage.counts.exception = 0`; nenhum
  `excecao_humana`; não existe `decisoes-humanas.jsonl`.
- Painel: `npm ci` 0 (mesmos 7 avisos de vulnerabilidade, ENS-08), `npm run build` 0,
  `build.mjs --dados` com os dados reais da demo Python 0.

## Workflow consultivo no GitHub Actions

Workflow temporário só na branch `claude/project-thread-txt5bn` (commit `e9b1cd1`, removido no
commit seguinte), igual ao modelo com AJUSTE 1 = `exemplos/demo-estoque-python` e AJUSTE 2 =
`e8a1951`. Execução: https://github.com/tonymich19/sdqe/actions/runs/47573354892

- Job verde; `sdqe ciclo --sem-ia` completo, "Execução: 5/5 passaram", código real 1.
- Aviso: `reprovado (problemas de qualidade) (código 1)`. Artefato `sdqe-evidencias` (6.607 bytes).
- Segue o aviso do GitHub sobre ações em Node.js 20.
- O modelo `exemplos/ci/sdqe-consultivo.yml` passa a fixar `e8a1951`.

## Consumidores do status `aprovado_com_excecoes`

| Consumidor | Resultado |
| --- | --- |
| `pipeline` (console, `manifest.json`) | produz o status e a linha "aprovado com exceções"; testado em `tests/integration/test_human_override.py` |
| `indicadores` (`indicators.v1`) | aceita e classifica como "atencao", nunca "adequado" (mesmos testes) |
| Painel (validador AJV + Overview) | documento real da demo com o status trocado para `aprovado_com_excecoes`, aberto no Chromium: mostra "Aprovado com exceções" (callout informativo), 0 erros. Controle com um status inexistente: o painel recusa o documento. Variante e2e `gate-aprovado-com-excecoes` verde no CI |
| CI consultivo | `tests/unit/test_ci_consultivo.py`: código 0 + `aprovado_com_excecoes` vira aviso "aprovado com exceções", nunca "aprovado" |
| Golden, benchmark, rastreabilidade | não leem o status do Quality Gate |

**Nenhum consumidor da main recusa o status.** Quem recusaria é uma cópia antiga do painel ou um
script externo com o schema anterior a `e8a1951`. O status só aparece depois de uma decisão
humana confirmada num terminal, que este ensaio não executou (Art. V); por isso a prova do painel
usa um documento editado, não uma execução real com exceção.

## Observações

As observações ENS-01..08 do ensaio anterior continuam válidas (ENS-02, rótulo do CA-005
oscilando entre "bloqueados" e "pendentes de revisão", apareceu de novo). Nova:

| ID | Observação | Efeito |
| --- | --- | --- |
| ENS-09 | Sem IA, um termo subjetivo como "adequado" não vira Critical; o CI consultivo roda `--sem-ia` | O CI do evento não mostra esse tipo de Critical; ele só aparece na revisão com IA |
