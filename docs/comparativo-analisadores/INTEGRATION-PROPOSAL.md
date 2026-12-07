# INTEGRATION-PROPOSAL — Fases 6 e 7

Estado (07/12/2026): **sem proposta.** Pela regra do pedido, a seleção de capacidades depende
de resultados experimentais, que ainda não existem. As hipóteses a testar estão em
CAPABILITY-MATRIX.md ("Candidatos a investigar").

Restrições já fixadas para qualquer proposta futura:

- A IA propõe e o motor determinístico decide; nenhuma técnica externa decide sozinha.
- Toda técnica entra atrás de uma chave de configuração desligada por padrão, para permitir a
  ablação (ABLATION-RESULTS.md) e não mudar a versão do hackathon.
- Contratos públicos (`analysis.json`, `run.v1`, `indicators.v1`) só mudam com versão nova e
  migração aprovada; compatibilidade com Quality Gate e dashboard verificada pelas suítes.
- Classificação de cada oportunidade: reutilização direta, adaptação, integração por adaptador,
  inspiração metodológica ou rejeitada, com evidência e licença (LICENSE-REVIEW.md).
