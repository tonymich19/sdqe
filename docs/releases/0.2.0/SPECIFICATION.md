# SDQE 0.2.0 — Especificação funcional e técnica

Estado: **proposta (M1)**, com as decisões HD-01..HD-06 aprovadas pelo Tony em 04/12/2026 22:52 UTC (HUM-010..015). Os itens que
dependem de decisão estão marcados com a decisão. Critérios verificáveis em
`ACCEPTANCE_CRITERIA.md`; origem de cada requisito em `TRACEABILITY.csv`.

Convenções: "obrigação" é a unidade de comportamento verificável extraída de um critério (CA).
"Fonte" é qualquer documento lido pela análise. "Decisão" é o que o pipeline pode fazer com a
obrigação. Nada aqui define valor de negócio de nenhum projeto analisado.

---

## REQ-01 — Regressões históricas preservadas

Todo comportamento corrigido de 0.1.0 a 0.1.3 (HIST-001..030, D-01..D-22, P-01..P-15) continua
valendo. Cada item tem um teste automatizado ou, quando o teste exigiria conta, sistema
operacional ou política real que o ambiente não tem, uma validação real registrada em
`evidence/`. Nenhum item sai da matriz por já estar resolvido.

## REQ-02 — Contexto persistente e matriz de rastreabilidade íntegra

Os arquivos de `docs/releases/0.2.0/` são a memória da iniciativa. `TRACEABILITY.csv` liga cada
achado a requisito, critério de aceitação, teste, implementação e evidência. O verificador
`scripts/verificar_rastreabilidade.py` detecta: IDs duplicados, achado sem disposição,
requisito sem critério, critério sem teste, item verificado sem evidência, referência
inexistente (requisito, critério, teste, arquivo de evidência, achado relacionado, decisão),
pendência impeditiva omitida do `RELEASE_GATE.md` e aprovação humana sem registro em
`DECISIONS.md`. Modo padrão (CI): testes planejados e estados intermediários são aceitos e
listados. Modo `--estrito` (release gate): teste planejado, pendência impeditiva aberta e
estado não final reprovam.

## REQ-03 — Classificação documental (SEM-008)

1. Tipos: `functional_spec`, `prd`, `user_story`, `api_spec`, `gherkin`, `manual_test_case`,
   `test_plan`, `process_checklist`, `support_report`, `hybrid`, `unknown`.
2. O tipo vem, em ordem: (a) do que a pessoa declarou (`sdqe.json` → `sources[].type` ou
   `--tipo`); (b) de uma sugestão determinística por marcadores estruturais (cabeçalhos RF/CA,
   `Feature:`/`Scenario:`, tabela passo/resultado, caixas `- [ ]`, `openapi:`...). A sugestão
   registra os marcadores encontrados. A IA não classifica sozinha.
3. A pessoa corrige a sugestão declarando o tipo; o relatório guarda sugerido × declarado.
4. Cada tipo tem um perfil de análise: quais verificações se aplicam. `process_checklist` e
   `test_plan` não recebem as verificações de comportamento funcional (resultado ausente, termo
   sem definição por item); recebem só verificações estruturais do próprio tipo.
5. `unknown` e tipos sem perfil de testes (`support_report`) nunca produzem decisão `liberado`
   nem cobertura; o relatório diz "fora do escopo de geração".
6. `hybrid`: as seções são classificadas uma a uma; as funcionais seguem o perfil funcional.

## REQ-04 — Normalização sem perda e rastreabilidade textual (SEM-016, SEM-017)

1. O formato RF/CA atual continua sendo lido exatamente como na 0.1.3 (mesmo `SpecDocument`,
   mesmos IDs e linhas).
2. A normalização produz elementos (`definition`, `precondition`, `background`, `step`,
   `table`, `expected_result`, `exception`, `dependency`, `acceptance_criterion`,
   `applicability`) com `source_id`, linhas inicial e final e o texto original literal.
3. Gherkin: `Background` fica ligado a cada cenário; `Scenario Outline` mantém a tabela
   `Examples` inteira; `Given/When/Then/And/But` mantêm a ordem.
4. Prosa isolada não vira critério. Só viram critérios os elementos com marcação explícita do
   tipo (CA-xxx, `Then`, coluna de resultado esperado, item de critério da user story).
5. Sinais de perda na conversão (referência a passo, definição, tabela ou background ausente;
   tabela sem linhas; `Then` sem `When`; texto de critério que cita "acima"/"tabela" sem
   elemento correspondente) geram o achado `conversao_suspeita`, contado separado dos
   problemas da spec, e pedem revisão. O SDQE não reconstrói o que foi perdido.

## REQ-05 — Registro de fontes e análise cruzada (SEM-007, SEM-012) — aprovado em HUM-012

1. `sdqe.json` ganha `sources[]`: `id`, `path`, `type` (REQ-03 ou `glossary`, `app_context`,
   `api_contract`, `business_decisions`, `implementation`), `purpose` e `authority`:
   - `define_comportamento`: só a especificação aprovada (uma por análise);
   - `esclarece` (definições, precondições e observabilidade): glossário, contexto, contrato de
     API, decisões aprovadas, PRD — **somente se a pessoa declarou essa autoridade** (HD-03);
   - `contexto`: lido para detectar conflito, sem resolver ambiguidade (padrão para
     documentos de projeto, como decidido em 04/12 14:37);
   - `localizacao`: implementação; ajuda a achar interface e mecanismo de teste, nunca
     resultado esperado.
2. Cada fonte é registrada com SHA-256; o manifest guarda o registro. Fonte fora da raiz do
   projeto, URL ou link simbólico é recusada (nenhuma busca externa).
3. Toda resolução por fonte complementar cita o trecho literal, que o SDQE confere no arquivo
   da fonte; sem conferência, a resolução é descartada e a obrigação fica `pendente_revisao`.
4. Conflito entre fontes vira o achado `conflito_entre_fontes` (com os dois trechos). Fonte
   auxiliar nunca sobrescreve a spec: a obrigação fica `pendente_revisao` (ou `bloqueado`, se o
   conflito for com a própria spec aprovada — política de contradição de 14:03).
5. O PRD continua funcionando como hoje (`prd` no `sdqe.json`), registrado como fonte.

## REQ-06 — Decomposição em obrigações (SEM-002, SEM-017)

1. A IA propõe, por critério, obrigações com: `id`, `criterion_id`, `excerpt` (literal do
   critério), `precondition`, `action`, `expected_result`, `observation` (estratégias
   possíveis), `depends_on` (`obrigatoria` | `informativa`), `constraints`, `missing_info`,
   `evidence` (trechos de fontes), `applicability`, `testability`.
2. O ID é estável: `OB-<CA>-<hash curto do trecho normalizado>`; o mesmo texto dá o mesmo ID.
3. O Python confere cada `excerpt` no critério e cada `evidence` na fonte citada. Sem
   conferência, a obrigação é descartada com aviso e o critério fica `pendente_revisao`.
4. Inseparáveis: a IA pode declarar `inseparavel` (o critério é uma obrigação só). Condições
   conjuntas (E), alternativas (OU), exceções ("exceto", "unless"), negações, quantificadores
   ("todos", "pelo menos um", "nenhum"), limites e relações temporais ficam dentro da mesma
   obrigação; o Python confere que os marcadores do critério aparecem nos trechos (REQ-06.5).
5. Cobertura material: cada oração do critério com verbo de obrigação (deve, não deve, must,
   should, shall, não pode, é exibido/rejeitado…) está em alguma obrigação ou em
   `nao_resolvido`. Parte material sem dono → critério `pendente_revisao`.
6. Critério sem decomposição válida continua tratado como na 0.1.3 (uma obrigação implícita =
   o critério inteiro). Nenhuma análise fica pior por falta de decomposição.

## REQ-07 — Dimensões independentes (SEM-001, SEM-013, SEM-018) — aprovado em HUM-010

Cada obrigação e cada critério recebem quatro campos separados:

| Dimensão | Valores |
| --- | --- |
| `severity` (do achado mais grave) | `Critical`, `Warning`, `Info` |
| `testability` | `total`, `parcial`, `impossivel`, `indeterminada`, `nao_aplicavel` |
| `decision` | `liberado`, `liberado_parcialmente`, `bloqueado`, `pendente_revisao`, `nao_aplicavel` |
| `feasibility` | `viavel`, `manual`, `automatizavel`, `dependente_de_infraestrutura`, `dependente_de_dados`, `inviavel`, `nao_determinada` |

Regras (determinísticas, `decision_rules_version` registrada):

1. A severidade descreve o impacto; não decide sozinha. Um Critical bloqueia **as obrigações
   que ele atinge**. O critério fica `liberado_parcialmente` se há obrigação liberada e outra
   bloqueada, `bloqueado` se nenhuma está liberada.
2. Termo sem definição que atinge a ação ou a precondição comum a todas as obrigações (ex.:
   "cancelar" indefinido) atinge todas: o critério fica `bloqueado` (contraexemplo do §13).
3. Resultado subjetivo sem definição verificável continua Critical e a IA continua proibida de
   inventar exemplos (política de 14:03); o que muda é o escopo do bloqueio (HD-01).
4. Viabilidade não muda testabilidade: precondição difícil de montar, ambiente indisponível ou
   ausência de implementação vão para `feasibility`, nunca para "termo sem definição".
5. Spec funcional não precisa de detalhe de implementação (rota, seletor, nome de tabela) para
   ser testável. A falta dele vai para `feasibility`/observação, não para Critical.

## REQ-08 — Motor determinístico de testabilidade

O Python valida a avaliação da IA e nunca finge provar a interpretação:

1. referências (critério, obrigação, fonte, linha) existem e os trechos conferem;
2. cada obrigação pertence ao critério citado;
3. `expected_result` aparece nas fontes autorizadas (valores numéricos, textos entre aspas,
   códigos e nomes de estado precisam estar literalmente na spec ou numa fonte `esclarece`);
   senão é **resultado inventado** → obrigação `pendente_revisao` e erro visível;
4. informação ausente declarada → testabilidade no máximo `parcial`;
5. dependências obrigatórias existem e não formam ciclo;
6. contradição conferida bloqueia as obrigações dos dois critérios;
7. classificação incoerente (ex.: `total` com `missing_info`, `liberado` com obrigação
   bloqueada) é trocada pela mais conservadora, com registro;
8. o que não puder ser validado vira `pendente_revisao`, nunca `liberado`.

## REQ-09 — Quality Gate por obrigação e dependências (SEM-005, SEM-011)

1. A geração recebe só obrigações `liberado`. O critério `liberado_parcialmente` recebe testes
   só das obrigações liberadas.
2. Dependência `obrigatoria` bloqueada ou pendente bloqueia a obrigação dependente
   (`bloqueado_por_dependencia`, com o ID). Dependência `informativa` não propaga.
   Refinado em 05/12/2026 pela RC-06 (REQ-22.6): referências escritas no texto também contam;
   alvo liberado só em parte deixa o dependente pendente em vez de bloqueado.
3. As mensagens do console dizem a situação real: com nenhum critério liberado, "Nenhum
   critério liberado"; "os demais seguem" só aparece quando algum segue.
4. Critério parcial nunca conta como integralmente coberto; o gate oficial exige cobertura
   integral e oficial das obrigações aplicáveis.
5. Testes aprovados não autorizam release; o gate não tem estado "release autorizado".
6. Na dúvida (validação insuficiente, divergência), vale a decisão mais conservadora.

## REQ-10 — Revisão independente de decisões sensíveis (SEM-009, SEM-015) — aprovado em HUM-013

1. Seleção determinística: bloqueio total, liberação parcial, contradição, dependência
   obrigatória, resultado esperado mal fundamentado e critérios marcados instáveis no
   histórico (`historico-decisoes.jsonl`).
2. O revisor roda em outra sessão isolada (mesmo perfil de isolamento), recebe critério e
   fontes, **não** recebe a decisão inicial, e devolve a mesma estrutura de REQ-06/07.
3. Comparação determinística por obrigação. Divergência material (decisão ou testabilidade
   diferente, obrigação a mais ou a menos com parte material): as duas avaliações ficam no
   relatório com o motivo; obrigações que as duas consideram independentes e liberadas seguem;
   o resto fica `pendente_revisao` para pessoa. Nada é oficializado por concordância.
4. No máximo uma revisão por decisão sensível e um teto por execução
   (`llm.revisao.max_chamadas`, padrão 20, HUM-013); sem laço entre agentes. Custo,
   tokens, latência e resultado de cada revisão no manifest.

## REQ-11 — Deduplicação por causa raiz (SEM-003)

1. Achados com a mesma causa (mesma obrigação ou mesma informação ausente apontada pela mesma
   fonte) formam um grupo; o grupo guarda categoria, severidade, critérios, obrigações,
   evidências, termos e perguntas de todos os membros.
2. Mesma categoria ou palavras parecidas em obrigações diferentes **não** bastam para fundir.
3. O relatório separa: alertas brutos, causas únicas, critérios afetados, obrigações
   bloqueadas. A deduplicação não muda nenhuma decisão.

## REQ-12 — Perguntas de esclarecimento específicas (SEM-004, SEM-006)

1. Cada pergunta tem: `missing` (o que está indefinido), `why` (por que impede a validação),
   `obligations` afetadas, `decision_needed` e `source` (fonte e linha que originou a dúvida).
2. Pergunta não traz valor sugerido como regra; exemplos, se houver, vêm marcados como
   hipótese.
3. Lacunas que uma resposta resolve viram uma pergunta só, com todas as obrigações.
4. A resposta humana vira decisão versionada (mesmo vínculo de `docs/fluxo.md`: ID, regra e
   versão da pergunta); mudou a pergunta, a decisão não vale.
5. Sinal de rejeição (SEM-006): se a obrigação já tem um resultado observável escrito (estado,
   botão desabilitado, ausência de persistência, evento, log, estado do recurso, mensagem,
   código HTTP), não se pede outro sinal. Sem nenhum sinal observável, continua o achado.

## REQ-13 — Cobertura por obrigação (SEM-002, HIST-004/011/025/026/030)

1. Duas dimensões independentes:
   - extensão: `nao_medida`, `sem_cobertura`, `parcial`, `integral`;
   - maturidade da evidência: `experimental`, `qualificada`, `aprovada_humano`, `oficial`.
2. Por critério: `integral` só se **todas** as obrigações aplicáveis estão verificadas por
   asserção; obrigação bloqueada, pendente ou não testada mantém o critério `parcial` (ou
   `sem_cobertura`). Obrigações bloqueadas ficam no denominador.
3. O exemplo do §18 (3 obrigações, 2 verificadas, 1 bloqueada) dá: 2 verificadas, 1 bloqueada,
   critério parcial, não integralmente validado.
4. A contagem de testes aprovados não é medida de cobertura semântica.
5. `coverage.json` continua com os campos atuais; os novos são aditivos.

## REQ-14 — Critérios não aplicáveis (SEM-010)

1. Só a spec marca não aplicabilidade, de forma explícita e com motivo (sintaxe proposta:
   `- CA-007 [não aplicável: motivo]` ou `[cancelado: motivo]`).
2. Critério marcado sai do denominador, aparece listado com o motivo e o hash do texto.
3. Marcação sem motivo é Warning estrutural e o critério continua no denominador.
4. Nem a IA nem o Python inferem não aplicabilidade.

## REQ-15 — Processos assíncronos (SEM-014)

Para obrigação com processo agendado, integração ou operação assíncrona, a análise verifica se
a spec escreve gatilho, estado intermediário relevante, condição de conclusão, janela temporal e
estratégia de observação. O que faltar vira pergunta específica (REQ-12). O SDQE não inventa
prazo, tolerância nem intervalo de espera; o teste gerado não usa espera fixa sem valor na spec.
Desde 05/12/2026 (RC-05, REQ-22.5, proposta não confirmada): o que faltar muda a viabilidade
(`nao_determinada`), não bloqueia o cenário lógico. Antes (M3), a obrigação ficava bloqueada.

## REQ-16 — Reaproveitamento seguro de decisões (SEM-009, §19) — aprovado em HUM-011

1. Só decisões **revisadas por pessoa** podem ser reaproveitadas (HUM-011); concordância entre
   IA e revisor não basta.
2. Chave: hash do critério e das obrigações, hashes das fontes, hash da configuração relevante,
   versões dos contratos, dos prompts e das regras determinísticas, modelo efetivo e IDs das
   dependências obrigatórias. Qualquer diferença invalida só as decisões afetadas.
3. O relatório marca cada decisão como `nova` ou `reaproveitada` (com a execução de origem).
4. `sdqe benchmark` e `sdqe golden` nunca reaproveitam: medem análises novas.

## REQ-17 — Segurança e privacidade (§20)

1. Tudo que existe hoje continua (REQ-01): MCP, configurações herdadas, skills, hooks, memória,
   advisor, telemetria, variáveis de ambiente, versões não validadas.
2. Prompt injection: o conteúdo dos documentos vai ao modelo delimitado como dado; frases que
   tentam instruir o agente (ignorar regras, liberar, aprovar, chamar ferramenta) viram o achado
   `instrucao_no_documento` e não mudam decisões; a decisão final é sempre do Python.
3. Referências fabricadas (REQ-08.1) e resultados inventados (REQ-08.3) são recusados.
4. Resposta da IA fora do contrato (campos extras, tipos errados, IDs inexistentes) é recusada.
5. Segredos continuam mascarados em JSON, prompts, console e logs de diagnóstico; o teste
   cobre o caminho novo (fontes, obrigações, perguntas, revisor).
6. Nenhum documento corporativo bruto em testes ou exemplos. Pseudonimização não é anonimização.

## REQ-18 — Golden Dataset v2 (§21)

1. `golden/` ganha casos sintéticos para as 29 categorias do §21, no formato atual estendido:
   entrada, obrigações esperadas, achados esperados, testabilidade, decisão, cobertura,
   justificativa, origem da expectativa e estado da revisão humana.
2. Split `desenvolvimento` × `reservada`; a reservada só roda com `--incluir-reservada` e não é
   usada para ajustar prompt ou regra.
3. Expectativa escrita por IA fica `proposta_ia` / `nao_aprovada` até registro humano real,
   presa à versão do caso. Saída do SDQE nunca é oráculo.

## REQ-19 — Benchmark comparativo (§25)

Protocolo em `BENCHMARK_PROTOCOL.md`. O `sdqe benchmark` passa a medir por obrigação e por causa,
com numeradores, denominadores e inconclusivos, proporção de `pendente_revisao`, custo, tokens e
latência. Problemas de conversão são contados à parte.

## REQ-20 — Compatibilidade (§27)

1. `indicators.v1` não muda (o dashboard do PR #6 o consome). Campos novos só se opcionais e
   com versão de schema nova, se um dia forem necessários.
2. `analysis`, `coverage`, `generation` e `run` ganham campos aditivos e `schema_version` nova
   (1.2); leitores aceitam 1.0, 1.1 e 1.2. Artefatos antigos continuam legíveis e com a mesma
   interpretação.
3. `docs/compatibilidade.md`, README, guia e `sdqe iniciar` atualizados.

## REQ-21 — Distribuição e CI

ZIP reprodutível com `BUILD`, instalação limpa e reinstalação validadas; CI verde com
`scripts/verificar.sh` (que passa a rodar o verificador da matriz).

## REQ-22 — Correções consolidadas das causas raiz da adjudicação (RC-01..RC-07)

Origem: adjudicação **proposta** pelo Tony em 05/12/2026 01:14 UTC (DEC-12; sem registro HUM até
a confirmação dele). Nenhuma regra usa identificador de caso do Golden.

Taxonomia consolidada (TAX-01..TAX-06):

| ID | Regra |
| --- | --- |
| TAX-01 | `impossivel`: não existe resultado esperado definido o bastante para um teste objetivo nas fontes atuais (juízo de valor sem critério, resultado ausente). |
| TAX-02 | `indeterminada`: a decisão depende de informação, referência ou avaliação ainda indisponível (métrica, limite, prazo, valor de negócio, tabela citada e ausente, alvo de dependência indefinido, perda de conversão). |
| TAX-03 | Vários Critical na mesma obrigação: `impossivel` prevalece sobre `indeterminada`. Nenhum dos dois estados ganha asserção inventada. |
| TAX-04 | Contradição bloqueia as obrigações envolvidas sem mudar a testabilidade de cada lado; nunca escolhe precedência. |
| TAX-05 | Viabilidade operacional (janela, gatilho, ambiente) é `feasibility`, não testabilidade. |
| TAX-06 | Falta de detalhe de implementação (seletor, endpoint, rota, tabela, código interno, texto de erro) não reduz a testabilidade semântica. |

1. **RC-01 observabilidade**: item de `missing_info` que é detalhe de implementação vira
   observação; sem outra informação ausente, `parcial` volta a `total`.
2. **RC-02 decomposição**: qualificador vago (juízo de valor ou medida ausente) deixado fora de
   todos os trechos propostos e fora da condição comum vira obrigação própria bloqueada; as
   demais seguem com testabilidade no máximo `parcial`. Qualquer outro termo (valor,
   referência, regra) continua atingindo todas as obrigações. Verbo coordenado a um verbo de
   obrigação ("deve exibir X e gravar Y") é aceito como início de obrigação.
3. **RC-03 taxonomia**: testabilidade da obrigação atingida por Critical sai da TAX-01..03 por
   classe do termo (listas genéricas no motor e definições no prompt).
4. **RC-04 contradições**: TAX-04. Preservar o que está fora do conflito só quando há trecho
   literal separável; senão, limitação registrada.
5. **RC-05 viabilidade operacional**: assíncrono sem janela, gatilho ou conclusão escritos fica
   liberado com `feasibility = nao_determinada`; a geração recebe `execucao_condicionada` e a
   instrução de não inventar prazo, espera ou gatilho.
6. **RC-06 dependências**: referência `CA-nnn` escrita no critério vira dependência sem IA
   (obrigatória por padrão; informativa só com remissão "ver/veja/vide/cf./consulte/see"; a IA
   não rebaixa). Na condição atinge todas as obrigações; no trecho, só a dela. Alvo com todas
   as obrigações liberadas satisfaz; nenhuma liberada bloqueia (testabilidade vira
   `indeterminada`); mistura deixa pendente (`dependencia_parcialmente_bloqueada`). Qualificador
   retido não conta. ID inexistente → `dependencia_inexistente` (pendente). Ciclo → pendente.
7. **RC-07 integridade das fontes**: termo indefinido (Critical), referência a documento
   externo ausente (Critical, indeterminada), perda de conversão (referência interna "tabela
   acima/abaixo" ou "definido acima" sem o conteúdo: aviso `CONVERSAO_SUSPEITA`, critério
   pendente, testabilidade indeterminada, recuperar a fonte), fonte complementar indisponível
   (recusada no registro de fontes, REQ-05) e contradição entre fontes (`conflito_entre_fontes`,
   REQ-05) são estados distintos.
8. **Tipos não funcionais e casos manuais**: Gherkin vira um requisito por cenário (descrição
   com `Background`, passos, `Scenario Outline` e `Examples` literais; cada `Then` é um
   critério). Caso manual vira um requisito por tabela (cada resultado esperado é um critério).
   Checklist e demais tipos sem verificação funcional continuam sem critérios e sem testes.

## REQ-23 — Viabilidade operacional separada da testabilidade (adjudicação de 05/12 02:14)

Origem: proposta do Tony para G2-016, G2-022 e reconciliação com G2-017 (HD-08 pendente).

1. Cada obrigação tem `operational`: `needs` (o que a execução precisa controlar:
   `controle_de_relogio`, `simulacao_de_eventos`, `controle_de_processo_externo`,
   `infraestrutura`, `dados`, sempre com o trecho literal e a origem `regra` ou `ia`),
   `availability`, `manual_execution` e `automation`.
2. A necessidade sai de léxico fixo sobre a condição comum e o trecho (prazo, expiração,
   duração; indisponibilidade de serviço; processo agendado ou em lote) e da proposta da IA
   só com trecho conferido no critério.
3. Disponibilidade do ambiente, execução manual e automação ficam `nao_determinada`: a 0.2.0
   não tem declaração do ambiente e o SDQE não inventa capacidade. A testabilidade semântica
   não muda por necessidade operacional.
4. `feasibility` continua como resumo de compatibilidade (0.1.x/0.2.0 anterior).

## REQ-24 — Contrato canônico de achados (DEF-ACH-001)

1. `analysis.json` ganha `findings`: lista única com alertas e problemas do motor, cada um com
   código normalizado, severidade, origem (`alerta`/`problema`), referência ao item original e
   critério/obrigação. É recalculada sempre de `alerts` e `semantic_problems`.
2. Severidade de problema vem de tabela fixa (`contracts/achados.py`); Critical só para
   integridade da referência (`conflito_entre_fontes`, `referencia_fabricada`,
   `resultado_inventado`); código sem entrada fica Warning marcado como padrão.
3. Problema Critical aparece no relatório do console, vira motivo `achado_critical` do Quality
   Gate (e assim no manifest) e pesa como Critical em Specification Quality.

## REQ-25 — Contrato de comparação do avaliador do Golden v2 (DEF-GOLDEN-002)

1. Matriz de comparação em `RUNNER_AUDIT.md`; todo campo do modelo do Golden aparece nela.
2. Estados: `passou`, `falhou`, `nao_avaliado`, `nao_executado`, `fixture_invalida`; revisão:
   `aprovado` ou `pendente_revisao_humana`. Campo obrigatório sem comparador deixa o caso
   `nao_avaliado`; caso aprovado `nao_avaliado` ou com fixture inválida conta no placar como
   não aprovado.
3. Ausente (`None`), nulo e lista vazia não se equivalem (`depends_on`, `evidence_sources`,
   `coverage.excluded`, `criteria`, `operational`).
4. Mutation testing do avaliador: um resultado base aprovado e 12 mutações materiais; o
   avaliador precisa reprovar todas (`scripts/mutacao_avaliador.py`).

## REQ-26 — Regressões da adjudicação dos nove casos (G2-006, 023, 031, 033, 039)

1. **DEF-GOLDEN-001**: `CA-000 [não aplicável: motivo]: texto` é critério reconhecido, com o
   marcador mantido no texto; outro colchete nessa posição continua fora do padrão.
2. **G2-006**: termo indefinido na condição ou ação comum bloqueia todas as obrigações, mesmo
   quando a decomposição omite a condição; em um resultado só, bloqueia só ele.
3. **G2-023**: duas definições diferentes para o mesmo termo não o definem (Critical, pessoa
   decide); fonte não registrada não define; mudança do hash de uma fonte invalida o reuso de
   decisão humana.
4. **G2-033**: código HTTP, código de status, log, evento interno, seletor e texto de erro não
   reduzem a testabilidade, em interface e em API.
5. **G2-039**: com marcador de atomicidade ("na mesma operação", "ou não fazer nenhum dos
   dois", "tudo ou nada", "atomicamente"...), a divisão proposta vira uma obrigação só até o fim
   do marcador (pior testabilidade das partes; problema `atomicidade_partida`) e a geração
   recebe `propriedade_atomica` com os cenários de falha, falha parcial, desfazimento e
   nenhuma alteração.

## REQ-27 — Rodada 3 excepcional (autorizada pelo Tony em 05/12/2026 03:01 UTC)

1. **DEF-RUN-003**: a conferência de trechos do avaliador vale só para obrigações ativas; o
   critério não aplicável é conferido à parte: texto original (sem o marcador) e marcador
   presentes na fonte, origem `marcado_na_spec` e nenhuma obrigação ativa (fora do
   denominador). Reconhecimento, ID, motivo e aplicabilidade continuam nos checks do REQ-25.
2. **DEF-GHK-001**: o critério de um Scenario Outline guarda as linhas de `Examples` (linha e
   parâmetros). Obrigações com o mesmo trecho literal: conteúdo igual = comprovadamente
   equivalentes, uma só (`obrigacao_duplicada`, Info); conteúdo diferente com linha de
   Examples identificável = instâncias com ID próprio (a linha entra no hash) e `example`
   (linha e parâmetros); sem linha que as distinga, ID pelo conteúdo e critério pendente
   (`instancia_sem_distincao`). Em modo de instâncias, linha sem obrigação deixa pendente
   (`exemplo_sem_obrigacao`) e linha repetida é registrada (`exemplo_repetido`, Info). Nenhum
   ID se repete. Necessidade operacional citada no contexto do requisito (Background) é
   conferida na descrição do requisito.
3. **OBS-G2-RF-01**: a obrigação implícita segue as regras da explícita. Sem decomposição
   resolvida, a testabilidade não é presumida (`indeterminada`). Parte não resolvida dentro de
   implícita bloqueada por Critical conferido (ausência comprovada, contradição) passa a ser
   dela (`parte_nao_resolvida_bloqueada`) e o critério fica bloqueado; sem Critical
   (inconclusivo, Warning, falha do analisador, divergência do revisor) continua pendente.
   Nenhum desses estados gera teste.
4. **D-19 (avaliador)**: decomposição semanticamente equivalente passa sem quantidade
   idêntica. Grupos pela relação "um trecho contém o outro" (igualdade tem precedência). O
   grupo só é equivalente se: toda parte relacionada tem a decisão e a testabilidade
   esperadas; o texto esperado não coberto pelas partes é só sujeito/modal ou condição comum
   no início e conectivos entre as partes (nenhuma negação, quantificador ou exceção perdida;
   nenhum resultado no início); a obtida não traz resultado além do esperado; propriedade
   atômica não é partida; dependências e evidências batem na união do grupo. Obtida sem
   relação com esperada reprova (`obrigacao_inventada`); IDs repetidos reprovam
   (`ids_unicos`). A quantidade fica informativa.
5. **DV-13 (dependências)**: tipos `documental` (remissão), `informativa` (declarada pela IA),
   `precondicao` (referência na condição comum), `execucao` (a condição pede a execução do
   outro critério), `resultado_esperado` (referência no resultado) e `obrigatoria`
   (declarada pela IA entre obrigações). Documental e informativa nunca bloqueiam; as demais
   seguem o estado das obrigações não qualificadoras do alvo. A IA não rebaixa referência
   escrita.
6. **DV-17 (atomicidade na cobertura)**: obrigação liberada com `propriedade_atomica` registra
   os seis cenários exigidos, cada um `proposto` ou `implementado` (associação pelo nome do
   teste), nunca `validado` nesta versão; com testes aprovados ela fica
   `propriedade_nao_validada` e o critério fica `coberto_parcial` (extensão parcial): o SDQE
   não afirma cobertura integral oficial de propriedade atômica.


## REQ-28 — Rodada 4 excepcional (autorizada pelo Tony em 05/12/2026 04:00 UTC, HUM-016)

Restrita às mudanças MUD-01..MUD-06 da HD-10. Nenhuma funcionalidade nova; nenhuma regra por
identificador do Golden.

1. **MUD-01 (DV-06)**: obrigação bloqueada por dependência mantém a testabilidade semântica.
   Só a dependência `resultado_esperado` (o resultado usa o do alvo) torna a obrigação
   `indeterminada`; precondição, execução e obrigatória bloqueiam a decisão sem mudar a
   testabilidade.
2. **MUD-02 (DV-07)**: referência interna perdida é causa potencial, nunca origem
   demonstrada. Critical de qualificador vago (juízo de valor ou medida ausente) não depende
   da referência e continua Critical; os demais Critical de termo sem definição do critério
   viram `CONVERSAO_SUSPEITA` com mensagem "Causa potencial ... origem não demonstrada".
3. **MUD-03 (DV-08)**: detalhe técnico que o trecho (ou a condição) da obrigação escreve com
   valor literal (código, número, texto entre aspas) na mesma categoria (código/status,
   mensagem, log/evento, rota) é resultado esperado: deixa de faltar só se o resultado
   esperado proposto contiver os literais (`detalhe_exigido_no_resultado`); senão continua
   faltando (`detalhe_exigido_pela_spec`, testabilidade parcial). Detalhe que a spec não
   escreve continua sem reduzir a testabilidade.
4. **MUD-04 (DV-01)**: qualificador retido vira obrigação própria e bloqueada, sem rebaixar
   as obrigações independentes; o motivo `qualificador_retido` fica nelas para rastreio e o
   critério segue `liberado_parcialmente`/parcial pela agregação.
5. **MUD-05 (DV-05)**: a dependência textual guarda o trecho que precede a referência
   (`reference_excerpt`). Se as palavras de conteúdo dele localizam um subconjunto próprio das
   obrigações não qualificadoras do alvo, vale o estado só delas (todas liberadas libera,
   nenhuma bloqueia, mistura deixa pendente); se não localizam, o alvo parcialmente liberado
   deixa pendente de revisão, como antes.
6. **MUD-06 (DV-14)**: cada obrigação registra `condition_kind`: `necessaria_e_suficiente`
   (os dois lados escritos: "se e somente se", "caso contrário", "fora do intervalo",
   complemento recusado), `necessaria` ("somente/apenas/só ... se/quando/para") ou
   `suficiente` (quando, se, ao, após, entre ... e, acima de); sem condição, None. A geração
   recebe `tipo_de_condicao` por critério liberado e o prompt diz como testar cada tipo
   (suficiente: nunca afirmar o complemento). O tipo não entra no gate de obrigação retida.

---

## Fora do escopo da 0.2.0 (aprovado em HUM-015)

Paralelizar a geração por RF (OBS-R4-03), histórico de decisões do PRD por hash ao reverter
regra (OBS-R4-02), classificação humana de mutantes N-05 (OBS-M1-04), filtro de mutantes de
configuração (OBS-R4-07). Nenhum item impeditivo está nesta lista.
