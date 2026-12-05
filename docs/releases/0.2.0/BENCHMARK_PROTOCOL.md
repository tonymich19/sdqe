# SDQE 0.2.0 — Protocolo de benchmark comparativo

Objetivo: medir se a candidata 0.2.0 é melhor que a baseline com **a mesma referência humana**,
sem mudar rubrica, denominadores ou casos depois de ver os resultados.

## 1. Versões comparadas

- **Baseline:** `main` em `864b61b` (0.1.3). A análise semântica é a mesma da 0.1.2 (a 0.1.3 só
  acrescentou indicadores), então ela representa a "0.1.2 histórica" pedida no prompt. Se o Tony
  preferir a tag/commit exato da 0.1.2 (`7b117e4`), roda-se nele; a escolha é registrada antes
  da primeira execução.
- **Candidata:** último commit da branch da 0.2.0 no momento da M7.

## 2. Entradas congeladas

| Conjunto | Conteúdo | Uso |
| --- | --- | --- |
| B1 Golden v2 desenvolvimento | casos sintéticos de `golden/semantica-v2.json` com `split=desenvolvimento` | ajuste permitido |
| B2 Golden v2 reservado | `split=reservada` | só na M7, uma vez; não serve para ajuste |
| B3 invoice-spec-v6 | spec pública do ensaio, 18 critérios, referência humana de 04/12 (HUM-002/003) | continuidade com o benchmark da 0.1.1 |
| B4 projetos públicos autorizados | só os já usados (HD-05) | robustez |

Antes da primeira execução: SHA-256 de cada entrada, da configuração, dos prompts
(`questions_version` e equivalentes) e das regras (`decision_rules_version`) em
`evidence/m7/congeladas.txt`. Qualquer mudança invalida a comparação.

## 3. Controles

Mesmo modelo efetivo (`llm.model` fixo, registrado por chamada), mesmo CLI validado (DEC-05),
mesma máquina, isolamento verificado em todas as execuções, `sdqe benchmark` sem cache nem
reaproveitamento (AC-142), mesmo número de execuções (N = 10 por conjunto e versão; 30 para B3
se houver orçamento), mesmo paralelismo.

## 4. Referência e rubrica

- A referência é escrita e aprovada por pessoa (HD-05), por obrigação/critério: obrigações
  esperadas, achados esperados (por causa), severidade, testabilidade, decisão e cobertura.
- Casos `pendente` na referência ficam fora das medidas e são relatados como inconclusivos.
- Para a baseline (que não tem obrigações), as métricas por obrigação são **não aplicáveis**; as
  por critério (bloqueio, severidade, alertas) são comparáveis.
- Problemas introduzidos por conversor (`conversao_suspeita` ou marcados na referência) são
  contados à parte e nunca entram como defeito real.

## 5. Métricas (sempre com numerador, denominador e inconclusivos)

| Métrica | Definição |
| --- | --- |
| Precisão por alerta | alertas que correspondem a problema real da referência / alertas emitidos |
| Precisão por causa | grupos de causa corretos / grupos emitidos |
| Precisão de severidade | achados corretos com a severidade da referência / achados corretos |
| Precisão de bloqueios | obrigações (ou critérios) bloqueados que a referência bloqueia / bloqueados |
| Recall | problemas reais da referência encontrados / problemas reais da referência |
| F1 | média harmônica de precisão por causa e recall |
| Liberações indevidas | obrigações liberadas que a referência bloqueia (meta 0) |
| Bloqueios indevidos | obrigações bloqueadas que a referência libera |
| Parcial correto | critérios parciais na referência marcados parciais / parciais na referência |
| Parcial declarado integral | contagem (meta 0) |
| Resultados inventados | `expected_result` sem trecho nas fontes, aceito pelo motor (meta 0) |
| Redundância | (alertas brutos − causas únicas) / alertas brutos |
| Concordância entre execuções | pares de execuções com a mesma decisão por obrigação / pares |
| Jaccard | média, por critério, de |A∩B|/|A∪B| dos conjuntos de causas entre execuções |
| Pendentes de revisão | obrigações `pendente_revisao` / obrigações (relatado sempre, sem meta) |
| Revisões humanas necessárias | perguntas abertas + decisões pendentes por execução |
| Custo, tokens, latência | por execução e por etapa, do manifest |

## 6. Metas (§26)

Conforme HD-05: tolerância zero é impeditiva; metas percentuais só contam como atingidas com
referência adjudicada por pessoa. Métrica avaliada só por IA é relatada como "referência não
humana" e não comprova meta.

## 7. Saídas

`evidence/m7/`: entradas congeladas, relatórios JSON por execução, tabela comparativa com
numeradores e denominadores, lista de inconclusivos e custos. Nada é sobrescrito.

## 8. Validação consolidada depois da adjudicação proposta (05/12/2026)

Ordem pedida pelo Tony e seguida sem ciclo exploratório novo:

1. taxonomia (REQ-22, TAX-01..06); 2. correções das causas raiz (RC-01..07, DEC-12);
3. regressões gerais (AC-200..215); 4. todos os casos de desenvolvimento (28) com IA real;
5. regressões históricas (`scripts/verificar.sh`); 6. segurança (AC-150..153);
7. nenhuma oficialização indevida (AC-073, AC-083); 8. parcial nunca integral (AC-110..114);
9. decisões humanas pendentes em lote (HD-07, DV-01..11);
10. congelamento: SHA-256 de `golden/semantica-v2.json`, do prompt da análise
    (`PROMPT_VERSION`), da geração e de `decision_rules_version` em
    `evidence/m7b/congeladas.txt`.

Regras desta rodada:

- Os 13 casos `avaliacao` não orientam a implementação: não são lidos para ajuste e só rodam
  uma vez, depois do congelamento e da confirmação do Tony (HD-07).
- Comparação de cada caso contra a versão atual da expectativa; a versão anterior fica no
  `history` e o relatório diz qual versão foi usada.
- Se a reservada não atingir os gates, o resultado é NO-GO; expectativas não mudam para
  acomodar o resultado.
- Custo e tokens do Golden: o relatório do Golden não traz custo (lacuna da ferramenta); o
  custo vem do manifest de cada execução quando disponível, senão "não medido".

## 9. Integridade do avaliador antes da reservada (05/12/2026 02:14 UTC)

Ordem pedida pelo Tony, seguida dentro do limite de duas rodadas de correção (§29):

1. adjudicação dos 15 divergentes (HD-07) e dos 9 que passaram (HD-08) consolidadas como
   proposta; 2. não executados resolvidos (DEC-12); 3. causas arquiteturais (DEC-12, DEC-13);
   4. parser de não aplicável (DEF-GOLDEN-001); 5. auditoria e correção do avaliador
   (`RUNNER_AUDIT.md`, DEF-GOLDEN-002); 6. mutation testing do avaliador (12/12);
   7. todos os casos de desenvolvimento (33) com IA real sobre a candidata congelada;
   8. regressões históricas (`scripts/verificar.sh`); 9. matriz (`verificar_rastreabilidade.py`);
   10. aprovações humanas pendentes em lote; 11. congelamento de contratos, prompts,
   expectativas e comparadores (`evidence/m7c/congeladas.txt`).

Só depois disso a reservada roda, uma vez, sem orientar desenvolvimento nem mudar expectativa.

## 10. Rodada 3 excepcional (05/12/2026 03:01 UTC)

Ordem pedida pelo Tony: decisões consolidadas (como proposta) → correções restritas (DEC-14)
→ regressões → suíte completa → mutation testing do avaliador → isolamento real → matriz →
congelamento (candidata, comparadores, prompts, expectativas) → uma rodada real dos casos de
desenvolvimento → gates de desenvolvimento → **só se os gates passarem**, a reservada uma vez →
benchmark → `FINAL_REPORT.md` → GO/NO-GO. Sem quarta rodada automática.

Gates de desenvolvimento (antes da reservada): nenhum caso `fixture_invalida` nem
`nao_avaliado`; nenhum defeito P0 aberto; nenhuma afirmação de cobertura integral indevida;
isolamento confirmado na rodada. Sem expectativas aprovadas por pessoa (HD-07..HD-09), o
placar oficial é vazio e todo resultado (inclusive o da reservada) é **indicativo** (D-21).
As 13 expectativas reservadas foram escritas pelo Claude no M1 (`proposta_ia`): a
independência delas em relação ao agente depende da revisão humana antes do uso oficial.
Registro de versão e hashes: `evidence/m7d/reservada-registro.txt`.
