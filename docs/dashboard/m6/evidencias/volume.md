# M6, PV-01 e PV-02 — Desempenho com documento de volume (evidência do CI)

Fonte: job `painel` do CI no commit `f8f6558` (branch `claude/project-thread-4kxgn7`, PR #22), job 146302966789,
concluído com sucesso. Os números foram copiados do log do job (linhas `PV-01 <navegador> <relatório>`);
nada foi rodado à mão.

**PV-02 (automação).** O job gera o documento com `python ../scripts/volume_indicadores.py --saida
.tmp/volume/indicators-escala-1.json` (escala 1: 2.000 critérios, 320 alertas, 5.000 testes, 3.000 mutantes
de código e 500 de spec) e roda, sem passo manual, os testes de volume no Chromium (CA-078 do M4.1, CA-046
do M4.2, CA-044 do M4.3, CA-040 do M4.4 e o PV-01) e o PV-01 no Firefox e no WebKit (`@volume`).
Nenhum foi pulado (0 testes pulados no log).

**PV-01 (medição).** `frontend/testes/e2e/volume-desempenho.spec.ts` mede, em cada relatório com lista
grande: abertura até a primeira tabela, filtro pelo hash, pesquisa pelo id da primeira linha e abertura do
painel de detalhe. O teste falha acima de 10 s por ação (só pega problema crítico). Os jobs usam 4
workers em paralelo (Firefox e WebKit dividem a máquina), então os tempos incluem essa concorrência.
Na matriz o filtro é `estado=coberto`: o documento de volume só tem critérios cobertos, então é o pior
caso (todas as linhas ficam).

## Chromium — Chrome for Testing 153.0.8010.12 (chromium v1243)

| Relatório | Linhas | Abertura (s) | Filtro (s) | Linhas após filtro | Pesquisa (s) | Painel (s) |
|---|---:|---:|---:|---:|---:|---:|
| Quality Report (alertas) | 300 | 1,07 | 0,09 | 100 | 0,04 | 0,03 |
| Quality Report (conformidade) | 2000 | 1,39 | 0,17 | 40 | 0,07 | 0,14 |
| Quality Report (mutação de código) | 3000 | 1,28 | 0,35 | 750 | 0,07 | 0,14 |
| Traceability Matrix | 2001 | 1,18 | 1,18 | 2001 | 0,25 | 0,12 |
| Test Execution | 5000 | 2,38 | 0,27 | 80 | 0,09 | 0,20 |
| Specification Mutation | 500 | 0,64 | 0,10 | 167 | 0,05 | 0,09 |

## Firefox — Firefox 155.0 (firefox v1543)

| Relatório | Linhas | Abertura (s) | Filtro (s) | Linhas após filtro | Pesquisa (s) | Painel (s) |
|---|---:|---:|---:|---:|---:|---:|
| Quality Report (alertas) | 300 | 1,42 | 0,14 | 100 | 0,08 | 0,08 |
| Quality Report (conformidade) | 2000 | 1,00 | 0,14 | 40 | 0,07 | 0,63 |
| Quality Report (mutação de código) | 3000 | 3,98 | 1,02 | 750 | 0,38 | 1,32 |
| Traceability Matrix | 2001 | 3,43 | 2,09 | 2001 | 0,34 | 0,96 |
| Test Execution | 5000 | 2,13 | 0,42 | 80 | 0,23 | 1,81 |
| Specification Mutation | 500 | 0,50 | 0,11 | 167 | 0,06 | 0,27 |

## Webkit — WebKit 26.6 (webkit v2359)

| Relatório | Linhas | Abertura (s) | Filtro (s) | Linhas após filtro | Pesquisa (s) | Painel (s) |
|---|---:|---:|---:|---:|---:|---:|
| Quality Report (alertas) | 300 | 1,25 | 0,13 | 100 | 0,06 | 0,08 |
| Quality Report (conformidade) | 2000 | 1,84 | 0,37 | 40 | 0,23 | 0,21 |
| Quality Report (mutação de código) | 3000 | 2,43 | 0,88 | 750 | 0,23 | 0,28 |
| Traceability Matrix | 2001 | 2,64 | 2,22 | 2001 | 0,58 | 0,22 |
| Test Execution | 5000 | 3,59 | 0,57 | 80 | 0,21 | 0,36 |
| Specification Mutation | 500 | 0,95 | 0,35 | 167 | 0,07 | 0,06 |

## Leitura

- Maior tempo medido: 3,98 s (abertura, Quality Report (mutação de código), firefox). Nenhuma ação passou
  de 10 s; nenhuma medição revelou problema crítico.
- A abertura cresce com o número de linhas (a tabela é desenhada inteira, sem paginação). No Chromium e
  no WebKit a mais lenta é a de 5.000 testes; no Firefox, a de 3.000 mutantes, com o job dividindo a
  máquina com o WebKit.
- O filtro que mantém as 2.001 linhas da matriz custa quase o mesmo que abrir a tela, porque a rota é
  redesenhada. Filtros que reduzem a lista ficam abaixo de 1 s, exceto em um caso no Firefox (750 mutantes).
- Medição local (Chromium no container de desenvolvimento, commit f8f6558) deu números da mesma ordem:
  abertura de 0,51 s a 2,10 s, filtro de 0,09 s a 1,06 s, pesquisa até 0,20 s e painel até 0,22 s.
- Limite: o documento de volume é sintético (gerado pelo script); um projeto real grande pode ter textos
  mais longos. Paginação ou tabela virtual fica como evolução, se algum projeto real precisar.
