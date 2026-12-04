# Requisitos do SDQE

Os seis RF e os oito RNF são os aprovados em 03/12/2026 (pacote `02-requisitos.md`, numeração editorial). Os enunciados não mudaram. Em 04/12/2026, o Tony pediu o fluxo de `docs/fluxo.md`. As verificações novas estão marcadas como **[04/12, pedido do Tony]** e ainda precisam da aprovação dele com este texto.

## Requisitos funcionais

### RF01: analisar a especificação e apontar problemas

Aprovadas em 03/12:

1. Identifica RF, RNF e critérios no formato aprovado.
2. Gera alertas para campos ausentes, IDs repetidos e regras ambíguas ou contraditórias.
3. Cada alerta tem localização e classe (`Critical`, `Warning` ou `Info`).

Novas [04/12, pedido do Tony]:

4. O PRD é opcional. Quando existe, o SDQE o analisa antes da spec e faz perguntas concretas sobre informação ausente, ambígua ou contraditória. Cada pergunta mostra o trecho literal e a linha que a motivaram.
5. Uma regra do PRD com dúvida `Critical` aberta não é liberada para a spec até que uma pessoa responsável responda e o time registre a resposta no PRD ou numa decisão vinculada. A parte da spec escrita antes disso recebe `Critical`. As regras claras seguem.
6. Depois de escrita, a spec é validada quanto a estrutura, clareza, consistência e testabilidade. Com PRD, ela também é comparada com o PRD, e o SDQE aponta omissões, contradições e comportamentos acrescentados sem respaldo, com o trecho de origem. Sem PRD, a comparação é marcada como não aplicável e não bloqueia nada.
7. Um `Critical` impede gerar testes só para o critério afetado, que é encaminhado para esclarecimento com o trecho. Os demais critérios seguem. Isso muda a D08: antes, o Critical bloqueava o requisito inteiro.

### RF02: criar testes a partir dos critérios

Aprovadas em 03/12:

1. Cria testes executáveis para critérios automatizáveis.
2. Informa os critérios não automatizáveis e o motivo.
3. Confere a sintaxe e o reconhecimento pelo executor antes de entregar.
4. Cada teste informa o critério que verifica.

Novas [04/12, pedido do Tony]:

5. Os testes saem só da spec validada (critérios liberados), nunca do PRD.
6. Para cada critério, o SDQE propõe a classificação automático ou manual, com motivo e dependências.
7. Um critério manual recebe um roteiro com condições iniciais, passos, resultado esperado, resultado observado e campo para evidência.
8. Uma pessoa designada aprova ou corrige a classificação. A decisão fica registrada, com motivo quando há correção, e manda na geração seguinte. Se o critério mudar, a aprovação expira.

### RF03: executar e registrar passou, falhou ou não executou

Aprovadas em 03/12: as três verificações (estado por teste, mensagem em falha e sucesso global só com todos passando).

Nova [04/12, pedido do Tony]:

4. Resultados manuais dependem de execução humana. O SDQE só os aceita com resultado observado, evidência e executor, e os grava num relatório separado (`manual_execution`).

### RF04: mostrar teste e resultado por requisito e critério

Aprovadas em 03/12: as três verificações. O formato continua `X de Y automatizáveis; Z para avaliação humana`.

Novas [04/12, pedido do Tony]:

4. Os cenários manuais têm resumo próprio (passaram, falharam e aguardando execução humana) e nunca entram na cobertura automática.
5. Cada falha recebe uma origem provável (código, spec ou teste), com o motivo e o que verificar de novo.

### RF05: identificar o que mudou e os testes a revisar

Aprovado em 03/12, com as verificações operacionais derivadas.

Nova [04/12, pedido do Tony]:

4. Uma mudança no PRD ou na spec marca para nova validação os critérios atingidos.

### RF06: mutações

Sem mudança.

## Requisitos não funcionais

RNF01–RNF08 sem mudança de enunciado. Como o fluxo novo os cumpre:

- **RNF01:** o fluxo entra nos módulos `prd/` e `approvals.py` e nos agentes existentes, sem agente novo e sem regra de linguagem no núcleo.
- **RNF02:** os caminhos novos (PRD, decisões, perguntas, aprovações, roteiros) ficam presos à raiz do projeto.
- **RNF04:** o manifesto registra também o SHA-256 do PRD.
- **RNF07:** se a análise do PRD falhar, ou se uma regra nova ficar sem análise, a execução é marcada incompleta.
- **RNF08:** contratos novos `prd_analysis`, `classification_approvals` e `manual_execution`, todos em `docs/schemas/`.
