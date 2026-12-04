# SDQE 0.1.1 — mudanças por problema da avaliação externa

Resposta ao relatório da avaliação externa controlada da 0.1.0 (04/12/2026). Cada linha diz o
que mudou e onde está a evidência. O que depende de validação externa está em
`docs/validacao-isolamento-cli.md` (pendências V1, V2, V8 e V11).

| ID | Problema | Correção na 0.1.1 | Evidência |
| --- | --- | --- | --- |
| P-01 | conectores MCP do claude.ai na sessão do CLI | perfil isolado (`--strict-mcp-config`, `--disallowed-tools "mcp__*"`, `disableClaudeAiConnectors`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`); sonda sintética na mesma sessão com verificação do `init` e do log; IA interrompida em violação, inconclusão, versão não validada ou política da organização que impõe MCP | `src/sdqe/llm/isolamento.py`, `src/sdqe/llm/claude_cli.py`, `tests/unit/test_isolamento.py`, investigação V1–V11. **Conectores reais do claude.ai: pendente (V1/V2)** |
| P-02 | configurações globais herdadas | `--setting-sources ""`, `--disable-slash-commands`, `--system-prompt` próprio, `--settings` sem memória, variáveis que desligam memória e advisor; detecção de hooks, skills, plugins, memória e advisor | mesmos arquivos; cenários P1 (zero hooks, skills, memória, advisor) |
| P-03 | ambiente do pai repassado inteiro | ambiente por lista de permissão; `env_extra` só com nomes aceitos; manifest registra só os nomes | `isolamento.build_env`, testes de ambiente |
| P-04 | cobertura experimental parecia oficial | cobertura diz a origem (experimental, aprovado por pessoa, oficial); `coverage.json` com `suite`, `origin`, `origin_counts`, `experimental_only`; aviso e comando de aprovação no fim do ciclo; `sdqe aprovar-testes`; `--exigir-oficial`; bloco `approval` em `sdqe iniciar` e nas demos, aviso quando falta | `coverage_impact.py`, `test_quality.test_origins`, `tests/integration/test_aprovacao_testes.py` |
| P-05 | modelo não registrado | modelo efetivo lido de `modelUsage`/`init` em cada chamada; manifest (`llm.models_effective`) e histórico de decisões com o efetivo; `padrao_da_conta` quando `llm.model` não existe | `llm/registro.py`, `pipeline._effective_model` |
| P-06 | causa do erro só no manifest | mensagens acionáveis (`cli_autenticacao`, `cli_modelo_inexistente`, `cli_limite_uso`, `cli_orcamento_excedido`) e primeira linha do detalhe no console | `claude_cli.classify_cli_error`, `tests/unit/test_infra.py` |
| P-07 | Quickstart não gerava testes; propostas "sem motivo" | demos regeradas com o gerador atual (motivo e dependências); gerador pede motivo também para critério automático; Quickstart mostra como forçar a geração; teste que falha se os cabeçalhos ficarem desatualizados | `tests/unit/test_demos.py`, `exemplos/*/test*/sdqe/` |
| P-08 | resíduos em `~/.claude/projects` | memória automática desligada no perfil; contagem antes e depois de um ciclo completo com IA: 0 → 0 | execução da demo com IA em 04/12/2026 |
| P-09 | custo não registrado | manifest `llm` com chamadas, tentativas, falhas, duração, tokens (entrada, saída, cache) e custo estimado por etapa; linha `IA:` no console; benchmark com tokens e modelos | `llm/registro.py`, `benchmark.py` |
| P-10 | `analysis: ok` com revisão semântica falha | estado `parcial` e etapa `analysis_semantic` separada | `pipeline._mark_semantic`, teste do ciclo com IA bloqueada |
| P-11 | `analisar` mostrava "0 de N" | "Cobertura: não medida (testes não executados nesta execução)"; sem execução a cobertura não altera o código de saída | `pipeline.summarize`, `exit_code` |
| P-12 | instalador não via autenticação | `instalar.sh` mostra versão do CLI, `Autenticado: sim/não (método)` e avisa se a versão não é validada; nada sensível é impresso | `scripts/instalar.sh` |
| P-13 | Quickstart frágil | `mktemp -d`, `cp -r origem/. destino/`, reativação da `.venv` no bloco | `README.md` |
| P-14 | `git rev-parse` em ZIP | `sdqe --version` com build (arquivo `BUILD` gravado pelo instalador ou commit do checkout); manifest com `sdqe_build` | `build_info.py` |
| P-15 | severidades oscilam | sem votação nem cache (decisão do responsável); tokens e modelo efetivo registrados para correlacionar; limitação documentada | `docs/evidencias/benchmark-0.1.1.md` (15 de 18 critérios oscilam; 16 de 18 na 0.1.0) |

## Compatibilidade

- Comandos, formatos JSON e códigos de saída da 0.1.0 continuam valendo. Campos novos são
  opcionais nos schemas; `steps` aceita também `parcial`.
- A frase de cobertura ganhou a origem dos testes depois de "completamente cobertos".
- Sem o Claude CLI 2.1.336, as etapas com IA param com `cli_versao_nao_validada`.
- OAuth da conta continua o mecanismo padrão; nenhuma chave de API é exigida.
- Como o ambiente do host não passa mais ao CLI, o modelo padrão pode mudar em relação à 0.1.0
  (numa sessão do Claude Code, a 0.1.0 herdava o modelo da sessão). Fixe `llm.model`; o
  `sdqe iniciar` já grava `"opus"`. Ver `docs/evidencias/benchmark-0.1.1.md`.
