# SDQE 0.2.0 — Progresso real

Atualize ao fim de cada etapa e antes de compactar o contexto. Só marque concluído com evidência.

## Estado geral (04/12/2026, ~22:45 UTC)

| Etapa | Estado | Evidência |
| --- | --- | --- |
| M0 Contexto e baseline | **concluída** | `BASELINE.md`, `evidence/m0/`, matriz com 99 achados, verificador com testes |
| M1 Especificação e referência | **em andamento**: especificação, critérios, arquitetura, protocolo, pedido de decisões e Golden v2 (proposta, 41 casos) prontos; falta a adjudicação humana e as respostas HD-01..06 | `SPECIFICATION.md`, `ACCEPTANCE_CRITERIA.md`, `DECISIONS.md` |
| M2 Ingestão e fontes | **em andamento**: classificação, registro de fontes e normalização prontos (unidade); falta ligar ao pipeline (`sources[]` e tipo declarado no `sdqe.json`) e a análise cruzada | `src/sdqe/intake/`, `evidence/m2/` |
| M3..M8 | não iniciadas | — |

## M0 — feito

- Contexto reconstruído: repositório (`864b61b`, 0.1.3), memória do projeto, PRs #1–#6,
  relatórios das rodadas 1–6, benchmark 0.1.1, validação 0.1.2, encerramento do M1.
- Baseline: 925 aprovados, 1 pulado, cobertura 93,53%, ruff e mypy limpos.
- Divergências DIV-01..06 registradas (`BASELINE.md` §5).
- Inventário: HIST-001..030, D-01..D-22, SEM-001..018, 31 observações (`TRACEABILITY.csv`).
  Os 23 testes de regressão nomeados da 0.1.2 e os testes de P-01..P-15 conferidos.
- Verificador `scripts/verificar_rastreabilidade.py` + `tests/unit/test_rastreabilidade_020.py`
  (26 testes). TDD: o teste que exige o verificador no `verificar.sh` falhou antes da mudança
  (`evidence/m0/tdd-vermelho-verificar-sh.txt`). `verificar.sh` e CI rodam o verificador.

## M1 — feito até agora

- `SPECIFICATION.md`: REQ-01..REQ-21.
- `ACCEPTANCE_CRITERIA.md`: 84 critérios; 79 testes planejados e os existentes ligados.
- `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `RISKS.md`, `REGRESSION_PLAN.md`,
  `BENCHMARK_PROTOCOL.md`, `RELEASE_GATE.md`.
- `DECISIONS.md`: HUM-001..009 recuperadas com fonte; HD-01..HD-06 pendentes (pedido único ao
  Tony); DEC-01..07.

- Golden v2 `golden/semantica-v2.json`: 41 casos sintéticos, 29 categorias, todos `proposta_ia` e
  `nao_aprovado`; `tests/unit/test_golden_020.py` (AC-160, 162, 163) confere estrutura, que todo
  trecho esperado está no documento de entrada e que nada está aprovado sem registro humano.
  O runner (AC-161) fica para a M3, quando o motor existir.

## M2 — feito até agora

- `src/sdqe/intake/classificacao.py`: 11 tipos, sugestão determinística por marcadores, tipo
  declarado prevalece (sugestão registrada), perfis por tipo (checklist, plano, suporte e
  desconhecido sem verificações funcionais e sem liberação). Ainda não ligado ao pipeline.
- `src/sdqe/intake/fontes.py`: `sources[]` com id, tipo, finalidade, autoridade (padrão
  `contexto`) e SHA-256; recusa URL, caminho fora do projeto, link simbólico e arquivo
  inexistente; uma só fonte `define_comportamento`; implementação só `localizacao`; conferência
  de trecho literal na fonte.
- `src/sdqe/intake/normalizacao.py`: elementos com fonte, linhas, texto literal e trecho; RF/CA
  pelo parser da 0.1.3 (mesmo `SpecDocument` nas demos); Gherkin com Background ligado,
  passos em ordem, tabelas e Examples; caso manual por tabela passo/resultado; prosa não vira
  critério; `conversao_suspeita` para tabela/definição citada e ausente, Then sem When,
  Outline sem Examples, Examples vazio, passo sem resultado; limitação registrada para tipos
  sem normalização dedicada.
- TDD: os testes falharam na coleta antes do código (`evidence/m2/tdd-vermelho-*.txt`).
- Suíte: ver o último commit (`scripts/verificar.sh`).

## Arquivos modificados nesta iniciativa

- novos: `docs/releases/0.2.0/*`, `scripts/verificar_rastreabilidade.py`,
  `tests/unit/test_rastreabilidade_020.py`
- alterados: `scripts/verificar.sh`, `.github/workflows/ci.yml` (verificador e ruff no script)
- M0/M1: nenhum código de `src/` alterado (regra da seção 31). M2: só o pacote novo
  `src/sdqe/intake/` (nenhum módulo existente mudou).

## Testes executados

| Quando | Comando | Resultado |
| --- | --- | --- |
| M0 baseline | `scripts/verificar.sh` em `864b61b` | 925 passaram, 1 pulado, 93,53% |
| M0 TDD | `pytest tests/unit/test_rastreabilidade_020.py` antes da mudança do `verificar.sh` | 25 passaram, 1 falhou (esperado) |
| M0 fim | `scripts/verificar.sh` na branch | 951 passaram (925 + 26 novos), 1 pulado, 93,53%; verificador sem problemas (`evidence/m0/verificar-fim-m0.txt`) |

## Pendências

- Decisões HD-01..HD-06: **aprovadas** pelo Tony em 04/12 22:52 UTC (HUM-010..015).
- Golden v2: adjudicação humana (HD-05).
- Verificador em modo `--estrito` falha por desenho até o fim (testes planejados e P0 abertos).
