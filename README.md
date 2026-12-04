# SDQE

O SDQE detecta problemas na especificação e na qualidade dos testes em projetos desenvolvidos com SDD. A cada ciclo curto ele faz cinco coisas:

1. lê a especificação Markdown e emite alertas Critical, Warning e Info;
2. gera testes ligados a cada critério de aceite;
3. executa os testes;
4. mostra cobertura e impacto das mudanças;
5. mede, opcionalmente, a força dos testes com mutações.

Versão 0.1.0: primeira versão incremental de um framework evolutivo. O dashboard está fora do escopo.

## Requisitos

- Python 3.11 ou mais novo, Claude Code CLI autenticado (`claude -p` funcionando) e Node.js 22.18 ou mais novo para projetos TypeScript.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
scripts/verificar.sh        # ruff + mypy + pytest no próprio SDQE
```

## Conectar uma aplicação

Na raiz da aplicação:

```bash
sdqe iniciar --integracao python-pytest     # ou node-test, ou comando (qualquer linguagem)
```

Ajuste o `sdqe.json`:

```json
{
  "schema_version": "1.0",
  "spec": "spec/requisitos.md",
  "adapter": "python-pytest",
  "source_paths": ["app"],
  "generated_tests_dir": "tests/sdqe",
  "test_paths": ["tests"],
  "app_context": "spec/contexto.md",
  "executable": ".venv/bin/python",
  "mutation": {"timeout_s": 120, "max_mutants": 200}
}
```

- `app_context` descreve como chamar o código (módulos, funções, rotas). Os testes usam esse arquivo só para saber *como* chamar a aplicação. *O que* esperar vem sempre dos critérios de aceite.
- `executable` aponta o Python (ou Node) que tem as dependências da aplicação.
- `test_paths` define o que roda na execução e nas mutações. Se omitido, vale `generated_tests_dir`.

## Qualquer outra linguagem: integração `comando`

Para Kotlin, Java, Dart, C#, Go ou qualquer executor que grave **JUnit XML**, use `"adapter": "comando"` e descreva o executor no bloco `command`. O núcleo não muda. Exemplo com Gradle:

```json
{
  "schema_version": "1.0",
  "spec": "spec/requisitos.md",
  "adapter": "comando",
  "source_paths": ["src/main/kotlin/minha/feature"],
  "generated_tests_dir": "src/test/kotlin/sdqe",
  "app_context": "spec/contexto.md",
  "timeout_s": 900,
  "command": {
    "language": "Kotlin (JUnit 5 + kotlin.test)",
    "run": ["./gradlew", "test", "--rerun", "--tests", "sdqe.*"],
    "junit_reports": ["build/test-results/test/*.xml"],
    "source_suffixes": [".kt"],
    "test_file": "Sdqe{Id}Test.kt",
    "example_test": "src/test/kotlin/minha/feature/AlgumTesteExistenteTest.kt",
    "mutation": "familia-c"
  },
  "mutation": {"timeout_s": 600, "max_mutants": 20}
}
```

- `run`: o comando de teste. O marcador `{tests}` vira os caminhos de teste; sem ele, o próprio comando escolhe o que roda. Com Gradle, use `--rerun` para o teste rodar mesmo sem mudança.
- `junit_reports`: onde o executor grava o JUnit XML. Só contam relatórios gravados durante a execução.
- `test_file`: nome do arquivo gerado. `{id}` vira `rf001`, `{Id}` vira `Rf001` e `{ID}` vira `RF-001`.
- `example_test`: um teste que já existe no projeto. O gerador copia dele o estilo, os imports e o framework, nunca os valores esperados.
- `mutation`: `familia-c` (Kotlin, Java, Dart, Go, C#, TS), `python` ou `nenhuma`. Com `nenhuma`, `--mutacao` informa que não há suporte e a execução fica incompleta.
- Opcionais: `guidance` (instruções extras para o gerador), `syntax_check` (comando com `{file}`), `test_globs`, `comment_prefix` e `ignore_dirs` (pastas de build fora das cópias de mutação).

A mutação copia o projeto para cada mutante e roda o comando de novo. Em projetos JVM isso leva de segundos a minutos por mutante, então use `max_mutants` e aponte `source_paths` para a parte que interessa.

## Uso no dia a dia

O fluxo completo (PRD opcional → esclarecimento → spec → validação → testes → aprovação → resultados) está em [`docs/fluxo.md`](docs/fluxo.md).

```bash
sdqe prd                   # com PRD: perguntas antes da spec, com trecho e linha
sdqe aprovar CA-001 CA-002 --por "Ana (QA)"            # aprova a classificação proposta
sdqe aprovar CA-004 --tipo automatico --motivo "..." --por "Ana (QA)"   # corrige
sdqe ciclo                 # especificação -> alertas -> impacto -> testes -> resultados -> cobertura
sdqe ciclo --mutacao       # o mesmo, com mutações e Mutation Score
sdqe ciclo --sem-ia        # só regras estruturais, execução e cobertura (sem custo de IA)
sdqe analisar              # só os alertas da especificação
sdqe impacto spec-antiga.md
sdqe mutar
```

Os relatórios ficam em `.sdqe/runs/<id>/` (JSON versionado; schemas em `docs/schemas/`).

Códigos de saída:

- 0: sem problemas;
- 1: problema de qualidade (Critical, regra do PRD pendente, teste falhando, critério sem teste, classificação sem aprovação ou resultado manual que falhou ou ficou sem evidência);
- 2: execução incompleta.

Para que um teste escrito à mão entre na rastreabilidade, ponha o ID do critério no nome: `test_ca_007_...` ou `test("CA-007 ...")`.

## Demonstração

Em `exemplos/` há duas demos com o Claude CLI real, em um domínio fictício de estoque, uma em Python e outra em TypeScript. As saídas reais estão em `docs/evidencias/`. Elas **não** são as aplicações de cadastro e descontos do hackathon.

Blocos opcionais do `sdqe.json` para o fluxo:

```json
"prd": {"path": "docs/prd.md", "decisions": "docs/decisoes-prd.md", "questions": "docs/prd-perguntas.json"},
"approval": {"file": "docs/aprovacoes.json", "approvers": ["Ana (QA)"]},
"manual_tests_dir": "testes-manuais"
```

Sem `prd`, a spec é validada sozinha e a comparação com o PRD aparece como não aplicável. Sem `approval`, a classificação proposta vale sem aprovação.

## Documentos

- `docs/fluxo.md`: diagrama e etapas do fluxo com PRD opcional.
- `docs/requisitos.md`: RF/RNF aprovados e as verificações novas de 04/12, ainda pendentes de aprovação.

- `docs/decisoes-de-implementacao.md`: contratos, fronteiras, diretórios, isolamento e falhas, separados em recuperado, redefinido e escolha de implementação.
- `docs/validacao-integracao-cli.md`: etapa 2, chamada real Python → Claude CLI → Pydantic.
