# Laboratório de isolamento do Claude CLI

Scripts usados na investigação V1–V11 da v0.1.1 (04/12/2026) para validar o perfil de
isolamento do SDQE (`src/sdqe/llm/isolamento.py`). Servem para **revalidar uma nova versão do
Claude CLI** antes de acrescentá-la a `VALIDATED_CLI_VERSIONS`. Resultados e método:
`docs/validacao-isolamento-cli.md`.

Regras de uso (as mesmas da investigação):

- Só dados fictícios: servidores MCP canário locais (`canario_mcp.py`, `canario_mcp_http.py`),
  hooks sintéticos (`hook.py`) e um proxy de registro de hosts (`proxy_log.py`).
- Cada cenário usa um diretório de configuração sintético (`CLAUDE_CONFIG_DIR` em `runs/`);
  as configurações globais, credenciais e permissões da máquina não são alteradas.
- Não copie credenciais OAuth para `runs/`. Para autenticação pessoal use `cfg_real=True`,
  que só lê a configuração real (sem gravar nela), ou uma variável de autenticação de teste.
- Os logs em `runs/` podem conter nomes de máquina, caminhos e hosts: trate como sensíveis e
  não os anexe a chamados sem revisar. `runs/` não deve ser versionado.
- A política gerenciada (V11) usa `unshare -m` com uma cópia de `/etc` montada só para o
  processo de teste (precisa de root, Linux). O `/etc` real não muda.

Arquivos:

| Arquivo | Uso |
| --- | --- |
| `rodar.py` | roda um cenário e coleta evidências independentes (canário, hooks, proxy, strace) e as do CLI (debug-file, `init`, `result`) |
| `lote1.py` … `lote4.py` | cenários B0–B2, V1, V3–V7, V9–V11 e o perfil completo P1 |
| `gate2.py` | sonda na mesma sessão (mensagem sintética, verificação, segunda mensagem) |
| `canario_mcp.py`, `canario_mcp_http.py` | servidores MCP canário (stdio e HTTP) que registram conexão e chamada |
| `hook.py` | hook sintético que registra a execução |
| `proxy_log.py` | proxy CONNECT que registra só os hosts |

Revalidar uma versão nova: rode `python3 lote3.py` e `python3 lote4.py` (perfil completo e
controles) e `python3 gate2.py` com e sem argumento (controle positivo com `--mcp-config`).
O perfil só pode ser aceito se os controles positivos acusarem a violação e os cenários com o
perfil completo não mostrarem conexão MCP, hook, skill, memória ou advisor nas evidências
independentes. Depois disso, rode `sdqe diagnosticar` e os testes `tests/unit/test_isolamento.py`.
