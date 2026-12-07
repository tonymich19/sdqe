# Comparativo do SDQE com analisadores de specs (experimental)

Branch isolada `claude/project-thread-lqt6t1`, sem merge e sem release. Pedido do Tony em
07/12/2026. A `main` está congelada para o hackathon.

| Documento | Fase | Estado |
| --- | --- | --- |
| [RESEARCH.md](RESEARCH.md) | 1 | feito |
| [LICENSE-REVIEW.md](LICENSE-REVIEW.md) | 1 | feito |
| [BENCHMARK-PROTOCOL.md](BENCHMARK-PROTOCOL.md) | 3, 5, 8 | v1, limites da Fase 8 fixados |
| [DATASET.md](DATASET.md) | 4 | Golden v2 medido; ampliação desenhada |
| [BASELINE-RESULTS.md](BASELINE-RESULTS.md) | 2 | sem IA feito; com IA aguarda autorização |
| [CAPABILITY-MATRIX.md](CAPABILITY-MATRIX.md) | 3, 6 | preliminar (declarado) |
| [COMPARATIVE-RESULTS.md](COMPARATIVE-RESULTS.md) | 3, 5 | não executado |
| [INTEGRATION-PROPOSAL.md](INTEGRATION-PROPOSAL.md) | 6, 7 | sem proposta |
| [ABLATION-RESULTS.md](ABLATION-RESULTS.md) | 7 | não executado |
| [GO-NO-GO.md](GO-NO-GO.md) | 8 | sem decisão |

## Como reproduzir

```bash
pip install -e '.[dev]'
benchmark/comparativo/buscar_externos.sh /caminho/externos     # clona nos commits fixados
pytest benchmark/comparativo/tests -q                           # contrato e pontuador
python -m benchmark.comparativo.rodar_deterministicos --externos /caminho/externos --saida /tmp/det
python -m benchmark.comparativo.estimar_custo --externos /caminho/externos
python -m benchmark.comparativo.rodar_llm --externos /caminho/externos --saida /tmp/llm   # só planeja
```

`rodar_llm --executar` faz chamadas pagas e só deve rodar depois da autorização registrada.
