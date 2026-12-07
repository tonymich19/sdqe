# MATRIZ-COMPONENTES — o que de cada solução pode entrar no SDQE

Data: 07/12/2026. Fontes lidas nos commits fixados (`benchmark/comparativo/participantes.json`).
Licenças: LICENSE-REVIEW.md do PR #23 (todas MIT; Spec Auditor BSD-2-Clause). Reuso direto de
texto ou código exige manter o aviso de copyright e a licença no arquivo copiado.

Tipos de reuso: **direto** (copiar código ou texto com licença), **adaptação** (reescrever o
mecanismo para o contrato do SDQE), **adaptador** (chamar a ferramenta externa como está),
**inspiração** (só a ideia), **rejeitado**.

## 1. Etapas internas da análise semântica do SDQE

| Etapa | Onde está hoje | Causa-raiz ligada |
| --- | --- | --- |
| E1 Termos: sem definição (Critical), escrito, fronteira aberta | prompt + `review_to_alerts` | F6 |
| E2 Decomposição em obrigações (trecho literal) | prompt + `motor._apply_proposal` | F4, F2a |
| E3 Testabilidade e falta de informação | prompt + regra `missing_info` → parcial | **F1**, F5 |
| E4 Contradições e conflito com fontes | prompt | — |
| E5 Achados de parte 2 (detalhe em aberto, caso não coberto) | prompt | F1 (canal certo, pouco usado) |
| E6 Revisão independente | `revisor` (segunda chamada + comparação por ID) | F2a, F2b |
| E7 Marcadores lógicos e partes materiais | `semantica/texto.py` (regex) | F3, F4 |

## 2. Matriz

| Solução | Componente real | Mecanismo | Etapa | Tipo de reuso | Licença | Variante | Hipótese a testar |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Spec Kit | `clarify.md`: taxonomia de 10 áreas, status Clear/Partial/Missing | varredura por área antes de concluir | E3, E5 | adaptação | MIT | V02 | cobertura de lacunas sem aumentar falso alarme |
| Spec Kit | `clarify.md`: só perguntas que "materially impact" teste/arquitetura; top-5 por impacto × incerteza | **filtro de materialidade** | E3 (F1) | adaptação | MIT | V02, B | reduz rebaixamento indevido para parcial |
| Spec Kit | `analyze.md`: passes de duplicação, terminologia, cobertura cross-artefato, limite de 50 achados | passes dedicados | E4, E5 | adaptação | MIT | V02, B | redundância e terminologia (categorias que o SDQE não cobre) |
| OpenSpec | `validator.ts`: requisito precisa de SHALL/MUST e de cenário; perda de cenário em MODIFIED | regra determinística | pré-E2 | adaptação (reescrever em Python, PT+EN) | MIT | V03, B | normalizar critério em cenário melhora decomposição |
| OpenSpec | skills de fluxo, `verify-change` | implementação × change | — | rejeitado (fora do escopo: não analisa a spec) | MIT | — | — |
| Requirements Clarity | rubrica 100 pts (funcional 30, técnico 25, completude 25, negócio 20), rodadas até ≥ 90 | autoavaliação pontuada | E1, E3 | adaptação | MIT | V04 | pontuação por dimensão dirige perguntas melhores (pontuação é do modelo, não calculada) |
| Requirements Clarity | geração de PRD | autoria | — | rejeitado (fora do escopo) | MIT | — | — |
| Spec Auditor | `audit-rubric.md`: 10 passes adversariais | checklist por passe | E1–E5 | adaptação | BSD-2 | V05 | passes 1 (consistência), 2 (completude de comportamento), 8 (verificação) aumentam recall de contradição e de parte sem obrigação |
| Spec Auditor | `output-contract.md`: evidência literal, confiança, pergunta socrática, patch | contrato de achado | E5 | inspiração (o SDQE já exige trecho literal) | BSD-2 | V05 | confiança por achado ajuda o revisor (E6) |
| Spec Auditor | `spec_audit_lint.py` | lint de template e termos vagos em inglês | E1 | direto só da lista de termos, traduzida; resto rejeitado (template próprio) | BSD-2 | V05 | lista de termos vagos como pré-passo determinístico |
| Analyze Spec | `analysis-criteria.md`: detecção de profundidade por indicadores | regra escrita (determinizável) | pré-E1 | adaptação (indicadores em código) | MIT | V06, B | "só sinalize o que é esperado na profundidade" reduz falso alarme em spec curta |
| Analyze Spec | `common-issues.md`: biblioteca de padrões | lista de verificação | E1, E4, E5 | adaptação | MIT | V06 | padrões conhecidos aumentam recall |
| Problem-Based SRS | `validate.md`: ZigZag (ZAG-MAP, ZIG-VALIDATE, DECOMPOSE, CONSISTENCY-CHECK), axioma da independência, regra de completude | rastreio requisito ↔ necessidade | E2, E4 | adaptação | MIT | V07 | decomposição guiada por necessidade reduz obrigação ausente (F4) |
| Problem-Based SRS | `writing-style.md` (ASD-STE100) | estilo em inglês simplificado | — | rejeitado (idioma e escopo) | MIT | — | — |
| SDD (Addy Osmani) | "Surface assumptions immediately"; "reframe as success criteria" | lista explícita de premissas | E3, E5 | adaptação | MIT | V08, B | premissa explícita separa falta material de dúvida (F1) |
| SDD | seções obrigatórias (objetivo, limites, fora de escopo, perguntas abertas) | checklist de autoria | — | inspiração para o dataset (PRDs completos), não para a análise | MIT | — | — |

## 3. Componentes do SDQE candidatos a substituição

Regra pedida: não preservar implementação própria só porque existe.

| Componente interno | Alternativa externa | Situação |
| --- | --- | --- |
| Prompt da análise semântica (`spec_analyzer.PROMPT`) | estratégias V01–V08 inteiras | experimento A decide |
| Regex de marcadores lógicos (`texto._LOGICAL`) | nenhuma solução externa tem equivalente | manter; corrigir F3 (trilha R) |
| Regra `missing_info` → parcial | filtro de materialidade (Spec Kit) ou premissas (SDD) | experimento B + trilha R |
| Revisor por comparação de IDs | nenhuma solução externa tem revisão independente | manter; avaliar comparação por equivalência (trilha R) |
| Lint estrutural do SDQE | lint do Spec Auditor, `openspec validate` | só para inglês/template próprio; manter o do SDQE, avaliar regras do OpenSpec em V03 |

## 4. O que nenhuma solução externa oferece

Revisão independente com segunda chamada, motor determinístico por obrigação, conferência
literal de trechos, decisões humanas presas a hash, gate e indicadores. Nada disso tem
equivalente nos sete repositórios; esses componentes ficam fora da comparação e iguais em
todas as variantes.
