# Modo consultivo (Advisory Mode) no CI

**Decisão do Tony em 05/12/2026 18:20 UTC:** para o P0 do hackathon (07/12), seguir o Advisory
Mode pelo CI, sem mexer no núcleo. O Human Override fica para depois do evento
(ver `ADERENCIA.md`, seção 5).

## O que é

O SDQE roda no CI do projeto avaliado, grava as evidências e mostra o resultado real, mas o job
não barra a entrega. Nada é reclassificado: Critical continua Critical, critério bloqueado continua
sem teste, execução incompleta continua incompleta. Só o tratamento do código de saída muda, e
isso fica no workflow, não no SDQE.

| Código do `sdqe ciclo` | O que o job mostra | Bloqueia? |
| --- | --- | --- |
| 0 | resumo "aprovado" | não |
| 1 | resumo + aviso "reprovado (problemas de qualidade)" | não |
| 2 | resumo + aviso "incompleto (execução incompleta ou erro de configuração)" | não |

Em todos os casos, `.sdqe/runs/` e a saída do console vão para o artefato `sdqe-evidencias`.

## Como usar

1. Copie `exemplos/ci/sdqe-consultivo.yml` para `.github/workflows/` do **projeto avaliado**.
2. Ajuste os três pontos `AJUSTE` do arquivo: pasta do `sdqe.json`, commit do SDQE e executor de
   testes (para TS/Node, descomente o `setup-node`).
3. No CI o ciclo roda com `--sem-ia` (análise estrutural, execução e cobertura). A análise com IA
   e a geração de testes rodam fora do CI, com o OAuth da conta (Artigo X e HUM-005). Não há
   token de CI aprovado para o Claude CLI.

## O que o modo consultivo não é

- Não é aprovação: código 0 no modo consultivo não autoriza release (REQ-09.5 da 0.2.0, regra do
  dashboard "testes aprovados ≠ conformidade integral").
- Não é exceção humana: nada é registrado como decisão de pessoa (Artigo V).
- Não substitui o `--exigir-oficial`: quem quiser o gate oficial roda o SDQE sem este workflow.

## Validação feita em 05/12/2026

O passo `SDQE ciclo (consultivo)` foi extraído do YAML e executado com o SDQE instalado de
`git+https://github.com/tonymich19/sdqe@6b17187` (0.1.3), simulando `GITHUB_OUTPUT` e
`GITHUB_STEP_SUMMARY`:

- `exemplos/demo-estoque-python`: o `sdqe ciclo --sem-ia` saiu com **1** (o esperado da demo,
  `docs/guia.md`); o passo terminou com 0, gravou `codigo=1`, o aviso e o resumo com a saída real
  ("Execução: 5/5 passaram", 5 de 6 cobertos por testes experimentais, suíte não oficial).
- Pasta com `sdqe.json` inválido: o SDQE saiu com **2**; o passo terminou com 0, gravou `codigo=2`
  e o aviso "incompleto".

Em 05/12/2026 ~20:20 UTC, depois do merge da 0.2.0 na main, o modelo passou a fixar `58c5e9a`.
O mesmo passo foi repetido com o SDQE instalado desse commit, na demo Python: código 1, passo com
0, aviso e resumo gravados. Ensaio geral completo em `docs/evidencias/ensaio-hackathon-2026-12-05.md`.

O workflow ainda não rodou no GitHub Actions de um projeto real: isso fica para o primeiro uso.
