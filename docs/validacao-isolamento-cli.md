# Isolamento do Claude CLI — validação e pendências (v0.1.1)

Este documento explica como o SDQE isola o agente de IA, que evidência sustenta cada parte e o
que **ainda não foi validado**. O isolamento reduz riscos; não é garantia absoluta.

## Escopo

- **Isolamento do agente de IA** (este documento): o processo `claude` que recebe a spec e o
  código no prompt não deve ter ferramentas, servidores MCP, conectores do claude.ai, hooks,
  skills, memória automática, advisor nem configurações herdadas do usuário ou do host.
- **Isolamento da execução de testes** (`restricted_env`): os testes e as mutações rodam como
  processos comuns do usuário, numa cópia temporária, com variáveis de nome sensível removidas
  e tempo limite. Têm acesso a arquivos e rede. **Não é sandbox.**

## O que o SDQE faz em cada chamada à IA

1. **Versão do CLI.** Lê `claude --version`. Só segue se a versão estiver em
   `VALIDATED_CLI_VERSIONS` (hoje só **2.1.336**). Versão desconhecida ou ilegível: nenhuma
   chamada (`cli_versao_nao_validada`, `cli_versao_desconhecida`).
2. **Ambiente mínimo.** Só `PATH`, `HOME`, locale (`LANG`, `LANGUAGE`, `LC_*`), `TZ`, pastas
   temporárias, proxy, certificados e as variáveis do Windows necessárias. Variáveis do host
   (`CLAUDECODE`, `CLAUDE_CODE_*`, tokens de outras ferramentas) não passam. `llm.env_extra`
   aceita só nomes de autenticação ou rede da lista do SDQE e recusa os que religariam MCP,
   memória ou outro diretório de configuração. O manifest registra só os **nomes** repassados.
   O SDQE ainda acrescenta `ENABLE_CLAUDEAI_MCP_SERVERS=false`,
   `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`,
   `DISABLE_TELEMETRY=1` e `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`.
3. **Perfil de flags.**
   `-p --input-format stream-json --output-format stream-json --verbose --no-session-persistence
   --tools "" --strict-mcp-config --setting-sources "" --disable-slash-commands
   --disallowed-tools "mcp__*" --system-prompt <SDQE> --settings
   '{"autoMemoryEnabled": false, "disableClaudeAiConnectors": true}' --debug-file <temp>
   --json-schema <schema> [--model <modelo>]`, num diretório temporário vazio (permissão 700).
   OAuth continua o mecanismo padrão: `--bare` não é usado.
4. **Sonda na mesma sessão.** A primeira mensagem da sessão é sintética ("Sonda de isolamento
   do SDQE. Dado sintético."). O evento `init` só sai depois da primeira mensagem, por isso a
   sonda vem antes do prompt real, no mesmo processo, sem cache entre chamadas.
5. **Verificação.** O SDQE confere o `init` (ferramentas = só `StructuredOutput`, sem
   `mcp_servers`, skills, slash commands, `memory_paths` ou plugins não embutidos) e o log de
   depuração (conexão MCP, conectores claude.ai não desligados, advisor, **hooks executados**,
   hooks de plugin, módulos de hooks não embutidos, skills carregadas). Log vazio, sem `init` ou
   sem a confirmação de que os conectores do claude.ai foram desligados = **inconclusivo**.
   Violação ou inconclusão na sonda: o texto do projeto **não é enviado**.
6. **Prompt real e nova verificação.** Só então o prompt (com segredos mascarados) vai na mesma
   sessão. Depois da resposta, `init` e log são conferidos de novo; se algo aparecer, a resposta
   é descartada. Nesse caso o texto daquela chamada já tinha saído: o console e o manifest dizem
   isso explicitamente.
7. **Bloqueio.** Qualquer falha de isolamento interrompe as chamadas à IA pelo resto da
   execução (sem nova tentativa). As etapas sem IA continuam; a execução fica `incompleta` e o
   console sugere `sdqe diagnosticar`.
8. **Política da organização.** Se o CLI recusar `--strict-mcp-config` porque a organização
   impõe servidores MCP (`managed-mcp.json`), o SDQE para as chamadas à IA
   (`isolamento_politica_organizacao`). Ele não tenta contornar a política. Hooks impostos pela
   organização também são detectados e param a IA.
9. **Registro.** O manifest guarda `ai_isolation` (veredito, versão do CLI, versões validadas,
   flags, nomes das variáveis, achados) e `llm` (modelo pedido e efetivo, tokens, custo estimado
   por etapa, cada tentativa). O log de depuração é apagado ao fim de cada chamada.

## Evidências (investigação V1–V11, 04/12/2026)

Ambiente: Claude CLI 2.1.336, Linux, container de nuvem, dentro de uma sessão do Claude Code,
configuração sintética por cenário (`CLAUDE_CONFIG_DIR`), servidores MCP canário e hooks
sintéticos. Evidências independentes do CLI: log do canário (processo iniciado e ferramenta
chamada), log dos hooks, proxy de hosts e `strace`. Scripts em `scripts/laboratorio-isolamento/`.

| Cenário | Canário MCP iniciado | Ferramenta MCP chamada | Hooks executados | Skills | Memória | Advisor |
| --- | --- | --- | --- | --- | --- | --- |
| B0 comando da 0.1.0 | usuário, projeto | — | usuário, projeto | 20 | sim | sim |
| B1 comando da 0.1.0, prompt pede a ferramenta | usuário, projeto | **usuário, projeto** | usuário, projeto | 20 | sim | sim |
| V1a `--strict-mcp-config` | nenhum | — | usuário, projeto | 20 | sim | sim |
| V1b controle positivo (`--mcp-config` explícito) | explícito | explícito | usuário, projeto | 20 | sim | sim |
| V3a `--setting-sources ""` | nenhum | — | nenhum | 19 | sim | sim |
| V4 `--disable-slash-commands` | usuário, projeto | — | usuário, projeto | 0 | sim | sim |
| V6a variáveis de memória e advisor | usuário, projeto | — | usuário, projeto | 20 | não | não |
| V7a `--disallowed-tools "mcp__*"` | usuário, projeto | — (ferramentas fora do `init`) | usuário, projeto | 20 | sim | sim |
| **P1 perfil completo** (3 repetições) | **nenhum** | — | **nenhum** | **0** | **não** | **não** |
| P1b perfil + `--mcp-config` (controle positivo) | explícito | — | nenhum | 0 | não | não |
| P1c perfil, ambiente herdado da sessão | nenhum | — | nenhum | 0 | não | não |
| V11a política gerenciada, sem flags | gerenciado | **gerenciado** | gerenciado, projeto, usuário | 20 | sim | sim |
| V11b política gerenciada + perfil | CLI recusa (`--strict-mcp-config` com MCP gerenciado), código 1 | — | — | — | — | — |
| V11c política com hook gerenciado + perfil | nenhum | — | **gerenciado** | 0 | não | não |

Conclusões usadas na implementação:

- `--tools ""` sozinho não isola: a 0.1.0 expunha e executava ferramentas MCP do usuário e do
  projeto, e rodava os hooks deles (B0/B1).
- Nenhuma flag isolada resolve; só o conjunto (P1) zerou todas as evidências independentes.
- `grep "MCP server"` dá falso positivo ("Artifacts MCP server not added"); o SDQE usa padrões
  exatos de conexão.
- Hooks gerenciados rodam mesmo com o perfil (V11c): por isso o SDQE detecta hooks no log e para.
- Com o perfil, os tokens de entrada caíram cerca de 79% (de ~4.800 para ~1.000 na sonda) e o
  custo estimado da chamada simples de ~US$ 0,020 para US$ 0,0025–0,005.

## Testes automatizados

`tests/unit/test_isolamento.py` usa um CLI falso (protocolo stream-json e log de depuração) e
trechos sanitizados dos logs reais (`tests/fixtures/isolamento/`): sessão isolada, violação na
sonda (nenhum dado enviado, bloqueio pegajoso), violação na resposta (resultado descartado),
sonda sem `init` (inconclusiva), política da organização, versão não validada, erro de
autenticação, `sdqe diagnosticar` e o ciclo com a IA bloqueada.

## Pendências de validação (NÃO MEDIDO)

Estes itens não puderam ser medidos no ambiente da investigação e **continuam pendentes**. A
liberação para projetos corporativos reais depende deles e da autorização da organização.

| ID | O que falta | Por quê |
| --- | --- | --- |
| V1 | `--strict-mcp-config` contra **conectores do claude.ai** (não só MCP local) | precisa de uma conta claude.ai de teste com conector controlado (canário HTTP) |
| V2 | `ENABLE_CLAUDEAI_MCP_SERVERS=false` e `disableClaudeAiConnectors` com conector real de teste | mesma conta de teste |
| V8 | OAuth pessoal e corporativo (SSO) com o ambiente mínimo, em Linux, macOS e Windows, incluindo renovação do token | o container usa outro mecanismo de autenticação |
| V11 | Política gerenciada **real** da organização (MCP, hooks, plugins impostos) | só foi simulada com arquivos sintéticos |
| CLI | Versões diferentes de 2.1.336 (por exemplo 2.1.281, usada na avaliação externa) | só a 2.1.336 foi testada; as demais são recusadas |

Roteiro detalhado: `docs/roteiro-validacao-corporativa.md` (seção "Pendências V1, V2, V8 e V11").

## Limites conhecidos

- A verificação depende do que o CLI escreve no `init` e no log de depuração. Uma versão nova
  pode mudar mensagens; por isso versões não validadas são recusadas.
- O Claude CLI atualiza sozinho por padrão. Depois de uma atualização, o SDQE recusa a IA até a
  nova versão ser validada (`scripts/laboratorio-isolamento/`) ou a versão validada ser
  reinstalada (`claude install 2.1.336`).
- A autodeclaração do modelo ("não tenho ferramentas") não é usada como evidência.
- O texto do prompt sai da máquina para o provedor do modelo. O isolamento não muda isso.
