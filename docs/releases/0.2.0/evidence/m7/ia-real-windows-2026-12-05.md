# IA real da 0.2.0 no Windows do Tony — 05/12/2026 (~00:45 UTC)

Transcrição do relatório da sessão no computador do Tony (Remote Control). Arquivos originais
em `C:\repository\sdqe-validacao-020\evidencias-ia-real` (não copiados para cá).

- Commit 12349c2; Claude Code 2.1.336 em prefixo próprio; login claude.ai; modelo efetivo
  claude-opus-5-5. Nada do rpg-extraction nem do `claude` global foi alterado; sem commit.
- Executável: `...\cli336\node_modules\@anthropic-ai\claude-code\bin\claude.exe`. Pelo
  `claude.cmd` toda chamada real falha com "The command line is too long" (OBS-WIN-01; a
  sonda do `diagnosticar` passa porque é curta).
- pytest sem IA (Windows): 1067 passaram, 15 falharam, 32 pulados, cobertura 91%. Falhas só de
  ambiente (OBS-WIN-02): CRLF (1), symlink sem privilégio (2), sem bash (2), CLI falso sem
  extensão (9), Node (1).
- `sdqe diagnosticar`: isolada (pelo .cmd e pelo .exe).
- Testes live pelo .exe: 2/2 passaram em 18 s; `~/.claude/projects` com 40 entradas antes e
  depois (HIST-008, AC-153). Defeito do teste: o primeiro ignorava `SDQE_LIVE_CLI`
  (corrigido depois desta execução).
- Golden v2, só desenvolvimento (reservada não rodada): 9 passaram, 15 falharam, 4 não
  executados (G2-026, G2-028, G2-029 "revisão não executada"; G2-037 resposta simulada).
  Placar oficial 0/0: nenhum caso tem aprovação humana; a comparação é com a expectativa
  proposta pela IA (RSK-06), não com referência.
- Concordância por campo com a expectativa proposta: coverage.extent 17/24,
  critical_inesperado 21/24, decision 15/24, finding 15/16, obligation 17/33, testability 15/24.
- Padrões: "parcial" onde se esperava "total" (G2-001, 011, 012, 034); "indeterminada" onde
  se esperava "impossivel" (G2-003, 008, 040); `pendente_revisao` onde se esperava liberado ou
  bloqueado (G2-003, 007, 012, 015, 017, 034); TERMO_SEM_DEFINICAO Critical inesperado
  (G2-007, 019, 036); G2-020 liberado parcialmente onde se esperava bloqueado (dependência
  obrigatória de critério bloqueado).
- Custo e tokens: o relatório do Golden v2 não os registra (lacuna da ferramenta).

## Congelamento

commit 12349c267b3e98049570f923b0c587dae0ef4d96 · CLI 2.1.336 · autocrlf=true

SHA-256 no commit (LF): golden/semantica-v2.json ee5db896…c1e0d;
src/sdqe/agents/spec_analyzer.py b00d5200…8e73; src/sdqe/semantica/motor.py 40c43203…caa12.
SHA-256 da cópia (CRLF): e99ba556…b545; 9da6d347…c405; 2193fd31…d236.
