# Congelamento da main até o hackathon (07/12/2026)

**Decisão:** Tony, 05/12/2026 22:03 UTC ("ok prossiga"), a partir da recomendação de congelar a
main. **Vale até** o fim do hackathon. Só o Tony abre exceção, caso a caso e por escrito.
Este documento não ativa proteção de branch nem muda configurações do repositório.

## Versão de referência

| Item | Valor |
| --- | --- |
| Commit do SDQE para o evento | `d6c3aca` (main com Human Override, P1 Test Specification e P2 calibração e gate por risco). Antes: `e8a1951` |
| Por que mudou | Tony, 05/12/2026 22:43 UTC: todo o roadmap (P1 e P2) pronto antes do hackathon; PRs #18 e #20 mergeados por ele |
| Ensaio geral | `docs/evidencias/ensaio-hackathon-2026-12-05-d6c3aca.md` (IA real no Windows, 19 chamadas, 0 falhas, cerca de US$ 0,97; 1416 testes, 94,02%) |
| CI consultivo | `exemplos/ci/sdqe-consultivo.yml` segue fixado em `e8a1951` (Actions run 47573354892 verde); o comportamento de `ciclo --sem-ia` não mudou em `d6c3aca` |
| CI com gate por risco | `exemplos/ci/sdqe-gate-risco.yml` fixado em `d6c3aca`; ainda não rodou no Actions |
| Ambiente validado | Windows, Python 3.12.10, Node 22.23.2, Claude CLI 2.1.336 (`claude.exe` do prefixo `cli336`) |
| Tag / release | nenhuma (`sdqe --version` mostra 0.1.3, ENS-01) |

## O que pode entrar na main até 07/12

- Documentação que não muda comportamento: roteiro, evidências, correção de texto, README.
- Correção de um defeito que **impeça a demo**, com autorização explícita do Tony, teste que
  reproduz o defeito, CI verde e o roteiro abaixo repetido nas duas demos.
- Atualização do pin do modelo de CI **só** para um commit que passou pelo item anterior.

## O que não entra até 07/12

- Código do núcleo (`src/sdqe/`), contratos e schemas (`docs/schemas/`), painel (`frontend/`),
  `pyproject.toml`, dependências e `.github/workflows/`.
- Funcionalidade nova além do que já está em `d6c3aca`, M4 do painel e mudanças no Golden.
- Mudança de versão, tag, release ou publicação.
- Atualização das ações em Node 20 e das 7 vulnerabilidades do `npm ci` (ENS-08): ficam para
  depois do evento.
- Qualquer `decidir --confirmar`, `aprovar`, `aprovar-testes`, `aprovar-suite`, `reclassificar` ou
  `aprovar-test-spec` executado por agente (Constituição, Art. V).

Branches e PRs em rascunho podem continuar; só não são mergeados.

## Roteiro da demo (validado em `d6c3aca`)

Em cada demo (`exemplos/demo-estoque-python` e `exemplos/demo-estoque-ts`; no TS, `npm ci` antes):

| Passo | Comando | Resultado esperado |
| --- | --- | --- |
| 1 | `sdqe --version` e `sdqe diagnosticar` | build `d6c3aca`; código 0, "isolada" |
| 2 | `sdqe analisar` | código 1; 1 Critical em CA-005 ("prazo razoável") |
| 2a | `sdqe especificar-testes` (P1, com IA) | código 0; Test Spec proposta para 5 critérios, CA-005 fica de fora (Critical), todas pendentes de aprovação humana |
| 2b | `sdqe recomendar` (P1, sem IA) | código 0; 16 lacunas e 3 recomendações exploratórias |
| 3 | `sdqe ciclo` | código 1; 5/5 testes passam; RF-003 sem testes por causa do Critical |
| 4 | `sdqe mutar` | código 0; MS 75,0% (Python) e 77,8% (TS), 2 sobreviventes de limite |
| 5 | `sdqe mutar-spec --sem-ia` | código 0; N/A (esperado sem IA, ENS-04) |
| 6 | `sdqe indicadores` | código 0; Quality Gate reprovado/crítico |
| 6a | `sdqe calibrar` (P2, sem IA) | código 0; severidade × testabilidade × decisão, consistência entre execuções, "nenhum confirmado por pessoa" |
| 6b | `sdqe ciclo --sem-ia --gate-risco` (P2) | código 2 nas demos (sem bloco `risk`); para mostrar o gate, declarar níveis fictícios no `sdqe.json` como em `docs/p2/GATE-RISCO.md` |
| 7 | painel: `cd frontend && npm ci && npm run build && node scripts/build.mjs --dados <indicators.v1.json>` | código 0; abrir `dist/index.html` |

Código 1 nos passos 2 e 3 é o Quality Gate funcionando, não erro. Custo de referência: cerca de
US$ 0,97 por rodada completa das duas demos (com `especificar-testes`).

Pontos para explicar na apresentação:
- O rótulo de CA-005 pode aparecer como "bloqueados" ou "pendentes de revisão" (ENS-02).
- Specification Compliance 0% com Test Pass 100% é correto: a suíte é experimental (ENS-06).
- Sem IA, termo subjetivo como "adequado" não vira Critical; o CI consultivo roda `--sem-ia`
  (ENS-09).
- `calibrar` pode mostrar "Critical que não bloqueia: 1" quando a IA rotula o CA-005 como pendente de
  revisão; o critério continua sem testes (ENS-10).
- Reclassificação de severidade (`sdqe reclassificar`) só informa: a severidade original fica visível
  e nada é liberado. Mostrar só com uma pessoa digitando.
- Test Spec e reclassificação, como as exceções, são atos humanos: o agente nunca aprova.
- Human Override: `sdqe decidir` grava a decisão, mas ela só vale depois de `--confirmar` num
  terminal, e a origem não autentica quem decidiu. Mostrar só com uma pessoa digitando.

## Contingência

| Problema | O que fazer |
| --- | --- |
| IA indisponível, sem login ou lenta | Rodar `sdqe ciclo --sem-ia` (análise estrutural, execução e cobertura) e mostrar o ensaio gravado em `C:\repository\sdqe-validacao-020\ensaio-d6c3aca\saidas\` |
| Critical barrando a entrega do projeto do evento | Advisory Mode pelo CI (`exemplos/ci/sdqe-consultivo.yml`, ver `docs/constituicao/MODO-CONSULTIVO.md`): o job nunca barra e mostra o código real |
| `claude.cmd` estoura a linha de comando no Windows | Usar o `claude.exe` do prefixo `cli336` (OBS-WIN-01) |
| Painel não abre | Usar os números de `sdqe indicadores` no console |
| Defeito novo na main | Não corrigir às pressas: instalar o SDQE de `d6c3aca` (`pip install "sdqe @ git+https://github.com/tonymich19/sdqe@d6c3aca"`) e seguir; se o defeito estiver em P1 ou P2, voltar para `e8a1951`, sem os comandos novos. A correção só entra com autorização do Tony |
