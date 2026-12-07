# M5 — Geração local e integrada do dashboard: entrega

Implementação da spec [requisitos.md](requisitos.md) v2 (RF-001 a RF-009, CA-001 a CA-029), sob a
autorização do Tony de 06/12/2026 22:37 UTC e a diretriz de 20:52 UTC (seção 7). Branch
`claude/project-thread-4kxgn7`, PR #22 (rascunho; main congelada). Sem merge, tag ou release.

## O que foi feito

| Parte | Arquivos |
|---|---|
| `sdqe painel [--dados] [--saida] [--json]` (códigos 0 gerado, 2 não gerado) | `src/sdqe/cli.py` (`_painel`) |
| Função única de geração: lê ou calcula o documento, valida (schema, regras do contrato, integridade), confere os estáticos contra o manifesto e grava de forma atômica | `src/sdqe/painel/__init__.py` (`gerar`) |
| Cálculo do documento compartilhado com `sdqe indicadores` (a saída desse comando não mudou) | `painel.calcular_documento`, usado por `cli._indicators` |
| dados.js com os escapes do build do frontend | `painel.json_seguro`, `painel.conteudo_dados` |
| `--painel` em ciclo, analisar, mutar e mutar-spec; bloco `"painel"` no sdqe.json | `cli.py`, `src/sdqe/project.py` (`PainelConfig`), `docs/schemas/sdqe-config.v1.schema.json` |
| Arquivos estáticos do painel no pacote Python (33 arquivos, 1,7 MB, com `MANIFESTO.json`) | `src/sdqe/painel/estatico/`, `pyproject.toml` (package-data), `frontend/scripts/empacotar.mjs` (`npm run empacotar`, `--conferir`) |
| CI: conferência dos estáticos e dashboard gerado pelo Python aberto no navegador | `.github/workflows/ci.yml` (job painel) |
| Guia: seção "Dashboard local (`sdqe painel`)" e linha na tabela de comandos | `docs/guia.md` |

Nenhuma mudança em indicadores, no Quality Gate, no contrato `indicators.v1` ou nas telas do painel.
Nenhuma requisição de rede, publicação ou dependência de CI/CD na geração.

## Testes

| Suíte | Resultado |
|---|---|
| pytest (suíte completa) | 1506 passaram, 2 pulados, 1 xfail; cobertura 94,08% |
| ruff, ruff format, mypy, rastreabilidade | sem problemas |
| Novos testes do M5 | 23 em `tests/integration/test_painel_cli.py` e 8 em `tests/unit/test_painel.py` |
| Playwright `painel-gerado.spec.ts` (CA-020) | passou sobre o dashboard gravado por `sdqe painel` a partir da demo Python congelada |
| `npm run empacotar -- --conferir` | estáticos iguais ao build atual |
| Wheel (`pip wheel .`) | inclui os 33 arquivos de `sdqe/painel/estatico/` |
| Revisão estrutural da spec (`sdqe analisar --sem-ia`) | 29 critérios, 0/0/0, 0 pendentes |

| Critérios | Teste |
|---|---|
| CA-001 a CA-024, CA-026 | `tests/integration/test_painel_cli.py` (demo Python real com `ciclo --sem-ia`; revisão do M1 congelada para o gate ausente) |
| CA-025, CA-027, CA-028 | `tests/unit/test_painel.py` |
| CA-020 | `frontend/testes/e2e/painel-gerado.spec.ts` (o job painel do CI grava o dashboard antes) |
| CA-029 | `npm run empacotar -- --conferir` no job painel do CI |

## Limitações conhecidas

- A cópia dos estáticos em `src/sdqe/painel/estatico/` precisa ser regravada (`npm run empacotar`)
  sempre que o frontend mudar; o CI falha se ela ficar para trás.
- O bloco `painel` do sdqe.json entra no `config_sha256`: ligá-lo deixa as execuções anteriores
  desatualizadas até o próximo ciclo (D-M5-07, descrito no guia).
- Com documento padrão existente e sem `--dados`, `sdqe painel` usa esse documento como está
  (D-M5-03); para refletir execuções novas, rode `sdqe indicadores` antes ou use `--painel`.
- A skill de orquestração e a integração com Slack ficam como evolução futura (fora do M5).

## Pendências

- PV-01 a PV-05 do plano do M6.
