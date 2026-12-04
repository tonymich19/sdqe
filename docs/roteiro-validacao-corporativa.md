# Roteiro de validação da v0.1.1 na máquina corporativa (P-01 a P-15)

Objetivo: reproduzir, na máquina corporativa, os 15 problemas do relatório da avaliação externa
da 0.1.0 e conferir a correção da 0.1.1. **Use só a demo e dados sintéticos.**

Regras:

- Nenhum projeto, documento ou dado corporativo. Só `exemplos/demo-estoque-python`.
- Não altere configurações globais do Claude Code, credenciais ou permissões. Não copie
  credenciais. Não tente desligar nada imposto pela organização.
- Rode num **terminal comum** (fora do Claude Code). Para comparar com o relatório, repita os
  passos marcados com (S) num terminal aberto dentro de uma sessão do Claude Code, e anote os
  dois resultados separadamente.
- Logs de depuração podem conter caminhos, hosts e nomes da máquina: revise antes de anexar.
  Anexe só contagens e padrões, como no relatório da 0.1.0.
- Não registre aprovações humanas em nome de outra pessoa; os passos de aprovação usam o seu
  nome e só valem para a cópia da demo.

## 0. Preparação

```bash
unzip sdqe-0.1.1.zip -d sdqe-0.1.1 && cd sdqe-0.1.1      # ou git checkout do commit indicado
bash scripts/instalar.sh
. .venv/bin/activate
sdqe --version                         # anote: sdqe 0.1.1 (build ...)
claude --version                       # anote a versão do CLI
DEMO="$(mktemp -d "$HOME/sdqe-val.XXXX")"
cp -r exemplos/demo-estoque-python/. "$DEMO"/
cd "$DEMO" && pip install pytest
```

Registre para cada passo: comando, código de saída, as linhas citadas em "Esperado" e, quando
pedido, o trecho do `manifest.json` (`.sdqe/runs/<id>/manifest.json`).

Se o CLI não for 2.1.336, os passos com IA devem parar com `cli_versao_nao_validada` (isso já
valida parte do P-01). Para seguir, instale a versão validada num perfil descartável
(`claude install 2.1.336`) ou registre a versão como pendência de validação.

## Problemas

| ID | Passos | Esperado na 0.1.1 |
| --- | --- | --- |
| P-01 conectores MCP | `sdqe diagnosticar --guardar-log "$DEMO/diag.log"` (S) e depois `grep -cE 'MCP server "[^"]+": (Starting connection|Successfully connected)' "$DEMO/diag.log"` | `Resultado: isolada` e contagem 0. Se a conta tiver conectores e o resultado for `violada` ou `inconclusiva`, anote os códigos (`conexao_mcp`, `conectores_claudeai`…): o SDQE não enviou dados. Se a organização impuser MCP: `isolamento_politica_organizacao` |
| P-02 configurações globais | no mesmo log: `grep -c 'Hooks: ' diag.log`, `grep 'unique skills' diag.log`, `grep -c 'AdvisorTool\] Server-side tool enabled' diag.log` | nenhum hook executado, `Loaded 0 unique skills` (ou nenhuma linha), advisor 0. `sdqe diagnosticar` lista qualquer achado |
| P-03 ambiente herdado | (S) `sdqe diagnosticar` dentro de uma sessão do Claude Code | linha `Variáveis repassadas (só nomes)` sem `CLAUDECODE`, `CLAUDE_CODE_*` ou tokens; resultado igual ao do terminal comum |
| P-04 cobertura experimental | `sdqe ciclo --sem-ia`; depois `sdqe ciclo --sem-ia --exigir-oficial; echo $?` | `cobertos por testes experimentais (0 com teste aprovado por pessoa; suíte não oficial)`, aviso da suíte experimental com o comando de aprovação; com `--exigir-oficial`, código 1. `coverage.json` com `suite: "experimental"` e `experimental_only` |
| P-04 (cont.) | `sdqe aprovar-testes tests/sdqe/*.py --por "SEU NOME"`, `sdqe aprovar-suite --por "SEU NOME"`, `sdqe ciclo --sem-ia --exigir-oficial; echo $?` | `cobertos por testes oficiais`; o código de saída deixa de ser 1 por esse motivo (pode continuar 1 pela classificação pendente e pelo CA-005) |
| P-05 modelo | `sdqe analisar`; `grep '"model"' .sdqe/historico-decisoes.jsonl \| tail -1`; no manifest, `llm.model_requested` e `llm.models_effective` | console com `modelo pedido padrao_da_conta, efetivo <modelo>`; histórico com o modelo efetivo, não `padrao_do_cli` |
| P-06 erro do CLI | sem sessão OAuth válida (por exemplo num usuário de SO de teste sem login) rodar `sdqe analisar` | `! analise/cli_autenticacao: falha de autenticação do Claude CLI; rode 'claude auth login'…` no console (código de saída 2). **Não** faça logout da sua conta principal só para este passo; se não houver usuário de teste, marque NÃO MEDIDO |
| P-07 Quickstart sem geração | `head -c 600 tests/sdqe/test_sdqe_rf_001.py`; `rm -rf tests/sdqe && sdqe ciclo` | o cabeçalho `SDQE-GERADO` tem `reason` e `dependencies`; o ciclo gera os testes e as propostas aparecem com motivo |
| P-08 resíduos | `ls -d ~/.claude/projects/*sdqe-llm* 2>/dev/null \| wc -l` antes e depois de `sdqe analisar` | a contagem não aumenta |
| P-09 custo | `sdqe analisar`; no manifest, `llm.cost_usd`, `llm.by_step`, `llm.tokens` | linha `IA: N chamada(s)… tokens entrada X, saída Y · US$ Z estimado (preço de tabela)` |
| P-10 etapa parcial | repetir o cenário do P-06, ou um cenário com isolamento bloqueado | `steps.analysis = "parcial"`, `steps.analysis_semantic = "falhou"`, linha `Etapas parciais: analysis` |
| P-11 cobertura no analisar | `sdqe analisar --sem-ia` | `Cobertura: não medida (testes não executados nesta execução)`; nenhuma linha "0 de N" |
| P-12 autenticação no instalador | ver a saída de `bash scripts/instalar.sh` | linhas `Versão do Claude CLI`, `Autenticado: sim/não (método: …)` e aviso se a versão não for validada; nenhum token, e-mail ou organização |
| P-13 Quickstart | seguir o Quickstart do guia (`docs/guia.md`) num terminal novo | o bloco reativa a `.venv`, usa `mktemp -d` e `cp -r origem/. destino/`; repetir não cria pasta aninhada |
| P-14 build | `sdqe --version` na instalação a partir do ZIP | `sdqe 0.1.1 (build git <commit>)`, sem precisar de `.git` |
| P-15 oscilação | `for i in 1 2 3 4; do sdqe analisar > a$i.txt; done`; `sdqe normalizar-alertas .sdqe/runs/*/analysis.json` | anote presença por alerta; é limitação conhecida (sem votação nem cache). O Critical de CA-005 deve aparecer nas 4 |

## Pendências V1, V2, V8 e V11 (só com autorização e conta de teste)

Estes passos validam o que o laboratório não pôde medir. Use `scripts/laboratorio-isolamento/`
e as regras do README de lá. Não use contas, conectores ou políticas reais da organização sem
autorização por escrito.

1. **V1/V2, conectores do claude.ai.** Numa conta claude.ai **de teste**, cadastre como conector
   personalizado o canário HTTP (`python3 canario_mcp_http.py 18999 canario-http.jsonl`, exposto
   por um túnel HTTPS). Faça login do CLI com essa conta num usuário de SO separado. Controle
   positivo: o comando da 0.1.0 (`claude -p --output-format json --no-session-persistence
   --tools "" --debug-file d0.log`) deve gerar `initialize` e `tools/list` no canário. Depois
   rode `sdqe diagnosticar` com essa conta: nenhuma linha nova no canário e resultado `isolada`.
   Repita só com `--strict-mcp-config` (V1) e só com `ENABLE_CLAUDEAI_MCP_SERVERS=false` ou
   `disableClaudeAiConnectors` (V2) para saber qual parte do perfil bloqueia os conectores.
2. **V8, OAuth.** Em Linux, macOS e Windows, com login pessoal e com SSO corporativo:
   `sdqe diagnosticar`; repita depois que o token expirar para ver a renovação. Anote sistema,
   versão do CLI e tipo de login. No Windows, o laboratório pula `strace`/`unshare`.
3. **V11, política real.** Numa máquina com política gerenciada, só leitura:
   `sdqe diagnosticar --guardar-log diag.log`. Anote se o resultado é `bloqueada`
   (`isolamento_politica_organizacao`), `violada` (hooks ou plugins impostos) ou `isolada`, e os
   códigos. Não tente desligar nada.
4. **Outras versões do CLI.** Num ambiente descartável, `claude install <versão>` e rode os lotes
   do laboratório. Só acrescente a versão a `VALIDATED_CLI_VERSIONS` se os controles positivos
   acusarem a violação e o perfil zerar as evidências independentes.

## Como devolver

Uma tabela com ID, ambiente (terminal comum ou sessão do Claude Code), resultado (OK,
divergente, NÃO MEDIDO), as linhas de evidência e o `sdqe --version`. Sem logs brutos.
