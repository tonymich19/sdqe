# Guia do dashboard do SDQE

Para quem vai abrir o dashboard pela primeira vez. Como gerar está em `docs/guia.md`, seção
"Dashboard local (`sdqe painel`)". Resumo: `sdqe ciclo --sem-ia --painel` (ou `sdqe painel` depois
de qualquer comando do fluxo) e abrir o `index.html` impresso no terminal. Funciona por `file://`,
sem servidor e sem internet.

## Como ler qualquer tela

- **Nada é calculado no navegador.** Cada número, estado e texto de dado vem do documento de
  `sdqe indicadores` (`indicators.v1.json`). O dashboard não refaz fórmula nem regra do Quality Gate.
- **Ausente não é zero.** "N/A" com motivo, "não disponibilizado pela fonte" e "lista vazia na
  fonte" são situações diferentes, e cada uma aparece com o seu texto. Um indicador sem medida nunca
  aparece como 0.
- **Confirmado, inferido e em investigação ficam separados.** Uma origem de falha só é
  "confirmada" quando uma revisão humana foi usada no estado; o resto é marcado como inferido.
  Um mutante sobrevivente aparece como "Possível lacuna nos testes — requer investigação".
- **Integridade.** Quando um artefato citado pelo documento não confere, aparece o aviso
  "Integridade da evidência não confirmada" no card, no relatório e no Quality Gate.
- **Atualidade.** Indicadores calculados com spec, código ou configuração que mudaram depois da
  execução aparecem como desatualizados.
- **Filtros ficam no endereço** (depois do `#`). Copiar o endereço guarda a tela e os filtros.
  Um filtro desconhecido é ignorado e listado na barra de filtros.
- **Painel lateral.** O botão de detalhe em cada linha abre o item com os seus campos e evidências
  (artefato e ponteiro dentro do documento). Esc ou clique fora fecha e devolve o foco.
- Tema claro e escuro pelo botão do cabeçalho; o conteúdo é o mesmo.

## Telas

| Tela | Endereço | Para que serve |
|---|---|---|
| Overview | `#/` | Quality Gate em destaque, pontos de atenção, cards dos indicadores (com gráfico e motivo quando N/A), situação dos dados (documento, contrato, integridade, atualidade) e seis atalhos para os relatórios |
| Quality Report | `#/qualidade` | Três indicadores: Specification Quality (alertas da análise, por severidade, código e canal), Specification Compliance (estado de cada critério) e Code Mutation (mutantes por estado e operador). Filtros: indicador, severidade, código, canal, estado, operador, busca e ordem |
| Traceability Matrix | `#/rastreabilidade` | Requisito → critério → testes, com o estado de cobertura de cada critério e a conformidade ao lado (teste associado não comprova conformidade). Filtros: estado de cobertura, requisito, relação e busca |
| Test Execution | `#/execucao` | Cada teste com resultado, duração, mensagem, critérios e origem da falha (confirmada ou inferida), além do histórico de testes críticos. Filtros: resultado, critério, origem da falha e busca |
| Specification Mutation | `#/mutacao-spec` | Mutantes da especificação por estado, operador, requisito e critério, com a diferença entre mutação de código e de especificação. Filtros: estado, operador, requisito, critério e busca |
| Change Impact | `#/impacto` | O que mudou entre as versões comparadas: requisitos e critérios afetados (texto anterior e atual), testes potencialmente impactados (associação inferida), critérios a revalidar e regras alteradas. Filtros: mudança, requisito e busca |
| Quality Gate | `#/quality-gate` | A decisão gravada pelo núcleo (status, perfil, código de saída), como o núcleo decide, os motivos com evidência, exceções humanas, gate por risco, críticos sem resolução, completude e histórico das execuções. Filtros: motivo e busca |

## Quando algo não aparece

| O que você vê | O que significa |
|---|---|
| "Quality Gate: não disponível no documento" | o fluxo não chegou ao gate (por exemplo, só `sdqe analisar` rodou) |
| Status "incompleto" | alguma etapa não terminou (tempo esgotado, testes ausentes); a decisão não é aprovação |
| Relatório diz que o contrato não traz o bloco | documento 1.0; gere de novo com a versão atual do SDQE para ter o detalhe 1.1 |
| "Dashboard não gerado" no terminal | o documento não passou na validação (schema, regras ou integridade); o dashboard anterior fica intacto |

"Dashboard gerado" não é aprovação: o status do Quality Gate vem na linha seguinte do terminal,
copiado do documento.

## Antes de compartilhar

O dashboard carrega o documento inteiro: textos da especificação, mensagens de erro dos testes,
trechos de código dos mutantes e registros humanos (autor, data, justificativa). Ele só é gravado no
disco local; nada é enviado. Revise o conteúdo antes de mandar a pasta a alguém.

## Limitações conhecidas

- Testado em Chromium, Firefox e WebKit pelo CI (evidência em
  `docs/dashboard/m6/evidencias/navegadores.md`); o roteiro completo de telas roda só no Chromium, e
  Firefox e WebKit rodam o roteiro `@compat` e a medição de volume.
- Com documento grande (2.000 critérios, 5.000 testes, 3.000 mutantes), abrir um relatório leva de
  0,5 s a 4 s, conforme o navegador e o tamanho da lista (`docs/dashboard/m6/evidencias/volume.md`).
- A tendência entre execuções não é um gráfico: o documento é uma fotografia; o histórico aparece
  como lista no Test Execution e no Quality Gate.
- Suporte a outras tecnologias (Salesforce, Kotlin/Android, JS web) não foi validado com projeto
  real.
