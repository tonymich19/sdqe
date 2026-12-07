# Custo e benefício

Estado em 07/12/2026: **só a estimativa está pronta.** Os números reais de A e B entram aqui depois do piloto.

## 1. Estimativa antes de rodar (para autorização)

### Tamanho real dos prompts

Medido sem IA: o ciclo rodou com um cliente que só registra o prompt e falha, então nenhum dado saiu da máquina.

| Projeto | `analise_semantica` | `comparar_prd` | `gerar_testes` (por requisito) |
| --- | --- | --- | --- |
| Demo Python | 7,9 mil caracteres | — | 3 × 3,2–3,6 mil |
| Demo TypeScript | 7,9 mil | — | 3 × 3,3–3,7 mil |
| Invoice | 12,2 mil | 14,6 mil | 4 × 23,5–25,0 mil |
| SpecDD | 12,5 mil | — | 3 × 10,5–11,8 mil |

O revisor (`revisao_semantica`) não aparece na medição, porque só roda depois de uma análise semântica real. O teto é de 20 chamadas por ciclo.

### Custo por chamada (referências reais anteriores, mesmo CLI e mesmo perfil de isolamento)

- Caso curto do Golden semântico: cerca de US$ 0,05 por chamada (rodadas de 05/12: 49 chamadas, US$ 2,50).
- Análise semântica de uma spec grande (44 mil caracteres): US$ 0,24 a 0,40 por chamada (M1 do dashboard, 04/12).
- Geração de testes: sem registro anterior de custo. A estimativa usa US$ 0,08 a 0,25 por chamada, mais 30% para novas tentativas quando a coleta rejeita o arquivo.

### Estimativa do piloto (1 repetição de A e de B)

| Projeto | A (baseline) | B (sem semântica) |
| --- | --- | --- |
| Demo Python | US$ 0,40 a 0,80 | US$ 0,25 a 0,45 |
| Demo TypeScript | US$ 0,40 a 0,80 | US$ 0,25 a 0,45 |
| Invoice | US$ 2,00 a 4,00 | US$ 0,80 a 1,80 |
| SpecDD | US$ 1,80 a 3,50 | US$ 0,80 a 1,50 |
| **Total** | **US$ 4,60 a 9,10** | **US$ 2,10 a 4,20** |

**Piloto: cerca de US$ 7 a 13. Teto proposto: US$ 20.** São cerca de 40 a 60 chamadas e de 30 a 60 minutos no Windows.

**Ampliação** (mais 2 repetições de A e B, total de 3): cerca de US$ 14 a 27. Teto proposto: US$ 35.

**Fase 3 opcional** (`mutar-spec` com IA em A e B, só nas demos): cerca de US$ 2 a 6.

O login é da assinatura Max: esses valores são o preço equivalente de API que o CLI registra, não cobrança à parte.

### Hipótese a testar (não é resultado)

Pela estrutura das chamadas, a análise semântica deve responder por cerca de 35% a 55% do custo de IA do ciclo. A parte maior está nos projetos com PRD (comparação) e com muitos critérios sensíveis (revisor). A geração é a outra metade, e fica no B.

## 2. Resultados reais

Pendente do piloto.

## 3. Benefício perdido

Pendente do piloto. O que medir: critérios que o A bloqueia ou libera em parte e o B testa; desses, quantos testes do B fixam uma interpretação que a adjudicação considera errada; e defeitos reais que só o A aponta (no Invoice, a avaliação anterior registrou quatro achados semânticos reais: a fórmula de arredondamento do CA-007 e os campos não listados no CA-010, CA-012 e CA-018).
