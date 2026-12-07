# PROTOCOLO-V2 — variantes da análise semântica do SDQE

Versão 2 (07/12/2026), substitui o protocolo v1 do PR #23 para esta pergunta. Fixado **antes**
de qualquer chamada de IA desta fase. Mudança depois disso só com registro em "Desvios".

## 1. Pergunta e hipóteses

Pergunta: alguma técnica externa, incorporada ao SDQE (substituindo ou aprimorando a análise
semântica), melhora a análise de ponta a ponta em especificações independentes, sem piorar os
componentes seguintes?

- H0: nenhuma variante supera V00 nos critérios da seção 8.
- H-A: alguma estratégia externa completa (V01–V08) supera V00 (experimento A).
- H-B: alguma técnica isolada somada a V00 supera V00, e o híbrido V09 supera V00 e cada
  técnica sozinha (experimento B).
- H-R: correções determinísticas das causas F1, F3, F5 e F2a melhoram V00 sem IA nova
  (trilha R, por reprodução das chamadas gravadas).

## 2. Condições iguais para todas as variantes

- Mesmo modelo (`claude-opus-5-5`), mesmo CLI fixado, perfil de isolamento do SDQE, sem
  ferramentas, sem MCP, sem memória de projeto.
- Mesmo SDQE (`src/sdqe` sem mudança), mesmo motor, mesmo revisor, mesmos limites (`max_calls`).
- Mesmo contrato de saída (`SemanticReview`); a variante só muda como ele é produzido.
- Mesmos casos, na mesma ordem, 3 execuções independentes por variante e caso (1 na triagem).
- Prompts de cada variante congelados por SHA-256 antes da rodada; nenhum ajuste de prompt
  com base nos casos reservados.
- Todas as chamadas gravadas (gravador), com custo, tokens e tempo.

## 3. Variantes e experimentos

Definidas em ARQUITETURA-VARIANTES.md (seções 4 e 5): V00 controle; A = V01–V08 sozinhas
(V03 só em B); B = V00 + uma técnica por vez, V09 = V00 + técnicas aprovadas, e V09 − T_j.
Trilha R separada, sem IA nova.

## 4. Dataset

DATASET-COMPLEXO.md. Regras centrais:

- **Nenhum caso do Golden v2 dev serve de evidência de superioridade** (D-04). Os casos dev
  ficam só como teste de regressão (V00 não pode piorar neles).
- Especificações independentes: não usadas para ajustar o SDQE nem nenhuma variante.
- Divisão desenvolvimento × reservada **por documento**, antes de rodar. A reservada só roda
  depois que as variantes forem congeladas.
- Esperados (achados, obrigações, decisões) escritos e adjudicados por pessoa antes de rodar,
  sem ver saída de nenhuma variante.

## 5. Métricas

Por variante, por documento e por categoria; IC 95% por bootstrap pareado por documento
(1.000 reamostragens).

| Medida | Definição | Como se mede |
| --- | --- | --- |
| Compreensão das regras de negócio | obrigações esperadas encontradas com o mesmo significado | adjudicação de equivalência (seção 6) |
| Ambiguidades, contradições, lacunas | VP/FP/FN por categoria (taxonomia neutra do PR #23) | casamento automático + adjudicação dos não casados |
| Decomposição de obrigações | recall e precisão de obrigações por equivalência semântica | adjudicação |
| Preservação de relações lógicas | E/OU/exceção/negação/limite preservados na obrigação | checklist por obrigação esperada |
| Testabilidade | acerto da classe (total/parcial/indeterminada/impossível) por obrigação | comparação com o esperado |
| Severidade | concordância Critical/Warning/Info nos achados casados | comparação |
| Decisões | acerto da decisão por critério (liberado, parcial, bloqueado, pendente) | comparação |
| Cobertura de requisitos | critérios avaliados / critérios do documento; extensão da cobertura | automático |
| FP, FN, Precision, Recall, F1 | só depois da adjudicação dos achados extras (D-01) | adjudicação |
| Estabilidade | concordância de decisão por critério e Jaccard de achados entre as 3 execuções | automático |
| Evidência | achados com trecho literal conferido | automático |
| Custo e tempo | US$ (preço de API do CLI), tokens, segundos por documento | gravador |
| Efeito a jusante | obrigações liberadas que viram cenário de Test Spec; critérios órfãos na rastreabilidade; status do gate no projeto-fixture | pipeline do SDQE |

Diagnósticos internos do motor nunca contam como achado da spec (D-02); são relatados à parte
como medida de estabilidade da decomposição.

## 6. Adjudicação humana

- **Achados extras** (não casados com o esperado): cada um recebe "procede / não procede /
  duplicado" de uma pessoa, sem saber qual variante o produziu (variantes anonimizadas e
  embaralhadas na planilha). Só então há precision e FP.
- **Equivalência de obrigações**: obrigação proposta × esperada = "mesmo comportamento /
  parcial / diferente". O casamento automático por texto entra só como sugestão na planilha;
  a concordância dele com a pessoa é medida, e se for < 90% ele não é usado sozinho.
- Amostra dupla: 20% dos itens adjudicados por uma segunda pessoa, para medir concordância
  (kappa). Se não houver segunda pessoa, isso é registrado como limitação.
- Nenhum juiz LLM decide. Um LLM pode, no máximo, agrupar duplicados para a pessoa revisar.

## 7. Etapas e chamadas

| Etapa | O que roda | Execuções | Condição para seguir |
| --- | --- | --- | --- |
| 0 | Calibração: V00 e V01 em 2 documentos dev, para medir custo real por documento longo | 1 | aprovação de custo |
| 1 Triagem | V00–V08 e V00 + cada técnica, no dev | 1 | — |
| 2 Confirmação | V00 + as 3 melhores de A e as técnicas de B que ganharam na triagem, no dev | 3 | ganho na triagem |
| 3 Ablação | V09 e V09 − T_j, no dev | 3 | ≥ 2 técnicas aprovadas na etapa 2 |
| 4 Final | V00, melhor de A e V09, na reservada | 3 | variantes congeladas |
| 5 Jusante | Test Spec e gate para V00 e vencedora, na reservada | 1 | etapa 4 |

Trilha R: roda por reprodução das chamadas de V00 gravadas na triagem (a baseline do PR #23
não gravou a resposta da IA, só o resultado do motor), sem chamada nova.

## 8. Critérios de incorporação (fixados agora)

Uma técnica ou variante só é candidata a entrar no SDQE se, **na reservada adjudicada**:

1. F1 (nível grupo) ≥ V00 + 0,05, com IC 95% da diferença pareada > 0.
2. Correção da decomposição (equivalência) ≥ V00 + 0,10 **ou** acerto de decisão por critério
   ≥ V00 + 0,10.
3. Recall de Critical ≥ V00 (nenhuma perda).
4. Nenhuma categoria com ≥ 5 esperados perde mais de 0,10 de recall ou precision.
5. Achados altos/críticos que não procedem, em documentos sem defeito material, ≤ V00 + 0,05
   por documento.
6. Estabilidade de decisão entre execuções ≥ V00.
7. Efeito a jusante: nenhum critério válido passa a bloquear o gate; nenhuma obrigação
   esperada some do Test Spec.
8. Custo e tempo por documento ≤ 2× V00; licença cumprida; contratos públicos sem mudança (ou
   mudança aprovada à parte).

Substituição integral (experimento A) exige os mesmos critérios contra V00. Se nenhuma variante
passar, V00 fica e o resultado é documentado. Com menos de 40 achados esperados adjudicados na
reservada, o resultado é inconclusivo.

## 9. Correção dos desvios do PR #23

| Desvio | Tratamento aqui |
| --- | --- |
| D-01 precision sem adjudicação | seção 6: achados extras adjudicados às cegas |
| D-02 normalização e diagnósticos | contrato de saída é o `SemanticReview` comum; diagnósticos à parte |
| D-03 obrigações por texto | equivalência semântica adjudicada |
| D-04 dataset de ajuste | Golden v2 dev só como regressão; evidência só em documentos independentes |
| D-05 execução reaproveitada | toda variante roda nas mesmas condições, na mesma rodada |

## 10. Desvios

Nenhum até agora.
