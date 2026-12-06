<!--
Versão 1.0.0: texto transcrito sem alteração de conteúdo da mensagem do Tony de 05/12/2026 18:11 UTC,
aprovado em 05/12/2026 20:26 UTC sem mudanças de texto (CONST-001).
Versão 1.1.0: complementos dos Artigos V, VII e X e Artigos XII a XIV, a partir da diretriz do Tony de
06/12/2026 20:52 UTC (seção 3, "Atualização da Constituição"), que autoriza estas alterações (CONST-003).
Os trechos novos estão marcados com "(1.1.0)"; nenhum texto da 1.0.0 foi removido ou reescrito.
Só foi acrescentada formatação Markdown (títulos e listas).
Qualquer outro ajuste ao texto depende de aprovação explícita do mantenedor (Artigo XI).
Sugestões de ajuste ficam em docs/constituicao/ADERENCIA.md, nunca neste arquivo.
-->

# SDQE — Constitution

**Versão:** 1.1.0
**Data:** 06/12/2026 (1.0.0 de 05/12/2026)
**Status:** 1.0.0 aprovada pelo mantenedor em 05/12/2026 20:26 UTC (CONST-001); complementos da 1.1.0 autorizados pela diretriz do mantenedor de 06/12/2026 20:52 UTC (CONST-003). Ver `DECISOES.md`.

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

Complemento (1.1.0). Agentes de IA não podem:

- Aprovar autonomamente exceções que exigem autorização humana.
- Suprimir evidências desfavoráveis.
- Alterar arbitrariamente a severidade de problemas.
- Interpretar ausência de resposta como aprovação.
- Apresentar hipóteses como fatos confirmados.

Decisões humanas devem ser rastreáveis, justificadas quando exigido pelas regras vigentes e vinculadas ao contexto em que foram tomadas.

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

Complemento (1.1.0) — transparência epistemológica. O SDQE deve distinguir explicitamente:

- Fatos verificados.
- Inferências.
- Hipóteses.
- Dados simulados.
- Informações indisponíveis.
- Informações incompletas.
- Informações inválidas.
- Informações desatualizadas.
- Análises não aplicáveis.

Ausência de informação não equivale a zero. Ausência de evidência não equivale à comprovação de conformidade. Uma falha de teste não representa automaticamente um defeito confirmado no produto. Um mutante sobrevivente representa uma possível lacuna na capacidade de detecção dos testes, não necessariamente um defeito confirmado. Uma suíte de testes aprovada não comprova, por si só, a conformidade integral da implementação.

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

Complemento (1.1.0) — privacidade. A geração e a apresentação de evidências devem respeitar a segurança e a confidencialidade dos projetos analisados, evitando exposição desnecessária de:

- Credenciais.
- Tokens.
- Dados pessoais.
- Informações comerciais.
- Código proprietário.
- Informações sensíveis presentes em mensagens de erro.

A geração de relatórios ou de um dashboard não implica publicação ou transmissão automática de informações para serviços externos.

## Artigo XI — Evolução contínua

- Toda evolução deve respeitar esta Constituição.
- Mudanças devem possuir testes e evidências de validação proporcionais ao risco.
- Decisões arquiteturais relevantes devem ser documentadas.
- Alterações constitucionais exigem aprovação explícita do mantenedor.
- Nenhum agente pode modificar unilateralmente os princípios constitucionais.

A estabilidade, a confiabilidade e a transparência têm precedência sobre a expansão de funcionalidades.

## Artigo XII — Independência tecnológica, organizacional e de CI/CD (1.1.0)

O SDQE e seus relatórios devem ser independentes de:

- Empresa.
- Domínio de negócio.
- Linguagem de programação.
- Framework de desenvolvimento.
- Framework de testes.
- Provedor de inteligência artificial.
- Plataforma de controle de versão.
- Infraestrutura de CI/CD.

A organização em que o SDQE é aplicado e validado é um ambiente de aplicação, não uma dependência arquitetural da ferramenta. A disponibilidade de análises específicas pode depender dos adaptadores, tecnologias e artefatos suportados pelo núcleo; a ausência de suporte a determinada tecnologia deve ser comunicada explicitamente, sem geração de resultados fictícios. Independência arquitetural não equivale a suporte já comprovado: uma tecnologia só é declarada suportada com evidência.

A utilização do SDQE não exige infraestrutura de CI/CD. A ferramenta deve poder ser utilizada localmente, por desenvolvedores, QAs e agentes de IA. Integrações externas complementam suas capacidades, sem constituir dependências obrigatórias para o seu funcionamento fundamental.

## Artigo XIII — Separação de responsabilidades (1.1.0)

- O núcleo do SDQE é responsável por análises, classificações, indicadores e aplicação das regras de qualidade.
- O contrato de dados estabelece a comunicação entre o núcleo e as camadas consumidoras.
- O dashboard apresenta informações, facilita a investigação e permite consultar evidências.
- A camada de apresentação não recalcula indicadores nem altera classificações.
- O julgamento humano permanece necessário nas situações em que a evidência automatizada é insuficiente.

## Artigo XIV — Integridade e rastreabilidade dos resultados (1.1.0)

Todo indicador deve ser rastreável às informações que fundamentaram sua geração. Sempre que aplicável, deve ser possível identificar:

- Execução de origem.
- Versão da especificação.
- Artefatos utilizados.
- Critérios de aceitação relacionados.
- Testes associados.
- Evidências.
- Limitações.
- Decisões humanas.

A integridade referencial das evidências não deve ser confundida com a verificação criptográfica dos artefatos. Quando a integridade não puder ser confirmada, essa limitação deve ser apresentada ao usuário.
