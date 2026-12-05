# Human Override — evidências de implementação (05/12/2026)

Branch `claude/project-thread-txt5bn`, PR #15 (rascunho). Base: `main` em `791af5f`.
Nada foi mergeado, publicado ou marcado com tag. A `main` validada para o hackathon não mudou.

## Revisão da spec pelo próprio SDQE (IA real, Windows do Tony, `claude-opus-5-5`)

| Rodada | Spec | Execução | Critérios | Critical | Warning | Info | Custo |
|---|---|---|---|---|---|---|---|
| 1 | v1 | `20261205T203550Z-5296cf` | 27 | 3 | 14 | 1 | US$ 0,63 |
| 2 | v2 | `20261205T204133Z-c7661a` | 37 | 0 | 9 | 2 | US$ 0,85 |
| 3 | v3 | `20261205T204618Z-9a0db9` | 46 | 0 | 16 | 1 | US$ 1,60 |

Saídas e runs: `C:\repository\sdqe-validacao-020\human-override-revisao\` (no computador do Tony).
A condição da HO-001 (revisão da v2 satisfatória) foi cumprida: 0 Critical, nenhum critério
bloqueado, nenhum esclarecimento pedido. A v4 (`requisitos.md` atual) responde aos Warnings da
v3 (definição de execução completa, formato dos IDs, precedência dos estados, CA-024 e CA-045
sem ambiguidade, linhas antigas, decisão por critério). Estrutural (`--sem-ia`) da v4: 0 alertas.

Observação das três rodadas: o gate da própria revisão sai 1 com `critical_bloqueio` sem nenhum
Critical, porque esse motivo também cobre critérios `pendente_revisao` (comportamento da `main`,
fora do escopo; ver riscos residuais).

## TDD e regressão

| Verificação | `main` 791af5f | Branch |
|---|---|---|
| `scripts/verificar.sh` (ruff, format, mypy strict, rastreabilidade, pytest + cobertura) | verde, 1313 testes, 94,09% | verde, 1351 testes, 94,22% |
| Testes novos do Human Override | — | 35 em `tests/integration/test_human_override.py`, 3 em `tests/unit/test_ci_consultivo.py` |
| Painel: `npm run verificar` (contrato gerado, tsc, vitest com cobertura, build, e2e Playwright) | — | verde: vitest 158, e2e 62 |

Vermelhos observados durante o TDD (antes da correção):
- 5 testes existentes ficaram vermelhos quando a justificativa passou a ser obrigatória e a
  origem passou a ser registrada (`test_reuso` ×4, `test_decidir`): atualizados para a regra
  aprovada (D-HO-02/03), com terminal simulado.
- CA-010 vermelho: o `analysis.json` gravado tinha `schema_version` 1.2 e o relatório antes do
  reaproveitamento tinha 1.3; a chave nunca batia. Corrigido (intake grava 1.3).
- CA-014 vermelho: `override_obligations` se perdia na reagregação; passou a ser calculado em
  `motor._aggregate`.
- CA-043 vermelho duas vezes: a versão da pergunta e o hash da spec mudavam só com espaços.
  Corrigido normalizando espaços na versão da pergunta e na fonte "spec" da chave.
- CA-025 vermelho: `_latest_analysis` escolhia a execução errada quando duas rodavam no mesmo
  segundo; agora desempata pela hora de gravação.
- `tsc` vermelho no painel ao regenerar o contrato: o mapa `GATE` não tinha
  `aprovado_com_excecoes` (prova de que o tipo propaga para o consumidor).
- `test_indicators_v1_inalterado` vermelho: o schema mudou. O teste agora prova que, tirando a
  mudança autorizada (status novo e descrição), o arquivo é byte a byte o da 0.1.3.

Testes do Human Override usam IA SIMULADA (FakeLLM) e terminal SIMULADO (monkeypatch): provam o
comportamento do SDQE, não que uma pessoa agiu. Nenhum agente registrou decisão humana real.

## Contratos afetados (todos aditivos para leitores novos)

| Contrato | Mudança |
|---|---|
| `analysis.json` (schema 1.3) | `Obligation.override`, `CriterionDecision.override_obligations`, `unconfirmed_decisions`, `expired_decisions` |
| `coverage.json` (schema 1.3) | `CriterionCoverage.exception`, `ObligationCoverage.exception`, `exception_criteria`, `obligation_totals.excecao_humana` |
| `run.v1` / `manifest.json` | `quality_gate.status` ganha `aprovado_com_excecoes`; motivo `excecao_humana` |
| `indicators.v1` | mesmo enum do gate; `requirement_coverage.counts.exception` e motivo `excecao_humana`; conformidade com motivo `excecao_humana` |
| `.sdqe/decisoes-humanas.jsonl` | linhas novas com `justification`, `origin`, `status`, `originals`; linhas de confirmação (`confirms`); chave com `requirement_sha256` e `dependencies_sha256` |
| Painel (`frontend/`) | contrato e validador regenerados; estado "Aprovado com exceções" (callout-info, `bi-shield-fill-exclamation`) |
| CI consultivo (`exemplos/ci/sdqe-consultivo.yml`) | lê `quality_gate.status` do manifest; aviso também para `aprovado_com_excecoes` |

Leitores antigos: um painel ou script da `main` que valida o schema de forma estrita **recusa** um
documento com `aprovado_com_excecoes`. Por isso o merge precisa levar painel e núcleo juntos.

## Ensaio com IA real no Windows do Tony (commit 52b31a5, 05/12/2026 ~21:20 UTC)

Venv novo `venv-ho` (Python 3.12.10), CLI 2.1.336 isolado, modelo efetivo `claude-opus-5-5`.
Entrada padrão de todos os comandos vinda de `NUL`: nenhum `--confirmar`, nenhuma digitação,
nenhum terminal simulado. `ensaio-0512` e `rpg-extraction` intocados. Saídas em
`C:\repository\sdqe-validacao-020\human-override-revisao\` (`ho-*.txt`, `demo-ho\.sdqe\`).

| Passo | Código | Resultado |
|---|---|---|
| pytest (45 testes do HO) | 0 | 45/45 com Git Bash e UTF-8. Sem isso, 3 falhas só de ambiente em `test_ci_consultivo.py` (stub `bash.exe` do WSL e decodificação cp1252), corrigidas no teste depois do ensaio |
| `analisar` (demo-ho, CA-001 com "adequado") | 1 | 2 Critical; `OB-CA-001-e6006fb2` bloqueada (AL-001); US$ 0,21 |
| `decidir ... =liberado --justificativa ...` sem terminal | 0 | `DH-a2f57baa` gravada como `nao_confirmada`, origem `nao_interativo`, originais (bloqueado, Critical, AL-001) |
| `analisar` de novo | 1 | Critical mantido; obrigação segue bloqueada, sem override; linha "aguardando confirmação humana: DH-a2f57baa"; US$ 0,19 |
| `excecoes` | 0 | lista `DH-a2f57baa nao_confirmada ...` e o aviso "A origem descreve o canal do registro; não autentica quem decidiu." |
| `ciclo --sem-ia` | 1 | gate `reprovado` (padrão), nenhuma exceção ativa, aviso de confirmação pendente |

Total: 6 chamadas de IA, 0 falhas, US$ 0,40.

Observação (fora do escopo do HO): sem IA, o termo subjetivo "adequado" não vira Critical e o
CA-001 conta como coberto. O CI consultivo roda `--sem-ia`, então esse tipo de Critical só aparece
com a revisão semântica com IA.
