# Volume do documento indicators 1.1 (M4.0, RF-018, CA-146)

Medido em 06/12/2026 no container de desenvolvimento em nuvem (Intel Xeon @ 2,30 GHz, Python
3.13.18) com `python scripts/volume_indicadores.py --escala E`. Escala 1 = 2.000 critérios, 300
alertas, 5.000 testes, 3.000 mutantes de código e 500 de spec, com textos de tamanho realista
(critério com ~250 caracteres, mensagem de erro com ~400, trecho de código em cada mutante),
registros humanos (revisões de falha e rastreabilidade) e 20 critérios bloqueados.

| Escala | Bytes do documento | Itens | Evidências | Geração (s) | `--verificar` (s) | Pico de memória (MB) | Cabe em 20 MB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0,5 | 6.182.366 | 6.420 | 5.750 | 0,42 | — | 108,5 | sim |
| 1,0 | 12.251.391 | 12.820 | 11.170 | 0,98 | 0,52 | 180,8 | sim |
| 1,5 | 18.321.901 | 19.220 | 16.590 | 1,48 | — | 252,7 | sim |
| 1,7 | 20.750.141 | 21.780 | 18.758 | 1,51 | 0,87 | 281,5 | sim (no limite) |
| 2,0 | 24.392.471 | 25.620 | 22.010 | 2,30 | — | 325,5 | **não** |

"—": medido antes da correção de desempenho do `--verificar` (abaixo), por isso não comparável.

## Achados

1. **Indentação.** Com o JSON indentado (formato da 1.0), o documento da escala 1 tinha
   23.347.197 bytes, acima do limite de 20.971.520 do painel. O mesmo conteúdo compacto tem
   13 MB. Decisão D-M40-06 (autônoma, reversível): `canonical_json` passa a gravar sem indentação,
   com as chaves ordenadas (continua determinístico). A projeção 1.0 da escala 1 tem 5,2 MB
   compacta: a 1.1 cresce cerca de 2,3 vezes, quase tudo em `detail` (cerca de 7,2 MB) e nas
   evidências novas das fontes.
2. **`--verificar` recalculava o sha256 do artefato uma vez por evidência** (defeito de desempenho
   da 1.0): 6,6 s na escala 1 e 28 s na escala 2. Agora calcula uma vez por artefato: 0,52 s e
   0,87 s. O resultado da verificação não muda.
3. **Abertura no painel** (Chromium, `file://`, 1440×900, build do M3): escala 1 em 450 ms e escala
   1,7 em 637 ms até o Overview pronto, sem erro.
4. **Limite prático:** cerca de 1,7 vezes a escala 1 (por exemplo 3.400 critérios e 8.500 testes).
   Acima disso o painel recusa o documento pelo limite de 20 MB (mensagem do M3). Projetos maiores
   pedem uma decisão futura (por exemplo detalhe por relatório em arquivo separado ou limite
   maior); fica registrado como limitação, não implementado.

`tests/unit/test_indicadores_volume.py` roda o mesmo cenário em escala reduzida em toda suíte.
