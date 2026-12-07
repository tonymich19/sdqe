# Matriz de capacidades por cenário

Legenda: **Sim** = funciona igual ao baseline; **Parcial** = funciona com perda descrita; **Não** = indisponível; **N/M** = não medido ainda (depende do piloto).

Fonte: leitura do código (DEPENDENCY-ANALYSIS.md), testes NS-01 a NS-09 e o cenário C rodado em 07/12. As colunas de A e B serão conferidas com o piloto.

| Capacidade | A (baseline) | B (sem semântica) | C (sem IA) |
| --- | --- | --- | --- |
| Validação estrutural da spec | Sim | Sim | Sim |
| Análise do PRD e perguntas antes da spec | Sim | Sim | Só com perguntas já gravadas |
| Checagem estrutural spec × PRD | Sim | Sim | Sim |
| Comparação semântica spec × PRD | Sim | **Não** (não avaliada) | Não |
| Achados de ambiguidade, termo indefinido e contradição | Sim | **Não** (não avaliados) | Não |
| Bloqueio de critério ambíguo antes da geração | Sim | **Não**: o critério recebe teste | Não se aplica (sem geração) |
| Decomposição do critério em obrigações | Sim | **Não**: uma obrigação por critério | Não |
| Liberação parcial e "testar somente / não testar" | Sim | **Não** | Não |
| Revisor de critérios sensíveis | Sim | **Não** | Não |
| Histórico de decisões e `sdqe divergencias` | Sim | **Não** (não é gravado) | Não |
| Human Override sobre obrigação semântica | Sim | Parcial (só por critério) | Parcial |
| Reclassificação de severidade (P2) | Sim | Parcial (só alertas estruturais) | Parcial |
| Test Specification (P1) | Sim | Sim | Esqueleto determinístico |
| Geração de testes por IA | Sim | Sim (em todos os critérios estruturalmente válidos) | **Não** |
| Execução de testes | Sim | Sim | Sim (só testes existentes) |
| Specification Compliance (cobertura por critério) | Sim, por obrigação | Sim, por critério | Só com testes que citam o ID do critério |
| Cobertura parcial por obrigação | Sim | **Não** | Não |
| Rastreabilidade critério → teste | Sim | Sim | Só para testes com o ID no nome (0 no Invoice e no SpecDD) |
| Qualificação dos testes (escada, estabilidade) | Sim | Sim | Sim |
| Code Mutation Testing | Sim | Sim | Sim |
| Specification Mutation Testing | Sim, com IA | Sim, com IA (não depende da semântica) | **Não** (mutantes sem implementação, score N/A) |
| Change Impact Analysis | Sim | Sim | Sim |
| Quality Gate | Sim | Sim, com `dimensao_nao_avaliada` e `dimensoes.json` | Sim, **sem** declarar a dimensão semântica não avaliada (lacuna) |
| Gate por risco (P2) | Sim | Sim | Sim |
| Indicador Specification Quality | Sim | Parcial (`atencao`, `somente_estrutural`) | Parcial (`atencao`, `somente_estrutural`) |
| Demais indicadores e dashboard | Sim | Sim | Sim |
| Golden semântico e benchmark de variantes (PR #23/#24) | Sim | Não se aplica | Não se aplica |

## Resumo

- B perde **seis capacidades**, todas da família semântica: achados semânticos, bloqueio de ambiguidade, decomposição, liberação parcial, revisor e histórico de decisões. Perde também a comparação semântica com o PRD.
- B **mantém** todas as capacidades de Quality Engineering pedidas: validação estrutural, geração, execução, compliance, rastreabilidade, mutação de código e de spec, impacto, gate, indicadores e dashboard.
- C perde a geração (portanto a cobertura de projetos sem suíte rastreada) e a mutação de spec.
