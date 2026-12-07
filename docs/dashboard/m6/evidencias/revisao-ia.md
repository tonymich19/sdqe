# M6, PV-04 — Revisão semântica das specs com IA

Rodada única por spec no Windows do Tony via Remote Control, autorizada por ele em 07/12/2026
00:07 UTC (card "Rodar no meu computador agora"). Pasta `C:\repository\sdqe-validacao-020\pv04-revisao`,
arquivos do commit `e66f272`, SDQE 0.1.3 (build `ec41aac59b79`, o mesmo das rodadas de 06/12),
Claude CLI 2.1.336 (`claude.exe` do prefixo `cli336`), isolamento "isolada" em todas as rodadas, modelo
efetivo `claude-opus-5-5`, uma chamada por spec, nenhuma falha. Custo estimado total US$ 4,26 (preço
de tabela; com OAuth não é cobrança). Nenhum `decidir`, `aprovar`, `aprovar-testes`, `aprovar-suite`,
`reclassificar` ou `aprovar-test-spec` foi executado. Os arquivos da rodada (`relatorio.md`, `.sdqe` de
cada pasta, saída do terminal) ficaram no computador do Tony; os números abaixo vêm do relatório dela.

Limite: o analisador usado é o da 0.1.3 (build `ec41aac`), 78 commits atrás de `e66f272`. O resultado
mostra como esse analisador lê as specs atuais.

| Spec | Execução | Tempo | Custo (US$) | Critical/Warning/Info | Pendentes | semantic_problems |
|---|---|---:|---:|---|---:|---:|
| M4.0 | 20261207T010724Z-cf553d | 163 s | 0,59 | 0/13/1 | 29 | 65 |
| M4.1 | 20261207T011030Z-12fbfd | 173 s | 0,63 | 0/18/2 | 24 | 36 |
| M4.2 | 20261207T011323Z-636c1a | 111 s | 0,41 | 1/11/0 | 27 | 46 |
| M4.3 | 20261207T011513Z-8c23d6 | 151 s | 0,51 | 0/19/1 | 22 | 40 |
| M4.4 | 20261207T011744Z-ecc695 | 190 s | 0,80 | 0/10/3 | 22 | 42 |
| M4.5 | 20261207T012054Z-b4082b | 106 s | 0,36 | 1/9/1 | 19 | 35 |
| M4.6 | 20261207T012241Z-f9e3c2 | 98 s | 0,36 | 1/8/0 | 20 | 28 |
| M5 | 20261207T012436Z-7edefe | 146 s | 0,60 | 1/13/1 | 20 | 38 |
| Total | | | 4,26 | 4/101/9 | 183 | 330 |

O código de saída 1 de cada rodada é o Quality Gate "reprovado" por critérios pendentes de revisão,
como nas rodadas de 06/12; não é falha de execução.

## Critical (tratados antes de fechar o M6)

| Spec | Alerta | Avaliação | Tratamento |
|---|---|---|---|
| M4.2, M4.5, M4.6 (Critical); M4.3, M4.4 (Warning) | CA-001: a spec não diz como um "texto fixo marcado" é marcado | Real na spec. A implementação já usa o atributo `data-fixo` (os testes de CA-001 excluem `[data-fixo]`), mas a spec não dizia | CA-001 das cinco specs passa a dizer "elemento com o atributo data-fixo, usado só nos textos fixos escritos nesta spec". Sem mudança de código |
| M5 | CA-020: "o Overview" não é descrito nem se diz o que prova que carregou | Real | CA-020 diz o que é o Overview e o sinal: `#gate` visível, 6 cards de indicador e o link para `#/quality-gate` abrindo o Quality Gate Report (o que `painel-gerado.spec.ts` já confere) |

A revisão estrutural (`sdqe analisar --sem-ia`) das seis specs alteradas continua 0/0/0. Não houve
rodada de IA depois da correção (uma rodada por spec, sem repetição).

## Warnings e Infos (registrados, sem mudança nesta entrega)

Agrupados por tema. Nenhum aponta comportamento errado do dashboard; todos pedem que a spec diga
algo que hoje está no teste ou no código.

| Tema | Onde | Situação |
|---|---|---|
| "Sem erros", "fica pronto", "gráfico desenhado" sem sinal escrito | M4.1 a M4.6 | Os e2e usam sinais fixos (erros de console e de página, `#titulo-pagina`, `graficosRelatorio` em `apoio.ts`); a spec não os nomeia |
| Documento ou variante de partida não dito em um cenário | M4.1 a M4.6 | As variantes e o documento de cada teste estão em `frontend/testes/variantes-*.ts` |
| Aprovação das referências visuais criadas no próprio marco | M4.1 a M4.3 | Referências tiradas do CI e versionadas; aprovação humana fica com o Tony |
| Textos e formatos exatos (aviso de filtros ignorados, rótulos, separador do hash, formato pt-BR) | M4.1 a M4.6, M5 | Definidos no código comum (`relatorio.ts`, `rotas.ts`) |
| Requisitos sem critério próprio (filtros com vários valores, ordens `-id`, contagem ausente, `--painel` em `analisar`/`mutar`/`mutar-spec`, erros de leitura do `sdqe painel`) | M4.3, M4.4, M5 | Parte coberta por testes sem CA próprio (`test_painel_cli.py`, testes de rotas); o resto é lacuna de spec |
| Contrato 1.1: valores na fronteira (500 caracteres, unidade de contagem, `availability_reason` de `change_impact`) | M4.0 | Definidos em `src/sdqe/indicadores` e `docs/indicadores-detalhe.md`; a spec não fixa a unidade |
| Inconsistências de redação (maiúscula, "só", "(contrato 1.0)" contém 0) | M4.1, M4.3, M4.4, M4.5, M5 | Info; sem efeito nos testes |

Um alerta da M4.6 foi descartado pelo próprio SDQE por citar um id inexistente (RF-004/CA-021, sobre o
bloco "Gate por risco" no contrato 1.0).

Os `semantic_problems` (330) são, como na revisão da M4.0 v2, sobretudo `obrigacao_sem_resultado` e
`marcador_logico_perdido` em critérios com várias afirmações; é limitação conhecida da decomposição
(registrada em `docs/dashboard/m4/m4.0/revisao-sdqe/tratamento-v2.md`).

## Resultado

PV-04 feita. Os quatro Critical eram lacunas reais de redação, não de comportamento, e foram
corrigidos nas specs. Os 101 Warnings ficam registrados como dívida de spec para uma versão futura; a
decisão de tratá-los é do Tony.
