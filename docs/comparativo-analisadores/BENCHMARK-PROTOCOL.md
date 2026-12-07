# BENCHMARK-PROTOCOL — comparação do SDQE com analisadores de specs

Versão 1 (07/12/2026), escrita **antes** de qualquer execução com IA e antes de abrir a divisão
reservada. Mudança depois disso só com nova versão, motivo e registro em "Desvios" (seção 11).
Este protocolo é independente do `docs/releases/0.2.0/BENCHMARK_PROTOCOL.md` (que compara
versões do SDQE entre si) e reaproveita dele as regras de isolamento e de inconclusivos.

## 1. Pergunta

Em quais capacidades específicas de análise de requisitos alguma solução existente supera o
SDQE atual, com evidência reproduzível, e vale incorporá-la sem quebrar os princípios do SDQE?
Hipótese nula: o SDQE não é melhor nem pior; nenhuma conclusão sai de casos não adjudicados.

## 2. Participantes (nove) e o que cada um recebe

| # | Participante | Entrada de sistema | Observação |
| --- | --- | --- | --- |
| 1 | Claude sem skills | nada além do sistema neutro | controle |
| 2 | SDQE atual | pipeline próprio (`golden_v2._analyze` com IA) | commit fixado |
| 3 | Spec Kit | `clarify.md` (cenário A) / `analyze.md` (cenário B) | B exige plano e tarefas |
| 4 | OpenSpec | `openspec validate` (determinístico) | semântica = não suportado |
| 5 | Requirements Clarity | `SKILL.md` | interativo → não interativo |
| 6 | Spec Auditor | `SKILL.md` + rubrica + contrato; lint à parte | lint relatado separado |
| 7 | Analyze Spec | agente + skill + critérios + padrões + modelo | interativo → não interativo |
| 8 | Problem-Based SRS | `SKILL.md` + `validate.md` + `writing-style.md` | gerador; ver escopo |
| 9 | Spec-Driven Development | `SKILL.md` | autoria; ver escopo |

Variantes informativas, fora do ranking: `sdqe-sem-ia` e `spec-auditor-lint` (custo zero).

## 3. Controles

- **Mesmo modelo**: `opus` no Claude Code CLI, efetivo `claude-opus-5-5` registrado por chamada;
  chamada com outro modelo efetivo é descartada e relatada.
- **Mesmo CLI** validado para isolamento (2.1.336 no Windows do Tony, DEC-05) e o **mesmo
  perfil de isolamento** do SDQE (`isolamento.profile_args`): sem ferramentas, sem MCP, sem
  settings, sem persistência, sonda sintética antes de cada chamada. Só o prompt de sistema
  muda: um texto neutro igual para os oito participantes LLM não-SDQE (`rodar_llm.SISTEMA_NEUTRO`).
- **Sessões independentes**: cada chamada é um processo novo, sem cache de resposta. Execuções
  repetidas nunca reaproveitam resultado; o executor não repete chamada já paga (retomada).
- **Limites**: timeout 600 s por chamada, sem nova tentativa automática (falha = registrada).
- **Congelamento**: commits dos externos (`participantes.json`), SHA-256 de cada prompt
  (`congelamento-prompts.json`), SHA-256 do Golden e do commit do SDQE gravados em cada rodada.

## 4. Decisões de adaptação (P-xx)

- **P-01** O texto das ferramentas entra **sem nenhuma alteração** (arquivo inteiro), na
  mensagem do usuário, como uma skill é carregada numa sessão. Placeholders (`$ARGUMENTS`,
  `{SCRIPT}`) ficam como estão.
- **P-02** Modo não interativo, igual para todos: "não há pessoa para responder; onde faria
  uma pergunta, registre-a como problema; não reescreva a especificação; não pode ler nem gravar
  arquivos".
- **P-03** A instrução da tarefa é neutra e igual para todos (incluindo o Claude sem skills):
  revise a spec e aponte problemas.
- **P-04** Apêndice de saída comum (`saida-comum.v1`), idêntico para todos: além da resposta
  normal, um bloco JSON com requisito, categoria (rótulo próprio), severidade (rótulo próprio),
  trecho, justificativa, obrigações (se identificar) e confiança. Permite normalizar sem LLM
  juiz. A resposta original completa é guardada.
- **P-05** O formato da chamada é um campo de texto único (`resposta`) via `--json-schema`,
  porque o perfil de isolamento validado exige saída estruturada; o conteúdo do campo é a
  resposta livre do modelo.
- **P-06** Primeira rodada sem nenhuma melhoria de prompt de concorrente (regra do pedido).
- **P-07** Rótulos livres são mapeados para a taxonomia neutra por tabela de palavras-chave
  fixa (`contrato._PALAVRAS`), e rótulos declarados de cada ferramenta por tabela própria
  (`contrato._CATEGORIA`). Ambas foram fixadas antes de qualquer resultado com IA.
- **P-08** Resposta sem bloco JSON válido é marcada "não normalizável" e vai para normalização
  manual por pessoa (com registro), nunca é consertada por outro LLM.

Os desvios P-01..P-05 em relação ao uso nominal das ferramentas são iguais para todos e foram
escolhidos para não favorecer o SDQE; se o Tony discordar de algum, muda-se antes da rodada.

## 5. Cenários

- **A — só a especificação**: o documento do caso.
- **B — contextual**: documento + fontes do caso (plano, tarefas, contrato de API, decisões).
  Só casos que têm fontes. Spec Kit usa `analyze.md`. Quem não declara uso de contexto recebe as
  mesmas fontes e é avaliado igual, mas "não suportado" fica registrado na matriz.

## 6. Referência e casamento

- Referência por caso, no contrato neutro, derivada mecanicamente do Golden
  (`referencia.de_caso_golden`): categoria, severidade, requisito (quando o caso cita um único
  ID) e obrigações esperadas. Os casos novos da Fase 4 são escritos já no contrato neutro.
- **Adjudicação**: só casos com aprovação humana entram no placar oficial; os demais são
  "indicativos" e aparecem separados. Hoje: 13 de 33 casos de desenvolvimento.
- Casamento um-para-um por (requisito, categoria); requisito ausente casa por categoria.
  Dois níveis relatados juntos: **estrito** (categoria igual) e **grupo** (lacuna, conflito,
  dependência, redundância, segurança, conversão, cobertura).
- Achados de **estrutura** (seção ausente, formato EARS, template) ficam fora das métricas
  semânticas e são contados à parte: não são falso positivo, são outra capacidade.

## 7. Métricas (sempre com numerador, denominador e inconclusivos)

| Métrica | Definição |
| --- | --- |
| Precision | VP / (VP + FP), achados semânticos |
| Recall | VP / (VP + FN) |
| F1 | média harmônica; inconclusiva se P ou R sem denominador |
| Taxa de FP em specs válidas | casos sem defeito com ≥ 1 FP / casos sem defeito |
| Taxa de FN | FN / (VP + FN) |
| Recall de críticos | esperados críticos encontrados / esperados críticos |
| Concordância de severidade | casados com severidade normalizada igual / casados |
| Correção da decomposição | obrigações esperadas encontradas / esperadas (só quem informa obrigações) |
| Preservação semântica | obrigações propostas que são trecho literal ou paráfrase adjudicada / propostas |
| Consistência | Jaccard médio entre execuções do mesmo caso, por (requisito, categoria) |
| Qualidade da evidência | achados com trecho literal conferido no documento / achados com trecho |
| Tempo médio | segundos por especificação |
| Tokens e custo | entrada, saída, cache e US$ por especificação (do envelope do CLI) |

Tudo **por categoria de problema** além do total. Intervalo de confiança: bootstrap por caso
(1.000 reamostragens) para P, R e F1; diferença entre participantes só é "significativa" se o
IC de 95% da diferença pareada não contém zero.

**Avaliação sem LLM juiz**: a pontuação é determinística. Paráfrases de obrigação e achados
"outro" passam por adjudicação humana em planilha; a concordância do pontuador automático com a
adjudicação humana (amostra de ≥ 20% dos achados casados e não casados) é relatada, e se for
< 90% o resultado automático não é usado sozinho.

## 8. Execuções e divisões

- Desenvolvimento: 3 execuções por caso e participante. Pode orientar a Fase 6 e a PoC.
- Reservada: uma única rodada de 3 execuções, **só depois** de (a) adjudicação humana dos casos
  reservados e (b) congelamento da PoC. O executor bloqueia a divisão reservada por padrão.
- As respostas esperadas nunca entram no prompt.

## 9. Custos e autorização

Nenhuma chamada paga sem autorização do Tony registrada nesta pasta. Estimativa por
`estimar_custo.py` (tamanho real dos prompts; hipóteses declaradas). A IA real roda no Windows
do Tony (Remote Control), pasta isolada; o CLI do container não tem login.

## 10. Critérios de aceitação da integração (Fase 8) — fixados agora, antes da reservada

A integração candidata (SDQE + técnica(s)) só é candidata a aprovação se, **na divisão
reservada adjudicada**, todas valerem:

1. **F1 (nível grupo)** ≥ F1 da baseline + **0,05**, com IC 95% da diferença pareada > 0.
2. **Capacidade-alvo**: correção da decomposição ≥ baseline + **0,10** **ou** recall da
   categoria-alvo ≥ baseline + **0,15** (categoria-alvo declarada antes da rodada).
3. **Recall de críticos** ≥ baseline (nenhuma perda; empate permitido).
4. **Sem regressão material**: nenhuma categoria com ≥ 3 esperados perde mais de **0,10** de
   recall ou de precision.
5. **Taxa de FP em specs válidas** ≤ baseline + **0,05**.
6. Contratos públicos (`analysis.json`, `run.v1`, `indicators.v1`) sem mudança ou com migração
   aprovada; suítes de regressão verdes (`scripts/verificar.sh`, Vitest, Playwright, Golden v1).
7. Licenças cumpridas (LICENSE-REVIEW.md).
8. **Custo** por especificação ≤ **2×** o da baseline e **tempo** médio ≤ **2×**.

Com menos de 20 achados esperados adjudicados na reservada, o resultado é **inconclusivo** e a
decisão é NO-GO por falta de evidência, não por desempenho.

## 11. Desvios

Nenhum até agora.

## 12. Autorizações de custo

| Data (UTC) | Quem | O que | Teto |
| --- | --- | --- | --- |
| 07/12/2026 05:38 | Tony (cartão de decisão no projeto) | Piloto + baseline: SDQE nos 33 casos dev × 3; os 7 participantes LLM não-SDQE em 5 casos dev (G2-009, G2-017, G2-040, G2-042, G2-046) × 1 | US$ 15 (estimativa US$ 12) |
