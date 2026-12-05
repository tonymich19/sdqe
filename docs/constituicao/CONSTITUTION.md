<!--
Texto transcrito sem alteração de conteúdo da mensagem do Tony de 05/12/2026 18:11 UTC.
Aprovado pelo Tony em 05/12/2026 20:26 UTC sem mudanças de texto (CONST-001).
Só foi acrescentada formatação Markdown (títulos e listas).
Qualquer ajuste ao texto depende de aprovação explícita do mantenedor (Artigo XI).
Sugestões de ajuste ficam em docs/constituicao/ADERENCIA.md, nunca neste arquivo.
-->

# SDQE — Constitution

**Versão:** 1.0.0
**Data:** 05/12/2026
**Status:** Aprovada pelo mantenedor em 05/12/2026 20:26 UTC (ver `DECISOES.md`, CONST-001)

## Missão

O SDQE (Spec-Driven Quality Engineering) tem como missão estabelecer uma camada independente de engenharia de qualidade orientada por especificações, combinando inteligência artificial, verificações determinísticas, evidências executáveis e supervisão humana.

Seu objetivo é aumentar a confiança nas entregas de software, reduzir riscos e diminuir progressivamente a necessidade de validações manuais repetitivas.

## Artigo I — Independência

- O SDQE deve operar independentemente do processo de desenvolvimento.
- O agente responsável pela implementação não pode alterar unilateralmente especificações ou testes oficiais para obter aprovação.
- A qualidade não pode depender exclusivamente da avaliação do agente que produziu a implementação.

## Artigo II — Specification First

- A especificação do produto é a fonte primária do comportamento esperado.
- Os testes devem possuir rastreabilidade com requisitos e critérios de aceitação.
- O código existente não pode redefinir unilateralmente o comportamento esperado.
- Ambiguidades devem ser explicitadas, nunca silenciosamente resolvidas pela IA.

## Artigo III — Test Specification First

A construção de testes deve seguir uma especificação independente, derivada da especificação do produto.

O fluxo deve compreender:

1. Product Specification.
2. Test Specification.
3. Test Implementation.
4. Test Execution.
5. Test Qualification.

A Test Specification deve permitir revisão humana antes da implementação dos testes e servir como base comum para testes manuais e automatizados.

## Artigo IV — Estratégia de testes

O SDQE deve considerar testes funcionais e não funcionais.

Os testes funcionais devem contemplar, quando aplicável:

- Caminhos felizes.
- Caminhos alternativos.
- Cenários negativos.
- Condições de erro.
- Valores-limite.
- Regras de negócio.
- Transições de estado.

A estratégia de execução deve ser classificada independentemente do comportamento testado:

- Manual.
- Exploratório.
- Unitário.
- Componente.
- Integração.
- API.
- End-to-end.

Testes exploratórios devem considerar tanto riscos funcionais quanto não funcionais.

## Artigo V — Autoridade humana

- Nenhum agente pode fabricar ou simular uma aprovação humana.
- O responsável humano pode contestar uma decisão automatizada.
- A reclassificação de severidade deve preservar a classificação original, a justificativa, a autoria e o histórico da decisão.
- Uma exceção autorizada não equivale à comprovação de qualidade.
- Testes experimentais não podem ser promovidos automaticamente a testes oficiais.

## Artigo VI — Bloqueios proporcionais

- Severidade, testabilidade e decisão de bloqueio são dimensões distintas.
- Um Critical deve afetar os critérios efetivamente comprometidos.
- Critérios independentes devem continuar sendo avaliados.
- O SDQE não deve impedir o desenvolvimento pelo SDD.
- Divergências relevantes devem ser encaminhadas para decisão humana.
- Cobertura parcial nunca deve ser apresentada como cobertura integral.

## Artigo VII — Evidências acima de opiniões

- Toda declaração de qualidade deve possuir evidência correspondente.
- A ausência de evidência não representa aprovação.
- Testes não executados não podem ser reportados como bem-sucedidos.
- Resultados simulados devem ser explicitamente identificados.
- Falhas críticas não podem ser mascaradas por indicadores agregados.
- Resultados indeterminados devem permanecer distintos de sucessos e falhas.

## Artigo VIII — Qualificação dos testes

A aprovação de um teste não depende exclusivamente de sua execução bem-sucedida.

O SDQE deve avaliar, quando aplicável:

- Capacidade de detectar defeitos.
- Mutation Testing.
- Specification Mutation Testing.
- Qualidade das asserções.
- Rastreabilidade.
- Independência da implementação.
- Reprodutibilidade.

## Artigo IX — Qualidade baseada em risco

O SDQE deve orientar a distribuição do esforço de qualidade conforme o risco e as evidências disponíveis.

A validação manual poderá ser reduzida quando existirem evidências suficientes, políticas autorizadas e mecanismos confiáveis de verificação.

A autonomia deve ser conquistada por evidências, não presumida.

## Artigo X — Segurança e isolamento

- Isolamento estrito por padrão.
- Nenhum acesso externo não autorizado.
- Autenticação do Claude CLI conforme a estratégia OAuth aprovada.
- Telemetria desabilitada por padrão.
- Proteção de informações corporativas.
- Registro auditável das execuções e dos modelos utilizados.

## Artigo XI — Evolução contínua

- Toda evolução deve respeitar esta Constituição.
- Mudanças devem possuir testes e evidências de validação proporcionais ao risco.
- Decisões arquiteturais relevantes devem ser documentadas.
- Alterações constitucionais exigem aprovação explícita do mantenedor.
- Nenhum agente pode modificar unilateralmente os princípios constitucionais.

A estabilidade, a confiabilidade e a transparência têm precedência sobre a expansão de funcionalidades.
