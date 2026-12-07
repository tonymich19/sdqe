# ESTIMATIVA — volume e custo das chamadas de IA

Data: 07/12/2026. **Nada foi executado nem autorizado.** Valores em preço de API equivalente
informado pelo CLI (na assinatura Max não há cobrança à parte, mas o volume consome a cota de
uso e pode levar mais de um dia).

## Base do cálculo

| Referência medida | Valor |
| --- | --- |
| SDQE (V00) em caso curto do Golden v2 (baseline 07/12) | US$ 0,080 por caso |
| SDQE em specs reais do PricePulse, só análise (07/12, 5 specs) | US$ 0,44 por spec |
| SDQE nas 8 specs do dashboard (PV-04, 07/12) | US$ 0,53 por spec |

Hipóteses: V00 ≈ US$ 0,50 por documento longo; variantes de uma chamada ≈ igual a V00;
variantes de vários passes (V02, V05, V07) ≈ 2×; híbrido V09 ≈ 2,5×. Média usada:
US$ 0,80 por documento e variante. Incerteza: ±50% até a calibração (etapa 0).

## Por etapa (PROTOCOLO-V2, seção 7; 12 documentos dev e 14 reservados)

| Etapa | Configurações | Execuções | Rodadas | Estimativa |
| --- | --- | --- | --- | --- |
| 0 Calibração | V00, V01 × 2 documentos | 1 | 4 | ~US$ 3 |
| 1 Triagem | 8 de A + 7 de B = 15 | 1 | 180 | ~US$ 145 |
| 2 Confirmação | ~6 | 3 | 216 | ~US$ 175 |
| 3 Ablação | V09 + até 4 remoções = 5 | 3 | 180 | ~US$ 215 |
| 4 Final (reservada, 14 documentos) | 3 | 3 | 126 | ~US$ 125 |
| 5 Jusante | 2 | 1 | 24 | ~US$ 10 |
| **Total** | | | | **~US$ 665** (faixa US$ 335–1.000) |

Formas de reduzir: triagem só com A ou só com B (~US$ 75); confirmação com 2 execuções;
ablação limitada às 3 melhores técnicas. Cada etapa é aprovada à parte, com o custo real da
etapa anterior.

## O que vem antes de qualquer chamada

1. Dataset de 26 documentos pronto, com esperados escritos e confirmados por pessoa.
2. Prompts das variantes V02–V08 implementados e congelados por SHA-256.
3. Sua aprovação da etapa 0 (~US$ 3).
