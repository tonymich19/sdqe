# Resultados do cenário B (sem análise semântica)

**Pendente.** O cenário B ainda chama a IA para gerar testes, então também espera a autorização do Tony.

O que já está verificado, sem IA paga (testes NS-01 a NS-09 com IA simulada):

- nenhuma chamada de análise, revisão ou comparação semântica é feita; só `gerar_testes:<RF>`;
- cada critério vira uma obrigação implícita, e a cobertura é medida por critério;
- `dimensoes.json` e o motivo `dimensao_nao_avaliada` registram o que não foi avaliado;
- o perfil oficial reprova; o perfil padrão não dá `aprovado` integral;
- os indicadores não marcam a qualidade semântica como adequada;
- sem a opção, o ciclo continua igual.
