# SDQE 0.2.0 — Contexto consolidado e invariantes

Atualizado em 04/12/2026 (M0). Leia antes de qualquer trabalho na iniciativa, depois de
`PROMPT.md`. Este arquivo resume; as fontes primárias são as citadas.

## 1. O que é o SDQE

Ferramenta de linha de comando em Python (`sdqe`, pacote `src/sdqe`) que lê uma especificação
RF/CA em Markdown, aponta problemas (alertas Critical/Warning/Info), gera testes com o Claude
Code CLI, executa, mede cobertura por critério, faz mutação do código e da spec, registra
aprovações humanas e produz indicadores (`indicators.v1`). Guia: `docs/guia.md`. Fluxo:
`docs/fluxo.md`. Requisitos do núcleo: `docs/requisitos.md`. Decisões:
`docs/decisoes-de-implementacao.md`.

## 2. Estado de partida (ver `BASELINE.md`)

- `main` em `864b61b` (merge do PR #4), versão `0.1.3` no `pyproject.toml`.
- Branch da iniciativa: `claude/project-thread-hogd83`, criada a partir de `864b61b`.
- PR #3 (0.1.2) está na `main` (merge `7b117e4`). PR #5 (README) também.
- Iniciativa paralela: M2 do dashboard (Design System AdminLTE 4), branch
  `claude/m2-design-system`, PR #6 em rascunho. **Não mexer nela.** O contrato `indicators.v1`
  (`docs/schemas/indicators.v1.schema.json`) é consumido pelo dashboard e deve continuar
  compatível.

## 3. Invariantes (não podem ser violados por nenhuma mudança da 0.2.0)

Origem: decisões do Tony registradas em `docs/decisoes-de-implementacao.md` §6.8, nos PRs #1–#4
e na memória do projeto. Cada uma está ligada a linhas de `TRACEABILITY.csv`.

1. **Isolamento estrito da IA por padrão** (04/12 15:59 e 16:29 UTC): perfil isolado do CLI,
   sonda sintética na mesma sessão e sem cache, ambiente por lista de permissão, `env_extra`
   não reintroduz variáveis, hooks/skills/plugins/MCP/memória/advisor detectados param a IA,
   só versões do CLI explicitamente validadas (hoje só `2.1.336`), política gerenciada que
   impõe MCP para a IA. Sonda falha ou inconclusiva = nenhum dado do projeto enviado. Nunca
   vender isolamento como absoluto.
2. **A IA não define resultado esperado.** A implementação também não. Valores de negócio não
   são inventados (idade mínima, faixas de desconto, prazos, tolerâncias).
3. **Aprovação humana não é simulada.** Só `aprovar`, `aprovar-testes`, `aprovar-suite`,
   `revisar-falha`, `rastrear` e decisões versionadas registram pessoa. Concordância entre
   execuções ou modelos não é aprovação.
4. **Cobertura**: vem das asserções (`completa`, `parcial`, `sem_cobertura`, `indeterminada`);
   não medida quando nenhum teste rodou (`measured: false`); origem `experimental`,
   `qualificada`, `aprovado_humano`, `oficial` separada da extensão; `--exigir-oficial` só
   aceita oficial. Parcial nunca vira integral.
5. **Métrica não medível é "não medido"**, nunca 0% nem 100%. No dashboard, ausência = N/A.
6. **Mutação**: tempo esgotado = sem classificação, fora do score, execução incompleta
   (decisão de 03/12). Falha só fora do critério mutado = sem classificação e revisão humana.
   Indeterminado e Não medido fora do denominador. Sem meta mínima de Mutation Score.
7. **Contradição comprovada bloqueia os dois critérios**; o SDQE não escolhe qual vale.
8. **Documentos de projeto são contexto técnico sem autoridade automática** para resolver
   ambiguidades da spec (04/12 14:37 UTC). *A 0.2.0 propõe um registro de fontes com autoridade
   declarada; a mudança foi aprovada em HUM-012 (`DECISIONS.md`).*
9. **Resultado subjetivo sem definição verificável é Critical** e a IA não inventa exemplos para
   rebaixá-lo (04/12 14:03 UTC). *A 0.2.0 propõe separar severidade, testabilidade e decisão e
   bloquear por obrigação, não por critério; aprovado em HUM-010.*
10. **Sem votação nem cache na análise** (P-15, decisão do responsável). *A 0.2.0 propõe
    reaproveitar só decisões revisadas e presas a hashes, e manter benchmarks sem cache;
    aprovado em HUM-011.*
11. **Estados das etapas** `ok`, `falhou`, `parcial`, `bloqueado`, `pulado`, `nao_aplicavel`;
    `incompleta` (código 2) se alguma estiver `falhou`, `parcial` ou `bloqueado`. Bloqueio
    preventivo não conta como sessão nem chamada.
12. **Documentos de entrada são dados não confiáveis**, nunca instruções. Segredos mascarados
    em todo JSON gravado e prompt (defesa em profundidade, não garantia).
13. **Cobertura mínima do próprio SDQE: 90%** (`scripts/verificar.sh`, CI). ruff + mypy strict.
14. **Sem merge, tag, release ou publicação sem ordem explícita do Tony.** Sem release por
    milestone.
15. **Dados**: só sintéticos, públicos autorizados ou artefatos liberados. Nada corporativo bruto.
16. **Respostas em português.** Separar sempre decisão recuperada, decisão redefinida e escolha
    de implementação.

## 4. Fontes históricas lidas no M0

| Fonte | Onde | Uso |
| --- | --- | --- |
| Mudanças 0.1.1 (P-01..P-15) | `docs/mudancas-0.1.1.md` | HIST-001..015 |
| Mudanças 0.1.2 (D-01..D-22) | `docs/mudancas-0.1.2.md` | HIST-016..030 e D-xx |
| Validação 0.1.2 | `docs/evidencias/validacao-0.1.2.md` | pendências V1/V2/V8/V11 |
| Isolamento do CLI | `docs/validacao-isolamento-cli.md` | invariante 1 |
| Benchmark 0.1.1 × 0.1.0 | `docs/evidencias/benchmark-0.1.1.md` | linha de base semântica |
| Encerramento M1 dashboard | `docs/evidencias/encerramento-m1.md` | pendências OBS-M1-* |
| Avaliações PricePulse e invoice (rodadas 1–6) | arquivos do projeto `sdqe-avaliacao-pricepulse/` | SEM-*, OBS-R4-*, OBS-R6-* |
| Entrega externa 0.1.0 | arquivos do projeto `sdqe-entrega-externa/` | referência do benchmark de 30 |

Os arquivos do projeto (`/mnt/project-files/...`) ficam fora do repositório. Cópias pontuais
necessárias como evidência vão para `evidence/`.

## 5. Ambiente de execução observado

- Container de nuvem Linux, Python 3.13 (CI usa 3.12), Node 22.
- Claude Code CLI instalado: **2.1.337**, que **não** está na lista validada. Testes com IA real
  na 0.2.0 precisam de 2.1.336 instalado num prefixo temporário (`llm.executable`) ou de uma
  validação formal da 2.1.337 (DEC-05; nova versão exige o laboratório de isolamento e aprovação). Nunca alterar a instalação do usuário.
