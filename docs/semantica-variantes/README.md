# Variantes da análise semântica do SDQE (V00–V09)

Branch experimental `claude/semantica-variantes-v00-v09`, sobre o PR #23. Sem merge na main e
sem release sem autorização. `src/sdqe` não muda; o código experimental fica em
`benchmark/semantica/` (testes: `pytest benchmark/semantica/tests`).

| Documento | Estado |
| --- | --- |
| [CAUSAS-RAIZ.md](CAUSAS-RAIZ.md) | feito, com os dados da baseline (sem IA) |
| [ARQUITETURA-VARIANTES.md](ARQUITETURA-VARIANTES.md) | feito; V00 e V01 implementadas com TDD |
| [MATRIZ-COMPONENTES.md](MATRIZ-COMPONENTES.md) | feito |
| [PROTOCOLO-V2.md](PROTOCOLO-V2.md) | fixado antes de qualquer chamada |
| [DATASET-COMPLEXO.md](DATASET-COMPLEXO.md) | desenho; depende de decisões suas |
| [ESTIMATIVA.md](ESTIMATIVA.md) | ~US$ 650 no total, por etapas; nada autorizado |
| Resultados comparativos, ablação, proposta de integração, GO/NO-GO | depois das rodadas |

Relatório de licenças: `docs/comparativo-analisadores/LICENSE-REVIEW.md` (PR #23).
