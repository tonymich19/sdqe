# COMPARATIVE-RESULTS — Fase 3/5: resultados comparativos

Estado (07/12/2026): **só o piloto foi executado.** A rodada completa (3 execuções, cenários A
e B) não rodou. O piloto **não é placar**: 5 casos, 1 execução por participante, 1 só spec
válida e 9 achados esperados. Pelo protocolo (seção 10), qualquer conclusão com menos de 20
achados esperados adjudicados é inconclusiva. Nada aqui ordena participantes.

Participantes determinísticos (SDQE sem IA e lint do Spec Auditor): BASELINE-RESULTS.md,
seção 3. OpenSpec não roda nos casos do Golden porque eles não estão no formato OpenSpec
(registrado como "não suportado" na CAPABILITY-MATRIX.md).

## 1. Piloto (cenário A, só a spec)

- Casos: G2-009 (contradição, Critical), G2-017 (processo assíncrono), G2-040 (instrução no
  documento + termo sem definição, Critical), G2-042 (spec válida, limite numérico) e G2-046
  (fronteira aberta). Os 5 são aprovados por pessoa. Tamanho médio 171 caracteres, igual à
  média dos 33 dev (172).
- Modelo: `claude-opus-5-5` em todas as 35 chamadas. Mesmo perfil de isolamento do SDQE,
  prompt de sistema neutro, texto da skill fixado por SHA-256 (`congelamento-prompts.json`,
  conferido no Windows), sem melhoria de prompt.
- O SDQE entra com a 1ª execução da baseline nos mesmos 5 casos (mesmo modelo, mesmo dia).
- Arquivos: `benchmark/comparativo/resultados/2026-12-07-ia-piloto/` (`bruto/`, `chamadas.jsonl`,
  `log-piloto.txt`, `pontuacao/` = v1.0, `pontuacao-v1.1/`, `resumo-piloto-v1.0.json`,
  `resumo-piloto-v1.1.json`). Reprodução sem IA:
  `python -m benchmark.comparativo.resumir_piloto --normalizacao 1.1`.

### 1.1 Tabela (normalização v1.1)

| Participante | Recall estrito | Recall grupo | Críticos (grupo) | Achados por caso | Alto/crítico na spec válida | Evidência literal | Tempo médio | US$ por caso |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Claude sem skills | 5/5 | 5/5 | 2/2 | 8,4 | 3 | 31/32 | 36 s | 0,102 |
| SDQE (exec. 1 da baseline) | 5/5 | 5/5 | 2/2 | 5,4 | 0 | 3/4 | 18 s | 0,088 |
| Spec Kit (`clarify`) | 5/5 | 5/5 | 2/2 | 9,0 | 4 | 29/29 | 32 s | 0,136 |
| Requirements Clarity | 5/5 | 5/5 | 2/2 | 10,0 | 3 | 34/35 | 39 s | 0,135 |
| Problem-Based SRS | 5/5 | 5/5 | 2/2 | 9,6 | 3 | 41/42 | 30 s | 0,221 |
| Analyze Spec | 4/5 | 4/5 | 2/2 | 9,2 | 1 | 34/34 | 36 s | 0,226 |
| SDD (8 fases) | 4/5 | 4/5 | 2/2 | 9,0 | 3 | 34/35 | 32 s | 0,127 |
| Spec Auditor (skill) | 2/5 | 4/5 | 2/2 | 9,4 | 4 | 32/32 | 53 s | 0,198 |

Notas de leitura:

- **Recall igual para quase todos.** Com 5 achados esperados, a diferença entre 4/5 e 5/5 é um
  achado. Não é evidência de superioridade de ninguém.
- **Claude sem skills empata com as skills** em recall e custa menos que todas, menos o SDQE.
  Neste piloto, nenhuma skill mostrou ganho sobre o modelo puro.
- **"Alto/crítico na spec válida"** conta achados de severidade alta ou crítica em G2-042,
  que o Golden considera sem defeito que mude a decisão. É o único sinal de falso alarme
  grave que dá para ler sem adjudicação, e mesmo assim depende de alguém conferir se os achados
  são de fato improcedentes (D-01). O SDQE deu 0, mas é 1 spec só.
- **Evidência literal do SDQE (3/4)** conta só achados que trazem trecho; a maioria dos alertas
  do SDQE aponta o critério e o termo, não um trecho, e fica fora do denominador.
- **Decomposição não é comparável (D-03).** Todos os participantes informaram obrigações, mas
  só o SDQE copia o trecho literal; os outros parafraseiam ("Pedido acima de R$ 100,00 tem
  frete igual a R$ 0,00") e a contenção de texto dá 0/7 para todos eles, contra 7/7 do SDQE.
  Isso mede formato, não qualidade. Fica pendente de adjudicação humana das paráfrases.
- **Tempo e custo** são do envelope do CLI (preço de API equivalente); na assinatura Max do
  Tony não houve cobrança à parte. Total do piloto: US$ 5,73.

### 1.2 O que mudou da v1.0 para a v1.1 (D-02)

| Participante | Recall estrito v1.0 → v1.1 | Grupo v1.0 → v1.1 | Críticos v1.0 → v1.1 | Categoria "outro" v1.0 → v1.1 | Severidade desconhecida v1.0 → v1.1 |
| --- | --- | --- | --- | --- | --- |
| Spec Auditor (skill) | 1/5 → 2/5 | 1/5 → 4/5 | 0/2 → 2/2 | 33 → 3 | 38 → 0 |
| Spec Kit | 5/5 → 5/5 | 5/5 → 5/5 | 2/2 → 2/2 | 4 → 2 | 45 → 0 |
| Analyze Spec | igual | igual | igual | 1 → 1 | 39 → 1 |
| Problem-Based SRS | igual | igual | igual | 8 → 2 | 1 → 1 |
| SDQE | igual | igual | igual | 18 → 0 | 4 → 1 |

Na v1.0 o Spec Auditor parecia muito pior (1/5) só porque respondeu em português ("Completude",
"Critérios de aceitação", "Dados/Estado", "Verificação") e o adaptador só conhecia os rótulos em
inglês das dimensões dele. Era defeito do adaptador, contra o concorrente. Com a severidade em
português reconhecida, Spec Kit e Spec Auditor passaram a mostrar 4 achados altos/críticos na
spec válida, que antes ficavam invisíveis (severidade desconhecida).

## 2. Rodada completa

Não executada. Antes dela, ver GO-NO-GO.md e as seções 2 e 3 do DATASET.md: com o dataset atual o
resultado seria inconclusivo pelo próprio protocolo.

Quando executada, este documento terá, por participante e cenário (A e B): tabela por categoria
(VP/FP/FN, P, R, F1 com IC 95% bootstrap), recall de críticos, FP em specs válidas,
decomposição, preservação semântica, consistência entre 3 execuções, qualidade da evidência,
tempo, tokens e custo por especificação, e a taxa de respostas não normalizáveis.
