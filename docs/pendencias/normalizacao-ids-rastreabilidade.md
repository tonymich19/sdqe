# Pendência do núcleo: ID do teste em forma de caminho não é reconhecido na rastreabilidade

Status: **aberta, não corrigida.** Achada no M2 do dashboard e registrada no M3 (05/12/2026).
O M3 não altera o núcleo; a correção pede autorização específica do Tony.

## Sintoma

`sdqe rastrear tests/sdqe/test_sdqe_rf_001.py::test_ca_001_... --criterio CA-001 --cobertura completa --por Tony`
é aceito e grava a revisão das asserções. No ciclo seguinte o critério continua em
`indicio_conformidade` com o motivo `assercoes_nao_revisadas`, como se ninguém tivesse revisado.
Com o mesmo teste escrito na forma com pontos (`tests.sdqe.test_sdqe_rf_001::test_ca_001_...`)
o critério vira `conforme`.

## Causa

Há duas formas de escrever o mesmo teste e o núcleo não normaliza entre elas:

| Onde | Forma usada |
|---|---|
| `execution.json` (adaptador pytest, `test_id` de cada resultado) | com pontos: `tests.sdqe.test_sdqe_rf_001::test_x` |
| `sdqe rastrear` (`rastreabilidade._test_path` → `test_quality.test_file`) | aceita as duas: a de caminho porque o arquivo existe, a de pontos pela tabela estática |

A comparação é feita por inclusão de texto, sem normalizar:

* `src/sdqe/indicadores/calculos.py`, na conformidade:
  `any(ln.test in t.test_id for t in cc.tests)`;
* `src/sdqe/mutation/spec_engine.py`, em `_criterion_map`: `if link.test in tid`.

`"tests/sdqe/test_sdqe_rf_001.py::test_x" in "tests.sdqe.test_sdqe_rf_001::test_x"` é falso, então
a entrada nunca casa. A inclusão de texto tem um segundo problema: `...::test_a` está contido em
`...::test_ab`, então uma revisão de `test_a` pode ser atribuída a `test_ab`.

## Impacto

* **Specification Compliance:** critério revisado por pessoa fica em `indicio_conformidade`; o
  indicador fica abaixo do real e a classificação pode ficar pior. Não produz falso "conforme".
* **Specification Mutation Score:** a ligação teste → critério declarada pela pessoa não entra no
  mapa de critérios dos testes; mutantes da spec podem ficar sem teste ligado.
* **Quality Gate:** pode continuar reprovado por conformidade não comprovada.
* **Dashboard:** nenhum. O painel mostra o que o documento traz; não corrige estados.
* **Falso positivo por prefixo** (`test_a` × `test_ab`): pode fazer uma revisão valer para o
  teste errado. Não foi observado em projeto real; está documentado aqui para a correção cobrir.

## Teste de reprodução

`tests/unit/test_pendencia_normalizacao_ids.py`:

* `test_controle_forma_com_pontos_e_conforme`: revisão gravada com `tests.t::test_a` → `conforme`
  (passa).
* `test_forma_de_caminho_deveria_ser_conforme`: mesma revisão gravada com `tests/t.py::test_a` →
  esperado `conforme`, obtido `indicio_conformidade` com `assercoes_nao_revisadas`. Marcado
  `xfail(strict=True)`: quando a correção entrar, o teste passa, o `strict` reprova a suíte e a
  marcação deve ser retirada.

```
pytest tests/unit/test_pendencia_normalizacao_ids.py -rxX
.x
XFAIL ... pendência do núcleo: ID em forma de caminho não é normalizado
```

## Proposta de correção (não aplicada)

1. Uma função única `normalizar_test_id(project, test_id) -> str` no núcleo que devolve a forma
   canônica (a do `execution.json`): troca o caminho `a/b/c.py` por `a.b.c` antes do `::` e
   mantém o nome e os parâmetros (`[...]`). Para adaptadores que não são pytest, a forma
   canônica é a do próprio adaptador (a função recebe o adaptador ou fica no adaptador).
2. `sdqe rastrear` grava o ID já normalizado (e, para auditoria, o ID como foi digitado num
   campo separado, se o schema 1.1 da rastreabilidade ganhar esse campo; sem isso, só o
   normalizado).
3. A conformidade e `_criterion_map` comparam por **igualdade** das formas normalizadas, não por
   inclusão de texto. Entradas antigas gravadas na forma de caminho passam a casar porque são
   normalizadas na leitura.
4. Testes: o de reprodução acima sem `xfail`; caso `test_a` × `test_ab` (não pode casar);
   caso com parâmetros (`test_x[1]`); entrada antiga em forma de caminho lida por um ciclo novo.

Riscos: muda estados de conformidade de projetos que já usaram a forma de caminho (de
`indicio_conformidade` para `conforme`), o que é a correção esperada, mas aparece como mudança
no histórico. A forma canônica precisa valer para os adaptadores `python-pytest`, `ts-vitest` e
`comando`.
