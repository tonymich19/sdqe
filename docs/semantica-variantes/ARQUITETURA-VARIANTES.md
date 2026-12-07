# ARQUITETURA-VARIANTES — onde a análise semântica pode variar

Data: 07/12/2026. Branch `claude/semantica-variantes-v00-v09` (sobre `a986768`, PR #23).

## 1. Princípio

Preservar CLI, contratos, motor determinístico de decisões, Human Override, rastreabilidade,
Quality Gate, evidências, indicadores e dashboard. Variar **só** a estratégia que produz a
análise semântica, a interpretação e a decomposição.

## 2. Ponto de extensão (costura) já existente

O SDQE chama a IA para a análise semântica em dois lugares, e os dois devolvem o mesmo
contrato pydantic, `SemanticReview` (`agents/spec_analyzer.py`):

| Chamada | Onde | `task` | Contrato de resposta |
| --- | --- | --- | --- |
| Análise semântica | `spec_analyzer._semantic` | `analise_semantica` | `SemanticReview` (por critério: trecho do resultado, termos sem definição, contradições, sinal de rejeição, termos escritos, fronteiras abertas, **obrigações**, partes não resolvidas, conflitos com fontes; e achados da parte 2) |
| Revisão independente | `revisor._ask` | `revisao_semantica:<CA>` | `SemanticReview` do critério |

Tudo que vem depois (alertas, `decide()` do motor, revisor, perguntas, Human Override,
Test Spec, rastreabilidade, gate, indicadores, painel) consome `SemanticReview` e não sabe
como ele foi produzido. Por isso **toda variante é um produtor alternativo de
`SemanticReview`**, e o resto do SDQE roda igual.

Implementação sem tocar `src/sdqe`: o SDQE recebe a IA por injeção
(`StructuredLLM.ask(prompt, modelo, task=...)`). Cada variante é um invólucro
`LLMComEstrategia(llm_real, estrategia)` que:

- para `SemanticReview` com `task` `analise_semantica` ou `revisao_semantica:*`: entrega o
  documento à **estratégia da variante**, que pode fazer uma ou mais chamadas à IA real,
  passos determinísticos próprios, e devolve um `SemanticReview` válido;
- para qualquer outra `task`: repassa sem mudança.

Assim o pipeline inteiro (`build_context` + `run_cycle`) roda de ponta a ponta com cada
variante, e os efeitos sobre geração de testes, rastreabilidade e gate saem do mesmo código
que o usuário roda.

## 3. Gravador e reprodutor de chamadas (ablação sem IA)

- `Gravador(llm)`: guarda, por chamada, `task`, SHA-256 do prompt, a resposta pydantic em
  JSON, tokens, custo e tempo.
- `Reprodutor(gravacoes)`: responde as mesmas chamadas a partir do que foi gravado.

Com isso, mudanças **determinísticas** (correções F3 e F5, materialidade de F1, comparação
semântica no revisor) são avaliadas reaplicando o motor sobre as respostas já gravadas, sem
nova chamada paga e com a variância da IA congelada. Só mudanças na estratégia semântica
pedem chamadas novas.

## 4. As variantes

Regra comum: **mesma** IA (Opus 5.5, perfil de isolamento do SDQE), mesmo contrato de saída
(`SemanticReview`), mesmo motor, mesmos casos, mesmas 3 execuções. O que muda é como o
`SemanticReview` é produzido. Integrar ≠ colar a skill no prompt: cada variante reimplementa
o **mecanismo** da solução (passos, taxonomia, regras, checagens determinísticas), com a
licença respeitada (LICENSE-REVIEW.md do PR #23; todas MIT, Spec Auditor BSD-2).

| Variante | Mecanismo de origem que entra | Como vira `SemanticReview` | Experimento |
| --- | --- | --- | --- |
| V00 | SDQE atual | prompt atual, 1 chamada + revisor | controle |
| V01 | Claude com instruções mínimas | só o schema `SemanticReview` + 5 linhas de regra (trecho literal, IDs reais, não inventar valores) | A (piso) |
| V02 | Spec Kit `clarify` + `analyze` | passo 1: varredura das 10 áreas da taxonomia (Clear/Partial/Missing) com priorização **impacto × incerteza**; passo 2: só lacunas de alto impacto viram `missing_info`/termo sem definição, o resto vira achado de parte 2; passes de duplicação e inconsistência de terminologia | A e B |
| V03 | OpenSpec `validate` | pré-passo **determinístico** reescrito em Python: requisito precisa de SHALL/MUST/DEVE e de cenário; cada critério é normalizado em cenário QUANDO/ENTÃO antes da decomposição; perda de cenário vira alerta | B (A não se aplica: não tem análise semântica) |
| V04 | Requirements Clarity | rubrica 100 pontos (funcional, técnico, completude, negócio) por requisito; perguntas das dimensões abaixo do limiar viram `undefined_terms`/`missing_info` | A e B |
| V05 | Spec Auditor | 10 passes adversariais da `audit-rubric.md`, cada achado com evidência, confiança e pergunta socrática; passes 1 (consistência), 2 (completude de comportamento) e 8 (verificação) mapeados para contradições, partes sem obrigação e testabilidade; lint traduzido como pré-passo determinístico só para termos vagos | A e B |
| V06 | Analyze Spec | detecção de profundidade da spec + regra "só sinalize o que é esperado nessa profundidade" + biblioteca `common-issues.md` como lista de verificação | A e B |
| V07 | Problem-Based SRS | ZigZag: para cada requisito, problema do cliente (CP) → necessidade (CN) → FR; obrigação sem necessidade rastreável ou necessidade sem obrigação vira lacuna; decomposição guiada por necessidade | A e B |
| V08 | SDD (Addy Osmani) | "surface assumptions" (premissas explícitas por critério) e "reframe as success criteria"; premissa não escrita na spec vira `missing_info` candidato; perguntas abertas viram parte 2 | A e B |
| V09 | Híbrido | só as técnicas que passarem na ablação do experimento B, combinadas | B |

## 5. Experimento A (substituição) e B (aprimoramento)

- **A — Substituição**: a estratégia da variante produz o `SemanticReview` **sozinha**, sem o
  prompt atual do SDQE. Pergunta: alguma abordagem externa, adaptada ao contrato, supera a
  análise atual de ponta a ponta?
- **B — Aprimoramento**: o prompt atual fica; cada técnica entra como **um** acréscimo
  isolado (pré-passo, checklist, pós-filtro ou segunda chamada). Ablação: V00 + T_i para cada
  técnica i; V09 = V00 + técnicas aprovadas; e V09 − T_j para cada j (contribuição marginal).
  "Mais instrução" não é presumido melhor: todo acréscimo tem de ganhar contra V00.

Correções determinísticas (F3, F5, materialidade de F1, revisor semântico) **não** são
técnicas externas. Elas formam uma trilha separada, **R** (regras), avaliada por reprodução das
chamadas gravadas, e só entram no motor se você aprovar. Se entrarem, entram para todas as
variantes ao mesmo tempo (o motor é comum).

## 6. Efeitos a jusante

Para cada variante, além da análise:

- **Test Spec / geração de testes**: `sdqe especificar-testes` e `recomendar` sobre a análise
  (determinístico na parte de recomendação; IA só se aprovada), medindo obrigações liberadas
  que chegam a cenário de teste.
- **Rastreabilidade**: matriz critério → obrigação → teste; conta obrigações órfãs e critérios
  sem obrigação.
- **Quality Gate**: status do gate num projeto-fixture com código e testes fixos (mesmo código
  para todas as variantes), para ver se a variante muda o gate por motivo certo (bloqueio de
  critério defeituoso) ou errado (bloqueio de critério válido).

## 7. O que não muda

- `src/sdqe` continua igual na branch de variantes; o código experimental fica em
  `benchmark/semantica/` (fora do pacote e dos `testpaths`).
- Contratos públicos (`analysis.json`, `run.v1`, `indicators.v1`) não mudam; se uma variante
  precisar de campo novo (ex.: materialidade em `missing_info`), isso é proposta de mudança de
  contrato, registrada e aprovada à parte.
