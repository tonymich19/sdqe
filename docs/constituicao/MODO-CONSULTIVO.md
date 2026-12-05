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

## Contingência para o hackathon (07/12/2026)

Pedido do Tony em 05/12/2026 20:44 UTC: o modo consultivo é a **estratégia de contingência** do
evento. O Human Override (PR #15) não entra na `main` antes do evento; se um Critical travar a
entrega durante o hackathon, use o modo consultivo, que já está na `main` validada.

**Quando usar:** o SDQE sai com 1 (por exemplo `critical_bloqueio`) e o time precisa seguir
entregando, ou o CI do projeto avaliado não pode ser barrado pelo SDQE.

**Como usar no CI:**
1. Copie `exemplos/ci/sdqe-consultivo.yml` para `.github/workflows/` do projeto avaliado.
2. AJUSTE 1: pasta do `sdqe.json` (e a mesma pasta nos caminhos do artefato).
3. AJUSTE 2: mantenha o SDQE fixado no commit validado no ensaio geral (`e8a1951`, desde 05/12
   ~21:50 UTC; antes `58c5e9a`) ou no commit da `main` que o Tony indicar para o evento.
4. AJUSTE 3: o ciclo roda com `--sem-ia`. Para TS/Node, descomente o `setup-node`.
5. Leia o aviso e o resumo do job e baixe o artefato `sdqe-evidencias`.

**Como usar fora do CI (máquina local):** rode `sdqe ciclo` normalmente e anote o código de saída
(`echo $?` no bash, `$LASTEXITCODE` no PowerShell). Não trate 1 ou 2 como bloqueio; as evidências
ficam em `.sdqe/runs/` do mesmo jeito.

**Contestar um Critical durante o evento:** a `main` do evento tem o `sdqe decidir` da 0.2.0, mas
sem justificativa obrigatória, sem registro de origem e sem marca de exceção (o critério liberado
contaria como cobertura comum). Não use o `decidir` como Human Override no evento. Use o caminho
de `docs/fluxo.md`: corrigir a spec ou registrar `DEC-xxx` com Responsável e Resposta e rodar de
novo, o que preserva autoria e histórico no git.

**Limitações:**
- Não é aprovação nem exceção humana: nada é registrado como decisão de pessoa e nenhum Critical
  é liberado. Critério bloqueado continua sem teste.
- O job fica verde mesmo com código 1 ou 2: quem olha só o ícone do job pode achar que passou.
  O resultado real está no aviso, no resumo e no artefato.
- No CI não há IA (`--sem-ia`): sem análise semântica, sem perguntas e sem geração de testes. Os
  Critical semânticos só aparecem nas execuções com IA feitas fora do CI, com o OAuth da conta.
- Não substitui o `--exigir-oficial` e não autoriza release.
- `actions/*` usam Node.js 20 (deprecado, ainda funciona); o SDQE instalado via `git+https`
  mostra "build desconhecido" (o commit fica no AJUSTE 2).
- Só foi validado na demo Python (local e no Actions); não rodou no CI de um projeto real.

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

Em 05/12/2026 ~21:50 UTC, depois do merge do Human Override (PR #15), o modelo passou a fixar
`e8a1951`. Execução no Actions com esse commit, na demo Python:
https://github.com/tonymich19/sdqe/actions/runs/47573354892 (job verde, código real 1, aviso
"reprovado", artefato `sdqe-evidencias` de 6.607 bytes). Ensaio em
`docs/evidencias/ensaio-hackathon-2026-12-05-e8a1951.md`.

### Primeira execução no GitHub Actions (05/12/2026 20:18 UTC)

O modelo foi copiado sem outras mudanças para um workflow temporário, só na branch
`claude/project-thread-ralmjy` (commit `7146f98`, nunca mergeado e removido em seguida), com o
AJUSTE 1 apontando para `exemplos/demo-estoque-python` e os caminhos do artefato prefixados.
Execução: https://github.com/tonymich19/sdqe/actions/runs/47564649386

- Job `sdqe`: **sucesso**; todos os passos verdes (o job não barrou).
- `sdqe ciclo --sem-ia` com o SDQE de `58c5e9a`: execução completa, "Execução: 5/5 passaram",
  código real **1** (o esperado da demo).
- Aviso no job: `SDQE consultivo: reprovado (problemas de qualidade) (código 1). Veja o resumo e
  o artefato sdqe-evidencias.`
- Artefato `sdqe-evidencias` publicado (6.520 bytes).
- Resumo do job gravado pelo passo (visível na página da execução).

Observações:
- O GitHub avisa que `actions/checkout@v4`, `actions/setup-python@v5` e `actions/upload-artifact@v4`
  usam Node.js 20, já forçado para Node.js 24. Funciona hoje; atualizar as versões depois do evento.
- Instalado via `git+https`, o SDQE mostra `build desconhecido` em vez do commit (não há arquivo
  BUILD no pacote). O commit fica registrado no próprio workflow (AJUSTE 2).
