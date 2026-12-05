# SDQE 0.2.0 — Riscos, limitações e hipóteses

| ID | Risco / hipótese | Impacto | Mitigação | Estado |
| --- | --- | --- | --- | --- |
| RSK-01 | Decompor critérios em obrigações pela IA aumenta a superfície de erro semântico (partir condições conjuntas, perder negações) | liberação indevida | trecho literal conferido; marcadores lógicos conferidos (AC-044); obrigação única quando inseparável; na dúvida `pendente_revisao` | aberto |
| RSK-02 | Bloqueio por obrigação pode liberar teste de parte cuja interpretação depende da parte indefinida | liberação indevida | contraexemplo do §13 (AC-052); revisor nas liberações parciais (REQ-10); métrica "liberações indevidas" = 0 | aberto, depende de HD-01 |
| RSK-03 | O revisor usa o mesmo modelo: erros correlacionados | falsa confiança | concordância nunca aprova (AC-083); referência humana mede a precisão; HD-04 oferece modelo diferente | aberto |
| RSK-04 | Mais chamadas de IA → custo e latência maiores | custo | teto de revisões, medição de custo/tokens por etapa | aberto |
| RSK-05 | Reaproveitar decisões pode esconder instabilidade | métrica enganosa | só decisões humanas; benchmark e Golden sem reaproveitamento; métricas separadas (REQ-16) | aberto, depende de HD-02 |
| RSK-06 | Golden v2 escrito pelo Claude: expectativas podem refletir o mesmo viés do motor | referência contaminada | marcado `proposta_ia`/não aprovado; adjudicação humana; split reservado não usado para ajuste | aberto, depende de HD-05 |
| RSK-07 | Sem a avaliação semântica original da 0.1.2, SEM-013/014/018 são hipóteses | trabalho em problema errado | casos sintéticos explícitos no Golden; prioridade P1/P2 | aberto |
| RSK-08 | CLI 2.1.337 no container não validado; em 05/12 o 2.1.336 instalou num prefixo temporário, mas o CLI do container está sem login para processos filhos | validação real, IA no Golden e benchmark bloqueados | DEC-05; sem copiar credenciais nem contornar o isolamento; rodar no computador do Tony ou num container com login | **materializado (05/12)** |
| RSK-09 | Mudança dos contratos quebra o dashboard (PR #6) | regressão no consumidor | `indicators.v1` inalterado (AC-180); campos novos opcionais | controlado |
| RSK-10 | Precisão/recall dependem de adjudicação humana que pode não acontecer antes do hackathon (07/12) | metas não comprovadas | relatar "não medido" e NO-GO para essas metas; nunca medir contra referência de IA | aberto |
| RSK-11 | Classificação documental por heurística erra em documentos híbridos | análise errada | tipo declarado prevalece; híbrido por seção; `unknown` nunca liberado | aberto |
| RSK-12 | Prompt injection em documentos de entrada | decisão manipulada | documento como dado delimitado, decisão só no Python, achado `instrucao_no_documento` (AC-150) | aberto |
| RSK-13 | Escopo grande para uma iniciativa | atraso / corte silencioso | plano por etapas, backlog explícito (HD-06), gate sem retirada silenciosa | aberto |
| RSK-14 | Quando o teste não cita o OB-id, a verificação da obrigação é atribuída pelo critério | cobertura por obrigação superestimada | geração recebe só `testar_somente`; obrigação retida nunca conta como coberta; `extent` e `maturity` separados; teste humano sem OB-id fica como evidência experimental | aberto |
| RSK-15 | Listas genéricas de termos (juízo de valor, medida ausente, detalhe de implementação) não cobrem todo vocabulário | termo fora da lista segue a classe dada pela IA, limitada a impossível/indeterminada; detalhe fora da lista mantém "parcial" | listas curtas e genéricas, testadas; nenhuma cita caso do Golden; ampliar só com caso novo de desenvolvimento | aberto |
| RSK-16 | A regra do qualificador retido depende de a IA deixar o qualificador na ponta, fora do trecho | se a IA incluir o qualificador, a obrigação inteira fica bloqueada (conservador) | conservador por padrão; só termos vagos podem ficar fora; valores e referências nunca | aberto |
| RSK-17 | Adjudicação ainda não confirmada (HD-07) e reservada sem aprovação | placar vazio; sem GO | pedido em lote ao Tony; reservada só depois do congelamento e da confirmação | aberto |

- **RSK-18** — Lista de obrigações esperadas agora exaustiva (DV-18): casos reservados escritos
  antes desta regra podem falhar por quantidade sem erro do SDQE. Mitigação: o relatório mostra
  o campo; decisão do Tony antes da reservada (HD-08).
- **RSK-19** — Viabilidade no formato antigo em caso reservado deixa o caso `nao_avaliado`
  (sem comparador). Mitigação: relatado como tal, nunca como aprovado.
- **RSK-20** — Atomicidade: a geração recebe os cenários, mas a cobertura não confere que eles
  foram escritos (LIM-ATOM-01).

- **RSK-21** — Equivalência de decomposição (D-19) por cobertura textual e campos semânticos:
  não é prova semântica completa; uma paráfrase fora do texto literal não passa. Mitigação: as
  obrigações do SDQE são sempre trechos literais; 16 mutações do avaliador.
- **RSK-22** — Instância de Examples identificada pelos valores escritos na proposta da IA; sem
  valores, o critério fica pendente (conservador).
- **RSK-23** — As 13 expectativas reservadas foram propostas pelo Claude (M1); sem revisão
  humana a reservada só dá resultado indicativo (D-21).
- **RSK-24** — Cenários atômicos associados pelo nome do teste: indica implementação, nunca
  validação; a cobertura fica parcial (DV-17).

- **RSK-25** — Classificação do tipo de condição (MUD-06) e localização da parte usada do
  alvo (MUD-05) por marcadores e palavras do texto: casos fora dos marcadores ficam sem tipo
  ou pendentes (direção conservadora); o tipo orienta a geração, não decide liberação.
- **RSK-26** — MUD-03 depende de a categoria do detalhe coincidir entre o item faltante e o
  trecho; sem literal no trecho o detalhe continua dispensável.

## Limitações já aceitas (herdadas)

- Isolamento não é absoluto; `restricted_env` não é sandbox (HUM-005).
- `artifact_sha256` não é assinatura (OBS-M1-05, HUM-008).
- Pseudonimização/mascaramento é defesa em profundidade, não anonimização.
