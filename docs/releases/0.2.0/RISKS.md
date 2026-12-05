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

## Limitações já aceitas (herdadas)

- Isolamento não é absoluto; `restricted_env` não é sandbox (HUM-005).
- `artifact_sha256` não é assinatura (OBS-M1-05, HUM-008).
- Pseudonimização/mascaramento é defesa em profundidade, não anonimização.
