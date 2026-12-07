# Decisões do dashboard do SDQE

Registro das decisões arquiteturais e de escopo do dashboard. "Tony" = decisão do mantenedor;
"Autônoma" = decisão técnica reversível tomada com a autonomia da seção 11 da diretriz de
06/12/2026 20:52 UTC, que o Tony pode rever. Decisões anteriores continuam nos documentos de cada
marco (M0 a M3, `docs/dashboard/m4/m4.0/proposta.md` para D-M40-01..05).

| Id | Decisão | Origem | Justificativa |
| --- | --- | --- | --- |
| D-DASH-01 | O dashboard é uma Central de Investigação de Qualidade (Quality Investigation Hub): do indicador ao detalhe e à evidência; não confirma causa raiz sem evidência | Tony, 06/12 20:52 | Diretriz, seção 2 |
| D-DASH-02 | Princípios da diretriz entram na Constituição 1.1.0 como complementos dos Arts. V, VII, X e Arts. XII a XIV | Tony, 06/12 20:52 (CONST-003) | Diretriz, seção 3; mapa em `docs/constituicao/ADERENCIA.md` §6 |
| D-DASH-03 | O M5 prioriza geração local; CI/CD, PR e hospedagem são opcionais e futuros | Tony, 06/12 20:52 | Diretriz, seção 7.1 |
| D-DASH-04 | `sdqe painel` usa `--dados` e `--saida` (convenções de `sdqe indicadores`); saída padrão `.sdqe/painel/` | Autônoma | `.sdqe/` já guarda os artefatos locais do projeto; nenhum parâmetro novo além do necessário |
| D-DASH-05 | Sem documento, `sdqe painel` calcula os indicadores das execuções gravadas com a mesma função de `sdqe indicadores`; nunca reexecuta análise, teste, mutação ou IA | Autônoma | Diretriz 7.3 ("não execute novamente análises sem necessidade"); calcular indicadores só lê artefatos |
| D-DASH-06 | Geração integrada por opção explícita: `--painel` nos comandos do fluxo ou `"painel": {"gerar_ao_final": true}` no `sdqe.json`; padrão desligado | Autônoma | Diretriz 7.3 pede evitar mudança silenciosa no comportamento dos comandos |
| D-DASH-07 | O código de saída do comando de qualidade continua sendo o do gate; falha da geração é impressa em bloco próprio e não muda esse código. `sdqe painel` sozinho usa 0 (gerado) e 2 (não gerado) | Autônoma | Diretriz 7.4: a falha do dashboard é comunicada separadamente, sem falsificar o resultado da análise |
| D-DASH-08 | Os arquivos estáticos do painel vão empacotados no pacote Python; `dados.js` é gravado pelo Python com o mesmo escape do build do M3; o usuário não precisa de Node | Planejada no M2 (stack.md §3), confirmada aqui | Funcionamento local sem infraestrutura adicional (diretriz 7.5) |
| D-DASH-09 | `sdqe painel --json` com campos estáveis para agentes e pipelines; skill `/sdqe` e Slack MCP ficam como evolução futura, fora de M4–M6 | Tony, 06/12 20:52 (escopo); formato da saída: Autônoma | Diretriz 7.6 e seção 9 |
| D-DASH-10 | O repositório público não nomeia a empresa onde o SDQE é validado; o texto constitucional fala em "organização em que o SDQE é aplicado e validado" | Autônoma (reversível) | Diretriz, seção 12 (não expor informações internas em artefatos públicos) |
| D-DASH-11 | Tecnologias validadas com evidência: Python (pytest) e TypeScript (node:test) nas demos; Salesforce, Kotlin/Android e outras são cenários a validar, não suporte declarado | Autônoma | Diretriz, seção 6 ("não confunda independência arquitetural com suporte universal") |
| D-DASH-12 | O M4.0 não corrige o `id_inexistente` pré-existente dos itens de problema Critical do motor (id `AC-xxx` × objeto em `/semantic_problems/j`); vira pendência | Autônoma | Restrição do M4.0: não incluir correções não relacionadas; ver `docs/pendencias/id-do-problema-do-motor.md` |
