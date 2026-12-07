# Comparação A × B × C

**Pendente do piloto de A e B.** Só o cenário C tem dados reais (NO-AI-RESULTS.md).

A comparação vai responder, com os dados de `agregado.json` e a adjudicação:

| Pergunta | Métrica |
| --- | --- |
| 1. Quanto do custo vem da análise semântica? | custo por etapa no A (`analysis` × `generation`) |
| 2. Quanto economizamos? | custo, chamadas, tokens e tempo de A − B |
| 3. A qualidade dos testes cai? | escada de qualificação, adjudicação "verifica o critério", testes que fixam interpretação arbitrária |
| 4. O Mutation Score cai? | score de código (e de spec na fase 3) |
| 5. A cobertura dos critérios cai? | critérios com teste e com cobertura integral |
| 6. Perdemos defeitos reais? | falhas adjudicadas como defeito real; achados do A sem equivalente no B |
| 7. O que deixa de funcionar? | CAPABILITY-MATRIX.md |
| 8. O gate continua confiável no escopo avaliado? | gate × adjudicação, falsos positivos e negativos |
| 9. Dá para tornar opcional sem quebrar a arquitetura? | DEPENDENCY-ANALYSIS.md |
| 10. O B serve como padrão? | GO-NO-GO.md |
