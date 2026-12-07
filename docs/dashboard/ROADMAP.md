# Dashboard do SDQE — roadmap M0–M6 (Quality Investigation Hub)

**Atualizado em:** 06/12/2026, a partir da diretriz do Tony de 06/12/2026 20:52 UTC ("SDQE —
Alinhamento da Constituição, especificações e roadmap do Dashboard"). Decisões em
[DECISOES.md](DECISOES.md); princípios na Constituição 1.1.0 (`docs/constituicao/CONSTITUTION.md`,
Artigos V, VII, X e XII a XIV).

## 1. Posicionamento

O dashboard não é só uma tela de métricas: é uma **Central de Investigação de Qualidade (Quality
Investigation Hub)**. Ele leva de um indicador consolidado até os detalhes e as evidências que o
sustentam, para que a pessoa consiga:

- identificar problemas na especificação e investigar ambiguidades, contradições e lacunas;
- entender quais requisitos não têm cobertura adequada;
- investigar falhas de execução e possíveis fragilidades dos testes;
- investigar divergências entre especificação e implementação;
- analisar o impacto de mudanças na especificação;
- entender por que o Quality Gate aprovou, reprovou ou ficou incompleto;
- consultar evidências e decisões humanas.

O dashboard não confirma causa raiz quando as evidências não permitem: inferência aparece como
inferência, e a decisão continua com o núcleo e com as pessoas (Artigos V, VII e XIII).

## 2. Estado real dos marcos

| Marco | Escopo | Estado em 06/12/2026 |
| --- | --- | --- |
| M0 | Indicadores (o que medir e com que evidência) | Aprovado em 04/12 |
| M1 | Contrato `indicators.v1` e `sdqe indicadores` | Implementado e mergeado (PR #4) |
| M2 | Design System (AdminLTE 4 + tema SDQE) | Aprovado e mergeado (PR #6) |
| M3 | Overview em TypeScript, offline em `file://` | Aprovado e mergeado (PR #9) |
| M4.0 | Enriquecimento do contrato (`indicators` 1.1) | Implementado (núcleo, schema, painel 1.0/1.1, volume, riscos, tabela campo → fonte) e **aprovado pelo Tony em 06/12 21:15 UTC**. Na branch `claude/project-thread-4kxgn7` (PR #22, rascunho); entra na main só depois do congelamento. Glossário aguarda revisão |
| M4.1 | Quality Report | Proposta v2 sobre o 1.1 (RF-000..009, CA-001..080) aprovada em 06/12 21:50 UTC; implementada no PR #22 (`#/qualidade`, painel lateral, catálogo), entrega em [m4/m4.1/entrega.md](m4/m4.1/entrega.md). Aprovado pelo Tony em 06/12 22:37 UTC; pendências de validação PV-01..05 no plano do M6 |
| M4.2 | Traceability Matrix | Spec (RF-000..008, CA-001..047), implementação e validação no PR #22 (`#/rastreabilidade`), entrega em [m4/m4.2/entrega.md](m4/m4.2/entrega.md). Segue sem aprovação intermediária (autorização de 06/12 22:37 UTC); revisão do Tony na entrega final |
| M4.3 | Test Execution Report | Spec (RF-000..007, CA-001..045), implementação e validação no PR #22 (`#/execucao`), entrega em [m4/m4.3/entrega.md](m4/m4.3/entrega.md). Segue sem aprovação intermediária; revisão do Tony na entrega final |
| M4.4 | Specification Mutation Report | Spec (RF-000..007, CA-001..041), implementação e validação no PR #22 (`#/mutacao-spec`, corrige o achado `NaoMedido` do M3), entrega em [m4/m4.4/entrega.md](m4/m4.4/entrega.md) |
| M4.5 | Change Impact Report | Spec (RF-000..007, CA-001..031), implementação e validação no PR #22 (`#/impacto`), entrega em [m4/m4.5/entrega.md](m4/m4.5/entrega.md) |
| M4.6 | Quality Gate Report | Spec (RF-000..007, CA-001..038), implementação e validação no PR #22 (`#/quality-gate`; a página provisória do M3 saiu), entrega em [m4/m4.6/entrega.md](m4/m4.6/entrega.md) |
| M5 | Geração local e integrada (`sdqe painel`) | Spec v2 (RF-001..009, CA-001..029), implementação e validação no PR #22 (`sdqe painel`, `--painel`, estáticos no pacote Python), entrega em [m5/entrega.md](m5/entrega.md) |
| M6 | Validação e entrega final | Plano em [m6/plano-validacao.md](m6/plano-validacao.md); validação feita no PR #22, entrega em [m6/entrega.md](m6/entrega.md) e guia em [guia-do-dashboard.md](guia-do-dashboard.md). PV-01..04 feitas (Critical da revisão com IA corrigidos nas specs); PV-05 (revisão do glossário) depende do Tony |

Um marco só é concluído com implementação, testes, evidências e aprovação do Tony; spec escrita ou
aprovada não conclui marco. Desde 06/12 22:37 UTC o Tony autorizou seguir M4.2 → M6 sem aprovações
intermediárias para decisões técnicas reversíveis: cada marco é documentado e validado antes do
seguinte, e a aprovação dele vem na entrega.

## 3. M4 — sete etapas

### M4.0 — Enriquecimento do contrato

O contrato fornece o que os seis relatórios precisam, copiado dos artefatos originais, com a fonte
de cada campo (nunca pela posição da primeira evidência), sem inventar ausentes, sem mudar
fórmulas, classificações nem o Quality Gate. O painel lê 1.0 e 1.1; leitores antigos rejeitam 1.1
(documentado em `docs/compatibilidade.md`). Ausente, inválido e não aplicável continuam distintos;
registros humanos válidos, inválidos e desatualizados ficam separados; a origem das execuções e das
versões é preservada; volume (20 MB) e exposição de dados sensíveis são avaliados. Spec:
[m4/m4.0/requisitos.md](m4/m4.0/requisitos.md); matriz das informações dos relatórios M4.1–M4.6:
[m4/m4.0/proposta.md](m4/m4.0/proposta.md). Nada de solução paliativa no frontend para dado que o
núcleo deveria fornecer.

### M4.1 — Quality Report (`#/qualidade`)

Três dimensões:

- **Specification Quality:** qualidade estrutural e semântica, Validation Readiness, alertas
  Critical, Warning e Info, critérios bloqueados, ambiguidades e inconsistências, localização,
  evidências e sugestões de correção quando existirem.
- **Specification Compliance:** conformidade comprovada, indícios, parcial, não conformidade
  confirmada, falhas em investigação, não verificados, evidências e limitações, histórico de
  Critical e resoluções.
- **Code Mutation:** Mutation Score, proporções classificada e pontuável, mortos e sobreviventes,
  equivalentes, inválidos, indeterminados e não medidos, operadores, localização, código original
  e mutado quando disponíveis e seguros para apresentar, testes que detectaram, evidências.
  Sobrevivente nunca é chamado de bug.

### M4.2 — Traceability Matrix (`#/rastreabilidade`)

Relação entre requisitos, critérios, testes automatizados e manuais, resultados, evidências e
exceções humanas. Mostra critérios sem teste, parcialmente cobertos e bloqueados, testes sem
critério, relações inferidas × confirmadas e as limitações da cobertura. Teste associado não é
comprovação de conformidade.

### M4.3 — Test Execution Report (`#/execucao`)

Aprovados, reprovados e não executados; arquivo e id do teste, duração, mensagem de erro,
critérios, evidências, origem provável ou confirmada da falha, revisões humanas e qualidade dos
testes (qualificar). Separa falha de produto, de teste e de ambiente só quando a classificação tem
evidência; causa inferida nunca aparece como confirmada.

### M4.4 — Specification Mutation Report (`#/mutacao-spec`)

Specification Mutation Score, operadores, requisitos e critérios afetados, alteração introduzida,
detectados, sobreviventes, estados adicionais do contrato (Indeterminado, Não medido), evidências e
limitações, com a diferença entre mutação de código e de especificação explicada. Corrige o achado
do M3: a rota aceita `NaoMedido`, mas o estado real é `Não medido`.

### M4.5 — Change Impact Report (`#/impacto`)

Requisitos adicionados, removidos ou alterados, critérios afetados, testes associados e
potencialmente impactados, necessidade de revalidação, evidências e limitações. Relação inferida
não aparece como dependência comprovada.

### M4.6 — Quality Gate Report (`#/quality-gate`)

Resultado e perfil do gate, regras aplicadas, riscos, obrigações bloqueadas, motivos, alertas
relevantes, exceções, decisões humanas com justificativa e validade, evidências e limitações. O
painel explica a decisão do núcleo; não cria um segundo mecanismo de decisão.

### Requisitos transversais (todos os relatórios)

Navegação a partir do Overview; filtros contextualizados; pesquisa e ordenação quando fizerem
sentido; acesso às evidências; consistência visual (Design System do M2, componentes do M3);
acessibilidade (axe-core, WCAG 2.1 A e AA); tema claro e escuro; offline e sem servidor
(`file://`); proteção contra XSS (texto sempre como texto, CSP); classificações recebidas
preservadas; simulado sempre identificado; incompleto e desatualizado identificados; regras de
segurança existentes preservadas; sem regressão do M0 ao M3 (regressão visual do Overview).

### Generalização

O nível de detalhe depende dos artefatos disponíveis. Cenários de referência: projeto Salesforce,
web em JavaScript/TypeScript, API em Python, Android em Kotlin, só especificação, especificação e
código sem testes, testes manuais e automatizados, sem mutação, sem CI/CD. Análise indisponível
aparece como indisponível, com o motivo quando conhecido; nenhum projeto precisa ter todos os tipos
de evidência para gerar o dashboard. Validado com evidência até hoje: Python (pytest) e TypeScript
(node:test), nas demos do repositório. As demais tecnologias são cenários a validar, não suporte
declarado.

## 4. M5 — geração local e integrada

Não há pipeline de CI/CD em que se possa depender, então o M5 prioriza o fluxo da própria
ferramenta. O dashboard não depende de GitHub Actions, Azure DevOps, Jenkins, GitLab CI, Pull
Requests, servidores ou hospedagem. Publicação em PR não é requisito.

- `sdqe painel` gera o dashboard a partir do documento de indicadores e dos artefatos existentes.
- O fluxo do SDQE pode gerar o dashboard ao final de uma execução, por opção explícita
  (`--painel` ou configuração no `sdqe.json`), sem mudar o comportamento atual de quem não pede.
- A geração reutiliza a mesma implementação do comando e não refaz análises.
- Execuções reprovadas e incompletas também geram relatório quando há dados válidos; o gate e o
  código de saída da execução de qualidade não mudam; falha na geração é comunicada à parte.
- O resultado é estático e portátil: abre sem internet, servidor ou serviço externo.
- A integração serve a pessoas e a agentes (preparação para a skill futura); CI/CD continua
  possível como fluxo complementar, com o mesmo motor e o mesmo dashboard.

Spec e critérios: [m5/requisitos.md](m5/requisitos.md).

## 5. M6 — validação e entrega final

Validação funcional (Overview, seis relatórios, navegação, filtros, pesquisa, evidências, geração
pelo CLI e integrada), dos dados, técnica, em projetos distintos (reais × sintéticos declarados) e
documentação de entrega. Plano: [m6/plano-validacao.md](m6/plano-validacao.md).

## 6. Dependências e ordem

1. **M4.0** (contrato 1.1) — pré-requisito de todos os relatórios; termina com painel lendo 1.0 e
   1.1, volume, riscos de exposição e aprovação final do Tony.
2. **M4.1** — primeiro relatório; acrescenta ao catálogo do Design System o grupo "Tabelas, filtros
   e painel lateral" (D-04) e fixa os componentes reaproveitados pelos demais.
3. **M4.2, M4.3, M4.4, M4.5, M4.6** — cada um com spec, proposta visual e plano de testes antes da
   implementação; dependem do M4.0 e dos componentes do M4.1. M4.5 depende do `change_impact` e
   M4.6 do `gate_context` do M4.0.
4. **M5** — depende do painel completo o bastante para ser empacotado (pode começar pelo Overview e
   pelos relatórios prontos; cada relatório novo entra sem mudar o comando).
5. **M6** — depende de M4 e M5.

A main fica congelada até o fim do hackathon (`docs/hackathon/CONGELAMENTO.md`): todo o trabalho
segue em branch e PR em rascunho, sem merge, tag ou release sem ordem do Tony.

## 7. Evoluções futuras (fora do escopo obrigatório de M4, M5 e M6)

- **Skill de orquestração do SDQE** (por exemplo `/sdqe pagamento.md`): interface que aciona o
  SDQE e devolve um resumo no terminal e o caminho do relatório. O SDQE continua sendo o motor. O
  M5 evita decisões que dificultem essa integração (saída legível por máquina, códigos de saída
  estáveis, caminho do relatório impresso), mas não implementa a skill.
- **Slack MCP com humano no circuito:** mediante integração autorizada, identificar o QA do
  projeto, enviar propostas de cenários de teste, pedir revisão de questões críticas, receber
  aprovações, contestações e pedidos de ajuste, registrar decisões e justificativas vinculadas à
  versão da especificação e retomar o fluxo. Não existe integração Slack implementada, e o SDQE não
  passa a depender de provedor MCP. Pode ser explorado no hackathon como protótipo, sem entrar na
  main. Qualquer decisão recebida por esse canal continua sujeita às regras do Human Override
  (registro, justificativa, origem não autenticada).

## 8. Metodologia

SDD, TDD, revisão das specs pelo próprio SDQE (estrutural sempre; semântica com IA real quando
houver execução autorizada), rastreabilidade requisito ↔ teste, validação dos critérios, revisão
técnica, regressão, evidências verificáveis e registro de decisões. Alertas da IA são investigados:
problema real vira ajuste da spec; falso positivo é registrado como limitação do SDQE, sem criar
requisito artificial e sem mudar o motor para aprovar a spec.
