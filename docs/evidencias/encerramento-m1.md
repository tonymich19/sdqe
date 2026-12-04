# Encerramento do M1 (SDQE 0.1.3): resultados finais e pendências conhecidas

Aprovado por Tony em 04/12/2026, junto com a rodada de hardening. Sem tag nem release.

## Entregue

- Contrato `indicators.v1` e `sdqe indicadores [--saida] [--verificar]`, com os sete
  indicadores, seleção da medição, histórico de Critical, snapshot separado em temporal,
  completude e qualidade, e integridade das evidências.
- Núcleo: Quality Gate no manifest, hashes dos registros humanos, `data_origin`,
  `sdqe revisar-falha`, `registros_humanos.json`, mutation.json 1.1.
- Hardening (RF-009): `inputs.test_files` e `artifact_sha256` no manifest, verificação real do
  `file_sha256` do complemento, `sdqe rastrear` com hashes, conformidade só com evidência
  verificável.
- Spec: `docs/requisitos-indicadores.md`, CA-001 a CA-109.

## Resultados finais

| Verificação | Resultado |
|---|---|
| `scripts/verificar.sh` | ruff e mypy limpos; 925 passaram, 1 pulado; cobertura 93,53% |
| CI do PR 4 (`verificar`) | aprovado no último commit da branch |
| Demos Python e TS | Mutation Score 75,0% e 77,8%; `--verificar` sem violações |
| Golden sem IA | 10 de 10 aprovados |
| Camada validada pelo SDQE | 109/109 critérios cobertos, 678/678 testes, Mutation Score 81,6% (40 mutantes), Quality Gate aprovado |
| Custo de IA (revisão da spec) | US$ 4,04 na implementação + US$ 1,81 no hardening, preço de tabela |

Evidências: `docs/evidencias/validacao-0.1.3-m1.md`, `docs/evidencias/hardening-m1.md` e as
saídas brutas em `sdqe-dashboard-m1/entrega-m1/`, `validacao-camada/` e `hardening/` nos
arquivos do projeto.

## Pendências conhecidas

| Pendência | Destino |
|---|---|
| Specification Mutation da própria camada de indicadores não executada | M6 (validação) |
| 5 Warnings da última revisão com IA, em critérios anteriores ao hardening: CA-002 (presença de PRD no cenário), CA-087 (desempate de qualificar com o mesmo finished_at), CA-037 (value e classification com score_inconsistente), CA-042 (valor de artifact por motivo do gate), CA-090 (run_id da resolução "misto") | redação da spec; sem efeito no código |
| 7 mutantes sobreviventes classificados como possível equivalente (`integridade.py` frozen, `selecao.py` analysis or/and, `calculos.py` metric and/or, `documento.py` ensure_ascii) ou limitação do operador (`documento.py` tamanho do id 12→11 e 12→13, indent 2→3) | revisão humana; candidatos a `Equivalent` quando houver classificação humana de mutantes (N-05) |
| Classificação humana de mutantes (N-05) | fora do M1 |
| `artifact_sha256` não protege contra manifest reescrito por inteiro (hash não é assinatura) | limitação documentada |
