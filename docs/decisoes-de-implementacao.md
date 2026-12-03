# Decisões de implementação do núcleo — v0.1.0

**Data:** 03/12/2026. Este arquivo complementa o pacote de documentação aprovado (`SDQE-documentacao.zip`).

Cada item tem uma origem:

- **[Recuperada]**: consta do histórico acessível e foi confirmada (D01, D10–D14, D16, D17 do pacote).
- **[Redefinida 03/12]**: decisão nova, aprovada pelo Tony em 03/12/2026 para substituir um texto original que não foi recuperado. Não é transcrição da conversa original.
- **[Decidida pelo Tony em 03/12]**: escolha proposta na implementação e aprovada pelo Tony.
- **[Implementação]**: escolha técnica feita na implementação. Ela não é decisão do Tony, pode ser revista e deve ser aprovada ou ajustada.

## 1. Arquitetura e fronteiras dos cinco agentes

| Agente | Responsabilidade | Origem | Fronteira escolhida [Implementação] |
| --- | --- | --- | --- |
| 1. Analisador da Especificação | Apontar problemas e classificá-los como Critical, Warning ou Info | Redefinida 03/12 | `agents/spec_analyzer.py`. As regras estruturais rodam em Python. A revisão semântica usa o Claude CLI: o modelo escolhe só a **categoria**, e a severidade sai de uma tabela fixa que aplica a semântica aprovada. Alertas que citam IDs inexistentes são descartados. A linha do alerta é sempre calculada pelo SDQE. |
| 2. Gerador de Testes | Criar testes executáveis a partir dos critérios, ligados a cada critério | Redefinida 03/12 | `agents/test_generator.py`. O Claude CLI devolve o conteúdo do arquivo e um plano por critério. O Python grava o arquivo, verifica a sintaxe e confere se o executor reconhece os testes (RF02.3). Se falhar, devolve o erro ao modelo uma vez. Se falhar de novo, restaura o arquivo anterior. |
| 3. Executor de Testes | Executar e registrar passou, falhou ou não executou | Redefinida 03/12 | `agents/test_executor.py` e as integrações. Não usa IA. |
| 4. Cobertura e Impacto | Ligar requisito, critério, teste e resultado; indicar testes a revisar quando a especificação muda | Redefinida 03/12 | `agents/coverage_impact.py`. Não usa IA. A ligação vem do ID do critério no nome do teste. |
| 5. Mutações | Mutar em cópia temporária, verificar a detecção e calcular o score | Redefinida 03/12 | `mutation/operators.py` e `mutation/engine.py`. Não usa IA. |

- [Redefinida 03/12] Python coordena e calcula, o Claude Code CLI interpreta requisitos e cria testes, e o Pydantic valida dados e respostas.
- [Implementação] O Claude CLI é chamado com `-p --output-format json --json-schema … --tools "" --no-session-persistence`, a partir de um diretório temporário vazio. Sem ferramentas, o modelo não lê nem grava arquivos: quem grava é sempre o Python (RNF02). A validação real está em `docs/validacao-integracao-cli.md`.
- [Implementação] O SDQE é organizado em módulos: `contracts`, `spec`, `agents`, `adapters`, `mutation`, `llm`, `pipeline` e `cli`. Uma tecnologia nova entra como uma classe em `adapters/` registrada em `REGISTRY`, sem mudar o núcleo (RNF01).

## 2. Contratos JSON versionados (RNF08)

- [Implementação] Todo documento traz `schema_version: "1.0"`, `kind` e `generated_at`. Os tipos são `run`, `analysis`, `generation`, `execution`, `coverage`, `impact` e `mutation`. Os JSON Schemas estão em `docs/schemas/*.v1.schema.json` e são gerados por `scripts/exportar_schemas.py`. Um teste falha se eles ficarem desatualizados.
- [Implementação] Uma mudança incompatível exige `schema_version` novo. Campos novos e opcionais mantêm `1.0`.
- [Redefinida 03/12] Os estados de teste são passou, falhou e não executou. Teste que falha ou não executa leva mensagem obrigatória (RF03.2), e o contrato rejeita uma mensagem ausente. O sucesso global só existe quando todos os testes previstos rodam e passam (RF03.3), e o contrato rejeita um sucesso global incoerente com os resultados.

## 3. Estrutura de diretórios

```
src/sdqe/            núcleo (não muda por aplicação)
  contracts/         modelos Pydantic dos contratos v1.0
  spec/parser.py     leitura do Markdown aprovado
  agents/            agentes 1–4
  mutation/          agente 5
  adapters/          integrações por tecnologia (python-pytest, node-test)
  llm/claude_cli.py  chamada ao Claude Code CLI + validação Pydantic
  pipeline.py        coordenação, registro e persistência
tests/unit, tests/integration, tests/fixtures (apps simuladas)
exemplos/            demos com o Claude CLI real (domínio fictício)
docs/                decisões, validação, schemas, evidências
```

Dentro de cada aplicação avaliada [Implementação]:

```
sdqe.json                     configuração (spec, integração, código, testes)
<generated_tests_dir>/        testes gerados (com cabeçalho SDQE-GERADO)
.sdqe/runs/<run_id>/          manifest.json + um JSON por etapa
.sdqe/estado/                 última especificação analisada (base do impacto)
.sdqe/equivalencias.json      justificativas de mutações Equivalent (opcional)
```

## 4. Especificação e alertas

- [Redefinida 03/12] O formato usa `## RF-001 — Título`, `### Descrição` e `### Critérios de aceite` com `- CA-001: …`. Os IDs `CA-` são únicos no documento. Critical bloqueia só o requisito afetado. Warning e Info não bloqueiam.
- [Implementação] Severidade das regras estruturais:

| Código | Severidade | Motivo |
| --- | --- | --- |
| `REQ_SEM_CRITERIOS`, `CA_VAZIO`, `CA_ID_DUPLICADO`, `REQ_ID_DUPLICADO`, `SEM_REQUISITOS` | Critical | Falta informação essencial, ou a ligação critério → teste fica ambígua |
| `REQ_SEM_DESCRICAO`, `REQ_SEM_TITULO`, `CA_SEM_IDENTIFICADOR`, `CA_ID_FORA_DO_PADRAO`, `REQ_ID_FORA_DO_PADRAO` | Warning | Os testes ainda podem ser derivados dos critérios identificados |
| `SECAO_DESCONHECIDA` | Info | A seção é ignorada |

- [Implementação] Categorias semânticas e severidade: `INFORMACAO_ESSENCIAL_AUSENTE`, `CONTRADICAO` e `CRITERIO_SEM_CONDICAO_OU_RESULTADO` são Critical; `AMBIGUIDADE` é Warning; `SUGESTAO_CLAREZA` é Info. O prompt proíbe inventar valores de negócio.
- [Implementação] Tolerâncias de leitura: aceita travessão, meia-risca ou hífen; acentos opcionais nos nomes das seções; critério em mais de uma linha (a continuação vem indentada); blocos de código são ignorados.

## 5. Ciclo curto e feedback contínuo (D17)

- [Implementação] O comando `sdqe ciclo` executa: análise → impacto (comparado com a última especificação analisada) → geração → execução → cobertura, e opcionalmente mutações.
- [Implementação] Um requisito cuja impressão digital (título, descrição e critérios) não mudou mantém seus testes. Se mudou, os testes são gerados de novo e o impacto lista os arquivos a revisar. Testes escritos por pessoas, sem o cabeçalho `SDQE-GERADO`, nunca são sobrescritos e entram na cobertura pelo ID no nome.
- [Implementação] Códigos de saída: 0 sem problemas; 1 problema de qualidade (Critical, teste falhando ou critério sem teste); 2 execução incompleta. Com isso o comando pode rodar em hook ou CI.
- [Implementação] RF04: cobertura no formato aprovado (`X de Y automatizáveis; Z para avaliação humana`). Critérios de requisitos com Critical são contados à parte, com o acréscimo `; N bloqueados por alerta Critical`.
- [Implementação] RF05: a comparação é feita por ID. Os testes a revisar são achados procurando o ID do critério nos arquivos de teste. Mudança de título ou descrição de um requisito põe em revisão os testes de todos os seus critérios.

## 6. Mutações (RF06, RNF03)

- [Redefinida 03/12] Regras aprovadas:
  - quatro famílias de operadores;
  - cópia temporária, descartada antes da próxima mutação;
  - uma mutação por vez;
  - somente código da aplicação;
  - testes de referência rodam antes;
  - Equivalent exige justificativa verificável;
  - código mutado que não inicia ou não compila é Invalid;
  - falha do SDQE deixa a execução incompleta.
- [Recuperada] O score é `Killed / (Killed + Survived) × 100`. Invalid e Equivalent ficam fora. O resultado é `N/A` quando não há mutações válidas. O score é informativo.
- [Redefinida 03/12] Se os testes de referência falham, o score é `N/A` com motivo.
- [Implementação] Detalhes:
  - Python: mutação por token via `tokenize`. TypeScript/JavaScript: analisador léxico próprio. Strings e comentários nunca mudam. `<` e `>` em TS só mudam com espaço dos dois lados, para não confundir com genéricos.
  - Limite numérico: `n → n+1` e `n → n−1` em inteiros; `0` só vira `1`.
  - Alvos: arquivos de `source_paths` com a extensão da integração. Arquivos de teste ficam de fora.
  - A ordem é determinística e o ID é estável (`arquivo:linha:coluna:família:original->novo`). O campo `max_mutants` limita pelos primeiros da lista.
  - Classificação: erro de sintaxe → Invalid; testes que não conseguem rodar, sem nenhuma asserção falhando → Invalid (o código não iniciou); algum teste falhando → Killed; todos passando → Survived.
  - Equivalent só vale com entrada em `.sdqe/equivalencias.json`: ID, justificativa com pelo menos 20 caracteres e evidência.
  - **Tempo esgotado** [Decidida pelo Tony em 03/12/2026]: a mutação fica sem status, fora do score, listada para revisão, e a execução é marcada incompleta (código de saída 2).
  - Integridade: hash dos arquivos originais antes e depois. Se mudarem, a execução registra erro.

## 7. Segurança, integridade e falhas

- [Redefinida 03/12] RNF02: alterações e comandos ficam limitados ao projeto indicado, e segredos são mascarados nos resultados.
- [Implementação] RNF02: todo caminho do `sdqe.json` é resolvido e precisa ficar dentro da raiz do projeto. Subprocessos rodam sem shell e com lista de argumentos. Os segredos são mascarados em todo JSON gravado e em todo prompt enviado ao CLI. O mascaramento cobre padrões de chaves conhecidos, atribuições `senha=…` e valores de variáveis de ambiente com nomes de segredo. É defesa em profundidade, não garantia.
- [Implementação] RNF04: cada execução registra o SHA-256 da especificação, do código (`source_paths`) e dos testes, além do commit git (com `+alteracoes` quando há mudanças não commitadas).
- [Implementação] RNF07: cada etapa roda isolada. Uma exceção vira `falhou` com motivo, os JSON já gravados ficam preservados e o manifesto registra `incompleta`. Falha da IA não apaga os alertas estruturais.
- [Implementação] RNF05/RNF06: `scripts/verificar.sh` e `.github/workflows/ci.yml` rodam ruff (lint e formato), mypy em modo strict e pytest com cobertura mínima de 85% no próprio SDQE.

## 8. Integrações por tecnologia

- [Recuperada] A primeira versão atende Python/FastAPI (cadastro) e TypeScript/Node.js (descontos).
- [Implementação] `python-pytest` usa pytest com relatório JUnit e `--continue-on-collection-errors`, para que um arquivo quebrado não esconda os demais. `node-test` usa `node --test` com relatório JUnit e a remoção de tipos nativa do Node 22.18+, sem dependências externas. Se a aplicação de descontos usar vitest ou jest, basta uma nova integração com a mesma interface.
- [Implementação] Por enquanto as integrações foram testadas só com apps simuladas (`tests/fixtures`) e com as demos (`exemplos/`). **Nenhum teste foi executado nas aplicações de cadastro e descontos, que ainda não existem.**

## 9. Pendências

- Critérios de verificação detalhados dos RNF: este arquivo propõe verificações, mas elas não foram aprovadas.
- Comandos de teste reais, dependências e o contexto de interface (`app_context`) das duas aplicações, quando elas existirem.
- Valores de negócio das aplicações (idade mínima, faixas de desconto, elegibilidade) ficam nas especificações delas. O núcleo não os define.
