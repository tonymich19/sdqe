# Validações da 0.1.2 (04/12/2026)

Ambiente: Linux (container de nuvem), Python 3.13, Node 22.23, Claude CLI 2.1.336 com o OAuth
do ambiente, modelo pedido `opus` (efetivo `claude-opus-5-5`). Só dados fictícios (demos de
estoque e canários sintéticos). Nenhuma aprovação humana foi simulada e nenhuma suíte foi
oficializada. Saídas completas ficam fora do repositório, em `sdqe-v012-entrega/validacoes/`.

Os horários e custos são os registrados pelo CLI; custo é estimativa a preço de tabela.

## Suíte do próprio SDQE

| Item | Resultado |
| --- | --- |
| Testes | 229 coletados: 228 passaram, 1 pulado (teste com CLI real, que só roda com `SDQE_LIVE=1`) |
| Testes de regressão novos da 0.1.2 | 23, em `tests/unit/test_estados.py`. Os que reproduzem defeitos falharam antes da correção; os que guardam garantias já corretas (mensagem sanitizada, agents-md aceito com memória desligada) passavam e continuam passando |
| Cobertura do SDQE | 92% (mínimo exigido 90%) |
| ruff, ruff format, mypy strict | sem apontamentos |
| Teste com CLI real (`SDQE_LIVE=1 pytest -m live`) | 1 de 1 passou |

## Validações reais

| Validação | Como | Resultado |
| --- | --- | --- |
| Integração com o Claude CLI real | `scripts/validar_integracao_cli.py` | 6 casos com o resultado esperado: sucesso, Pydantic mais estrito que o schema (`resposta_invalida`), tempo esgotado, executável ausente, modelo inexistente e revisão de spec |
| Diagnóstico real | `sdqe diagnosticar` | `isolada`, código 0 |
| Pacote ZIP | `scripts/empacotar.sh` e `sha256sum -c` | SHA-256 confere; ZIP sem `.git`; `BUILD` = `v0.1.2 <commit> 2026-12-04` |
| Instalação limpa do ZIP | pasta nova, terminal sem venv e com ambiente mínimo (`env -i`), `bash scripts/instalar.sh` | código 0; `sdqe 0.1.2 (build v0.1.2 <commit> 2026-12-04)`; CLI 2.1.336 e "Autenticado: sim (método: oauth_token)" |
| Instalação repetida | `instalar.sh` de novo na mesma pasta | código 0; mesmo build |
| Terminal novo | `env -i bash -c '. .venv/bin/activate && sdqe --version'` | o `sdqe` da `.venv` responde com o build do ZIP |
| Quickstart do README, literal, em terminal novo | os comandos da seção Quickstart | `ciclo --sem-ia`: 5/5 passaram, 5 de 6 cobertos, CA-005 sem teste, código 1. `analisar`: Critical no CA-005, "Cobertura: não medida", isolada, código 1 |
| Demo Python, geração do zero | `rm -rf tests/sdqe && sdqe ciclo` | 2 arquivos gerados (RF-001, RF-002), RF-003 sem testes por Critical, propostas com motivo e dependências, 5/5 passaram, 3 chamadas com dados do projeto, isolada, US$ 0,13 estimado, código 1 (classificação aguardando aprovação) |
| Gate de CI | `sdqe ciclo --exigir-oficial` com testes experimentais e com qualificados | código 1 nos dois casos |
| Demo TypeScript | `sdqe ciclo --sem-ia` e geração do zero (`rm -rf test/sdqe && sdqe ciclo`) | 5/5 passaram; 2 arquivos `.test.ts` gerados; 5/5 passaram; isolada; código 1 |
| CLI não validado | Claude CLI 2.1.335 instalado numa pasta temporária (`npm --prefix`, sem tocar na instalação do usuário), `llm.executable` apontando para ele, testes apagados, `sdqe ciclo` | código 2; `analysis_semantic`, `generation` e `execution` = `bloqueado`, `impact` = `nao_aplicavel`; IA: 4 solicitações, 4 bloqueios preventivos, 0 tentativas, 0 sessões, 0 chamadas, 0 falhas, sem tokens; cobertura não medida. `sdqe diagnosticar`: `bloqueada`, código 1, sem linha duplicada |
| Falha de autenticação | A) `HOME` vazio: o CLI continuou autenticado (a credencial do ambiente não vem do `HOME`), resultado `isolada`. B) chave de API fictícia e inválida em `llm.env_extra` (`ANTHROPIC_API_KEY`) | B: `diagnosticar` com `cli_autenticacao` e código 2; `analisar` com `analysis_semantic: falhou`, IA 1 solicitação, 1 tentativa, 1 sessão, 0 chamadas com dados do projeto, 1 falha; a chave não aparece na saída. A sessão real continuou válida (`diagnosticar` depois: `isolada`) |
| Qualificação | `sdqe qualificar` (3 repetições) na suíte gerada | 5 testes `qualificado`; `ciclo` mostra "5 qualificados pelo SDQE"; suíte continua experimental |
| Mutação do código | `sdqe mutar` | Mutation Score 75%: Killed 6, Survived 2 (`app/estoque.py:5`, validação de quantidade que a spec não cobre), originais intactos |
| Mutação da spec (violações dos critérios, com IA) | `sdqe mutar-spec` | score 87,5%: Killed 7, Survived 1 (CA-004, lacuna na spec apontada), Invalid 1, Não medido 1 (CA-005, sem teste por Critical), sem classificação 1 (só falhou teste de outro critério; pede revisão humana), código 2; 23 chamadas, isolada, US$ 0,57 estimado. Depois, `qualificar` marca "detecta violação: sim" nos 5 critérios |
| Embutidos do CLI | `scripts/laboratorio-isolamento/embutidos.py` | ver `docs/validacao-isolamento-cli.md`, seção dos embutidos |

## O que não foi validado

- V1, V2, V8 e V11 da 0.1.1 continuam pendentes (conectores reais do claude.ai, OAuth pessoal
  e corporativo em Windows e macOS, política gerenciada real).
- Falha de autenticação por sessão OAuth expirada: não reproduzida, para não invalidar a sessão
  real. O cenário usado foi uma chave fictícia repassada por `llm.env_extra`, que exercita o
  mesmo caminho de erro (`cli_autenticacao`).
- O cenário com `HOME` vazio não falha neste ambiente porque a credencial vem do ambiente da
  nuvem; numa máquina com OAuth em `~/.claude` o resultado pode ser outro.
- Aprovação humana e suíte oficial: não exercitadas com dados reais (seria simular a decisão de
  uma pessoa). Os testes automatizados cobrem o fluxo com aprovações de teste.
- macOS e Windows: não testados.
