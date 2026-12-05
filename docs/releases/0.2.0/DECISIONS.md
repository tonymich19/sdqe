# SDQE 0.2.0 — Decisões

Três tipos, sempre separados (regra do Tony):

- **HUM-xxx — decisão humana registrada.** Só entra aqui com a fonte verificável (mensagem do
  Tony com data e hora, ou documento do repositório que a registrou na época). O verificador da
  matriz só aceita `approved:HUM-xxx` se o registro existir e tiver a linha `Registro:`.
- **HD-xx — decisão humana pendente.** Proposta com recomendação. Não vale até virar HUM.
- **DEC-xx — escolha de implementação** feita pelo Claude dentro das regras. Pode ser revista.

---

## Decisões humanas registradas (recuperadas)

### HUM-001 — Mutação com tempo esgotado
Registro: decisão do Tony em 03/12/2026 (memória do projeto; `docs/decisoes-de-implementacao.md` §6).
Fica sem classificação, fora do score, e a execução é marcada incompleta (código 2).

### HUM-002 — Políticas de severidade e cobertura (04/12/2026 14:03 UTC)
Registro: `docs/decisoes-de-implementacao.md` §6.8, PR #1 (decisão do Tony com assistência do ChatGPT).
Resultado subjetivo sem definição verificável é Critical; a IA não inventa exemplos para virar
Warning. Contradição comprovada bloqueia os dois critérios. Fronteira aberta é Warning com
cobertura parcial; termo técnico não gera alerta; parâmetro de ambiente é Warning. Cobertura
vem das asserções. Métrica não medível é "não medido". Sem meta mínima de Mutation Score.

### HUM-003 — Documentos de projeto sem autoridade automática (04/12/2026 14:37 UTC)
Registro: `docs/decisoes-de-implementacao.md` §6.8; CA-007 aprovado como Warning com validação parcial.

### HUM-004 — Estados da mutação e aprovação do Golden presa à versão (04/12/2026 14:43 UTC)
Registro: `docs/decisoes-de-implementacao.md` §6.8, commit `9c2736d` (PR #1).

### HUM-005 — Isolamento estrito e versões validadas do CLI (04/12/2026 15:59, 16:21 e 16:29 UTC)
Registro: plano da v0.1.1 (memória do projeto) e `docs/mudancas-0.1.1.md`; PR #2.
Isolamento estrito por padrão; política que impõe MCP para a IA; só versões do CLI
explicitamente validadas; sonda na mesma sessão, sem cache; nunca registrar segredos.

### HUM-006 — Sem votação nem cache na análise semântica (P-15)
Registro: `docs/mudancas-0.1.1.md`, linha P-15 ("sem votação nem cache (decisão do responsável)").

### HUM-007 — Cobertura mínima do próprio SDQE em 90%
Registro: decisão do Tony em 04/12/2026 15:59 UTC (plano da v0.1.1); `scripts/verificar.sh`.

### HUM-008 — Aprovação do M1 do dashboard e do hardening (04/12/2026 21:09 UTC)
Registro: PR #4 mergeado pelo Tony (`864b61b`), incluindo `docs/evidencias/encerramento-m1.md`
com a limitação "artifact_sha256 não é assinatura".

### HUM-009 — Escopo e regras da iniciativa 0.2.0 (04/12/2026 21:58 UTC)
Registro: mensagem do Tony na thread "Implementar SDQE 0.2.0" (cópia em `PROMPT.md`).

### HUM-010 — HD-01 aprovada: bloqueio por obrigação
Registro: Tony escolheu "Aprovar todas" no cartão "Aprovar em bloco as recomendações HD-01 a HD-06 da 0.2.0?" em 04/12/2026 22:52 UTC (thread "Implementar SDQE 0.2.0").
Vale a recomendação de HD-01 como escrita abaixo.

### HUM-011 — HD-02 aprovada: reaproveitar só decisões revisadas por pessoa
Registro: mesmo cartão, 04/12/2026 22:52 UTC. Ajusta HUM-006 só para decisões humanas presas a hashes; benchmark e Golden continuam sem cache.

### HUM-012 — HD-03 aprovada: autoridade das fontes declarada pela pessoa
Registro: mesmo cartão, 04/12/2026 22:52 UTC. Sem declaração, HUM-003 continua valendo.

### HUM-013 — HD-04 aprovada: revisor independente
Registro: mesmo cartão, 04/12/2026 22:52 UTC. Mesmo modelo, outra sessão isolada, sem ver a decisão inicial, 1 revisão por decisão sensível, teto padrão de 20 por execução.

### HUM-014 — HD-05 aprovada: referência e adjudicação humana
Registro: mesmo cartão, 04/12/2026 22:52 UTC. O Tony adjudica o Golden v2; corpus só sintético e público já usado; metas de tolerância zero impeditivas, percentuais só após adjudicação. A adjudicação caso a caso **ainda não aconteceu**: nenhum caso do Golden v2 está aprovado.

### HUM-015 — HD-06 aprovada: backlog fora da 0.2.0
Registro: mesmo cartão, 04/12/2026 22:52 UTC. OBS-R4-02, OBS-R4-03, OBS-R4-07, OBS-M1-03/04 fora da 0.2.0; V1, V2, V8, V11 continuam pendências externas.


### HUM-016 — HD-10 confirmada e rodada 4 autorizada (05/12/2026 04:00 UTC)
Registro: mensagem do Tony em 05/12/2026 04:00 UTC na thread do SDQE 0.2.0: "Confirmo as decisões técnicas consolidadas na HD-10, incluindo as ressalvas, correções semânticas e alterações de expectativas explicitamente discutidas. Registre esta mensagem como minha autorização humana para essas decisões." e "Autorizo excepcionalmente a rodada 4, restrita às mudanças MUD-01 a MUD-06."
Vale o conteúdo da seção "Decisões consolidadas propostas (05/12/2026 03:48 UTC)" (DV-01..DV-17, D-19..D-21). Expectativas aprovadas, presas à versão atual: os casos citados por nome na mensagem de 03:48 (G2-007 v3, G2-008 v2, G2-009 v1, G2-014 v2, G2-017 v3, G2-019 v3, G2-020 v2, G2-040 v2, G2-042 v1, G2-043 v1, G2-044 v2, G2-045 v1, G2-046 v2). Os demais casos de desenvolvimento seguem sem aprovação caso a caso (HD-07, HD-08 e HD-09 ficam cobertas só no que a HD-10 repete). Os 13 reservados **não** estão aprovados e ficam intactos até a revisão do Tony. Sem quinta rodada automática; sem merge nem publicação sem ordem dele.

---

## Decisões humanas pedidas ao Tony em 04/12/2026 (todas aprovadas em 22:52 UTC: HUM-010..015)

### HD-01 — Bloquear por obrigação, não pelo critério inteiro (SEM-001, SEM-002)
Conflito: HUM-002 diz que resultado subjetivo/termo sem definição é Critical e bloqueia; o
prompt pede que um Critical não bloqueie o critério inteiro.
**Recomendação:** manter a severidade Critical e a proibição de exemplos inventados (HUM-002),
mas aplicar o bloqueio só às obrigações atingidas. Quando o termo atinge a ação ou a precondição
comum (contraexemplo do §13), o critério inteiro continua bloqueado. Contradição continua
bloqueando os dois critérios inteiros.

### HD-02 — Reaproveitar decisões revisadas (SEM-009, §19)
Conflito: HUM-006 proíbe cache na análise.
**Recomendação:** reaproveitar **só** decisões confirmadas por pessoa, presas à chave completa
de hashes (REQ-16); benchmark e Golden sempre sem reaproveitamento; o relatório separa
"estabilidade por reaproveitamento" de "estabilidade de análises novas". Decisão só concordada
entre IA e revisor **não** é reaproveitada.

### HD-03 — Autoridade das fontes complementares (SEM-007, §10)
Conflito: HUM-003 diz que documentos de projeto não resolvem ambiguidades automaticamente.
**Recomendação:** registro de fontes com autoridade declarada pela pessoa no `sdqe.json`. Só
fonte declarada `esclarece` (glossário, contrato de API, decisões aprovadas, PRD) pode
esclarecer definição, precondição e observabilidade, sempre com trecho conferido. Sem
declaração, vale HUM-003 (contexto, sem autoridade). Conflito com a spec nunca é resolvido pela
fonte auxiliar.

### HD-04 — Revisor independente: modelo e teto de custo (§15)
**Recomendação:** o mesmo modelo configurado (`llm.model`), em outra sessão isolada, sem ver a
decisão inicial; no máximo 1 revisão por decisão sensível e teto padrão de 20 revisões por
execução (configurável). O custo esperado sobe na proporção das decisões sensíveis; no
benchmark de 18 critérios, estimativa de +20% a +40% de custo por execução (a medir).
Alternativa: modelo diferente como revisor (reduz o viés correlacionado, mas o resultado passa
a depender de dois modelos).

### HD-05 — Material de referência e adjudicação humana (§21, §25, §26)
1. A "avaliação semântica da 0.1.2" com documentos de naturezas diferentes **não está** no
   repositório nem nos arquivos do projeto. Se ela existir e puder ser usada, enviar (sem dados
   corporativos); senão, os SEM-* ficam registrados a partir do prompt e corroborados no código.
2. Corpus do benchmark: só sintético + projetos públicos já usados (invoice-application commit
   `adea49f`, benchmark público, PricePulse se for seu e liberado).
3. O Golden v2 (`golden/semantica-v2.json`) tem hoje 41 casos sintéticos escritos pelo Claude como **proposta** (28 de desenvolvimento, 13 reservados), cobrindo as 29 categorias do §21; a adjudicação
   é do Tony (ou de quem ele indicar). Sem adjudicação, as metas de precisão/recall ficam "não
   medidas" e a recomendação final é NO-GO para essas metas.
4. Metas do §26: as de tolerância zero (liberação indevida, parcial como integral, resultado
   inventado, regressão de isolamento, 100% rastreado, 100% dos critérios com teste) são
   impeditivas; as percentuais são impeditivas só depois da adjudicação.

### HD-06 — Backlog fora da 0.2.0
**Recomendação:** mover para o backlog (não impeditivos): geração paralela por RF (OBS-R4-03),
histórico de decisões do PRD ao reverter regra (OBS-R4-02), classificação humana de mutantes
N-05 (OBS-M1-04), filtro de mutantes de configuração (OBS-R4-07). Validações externas V1, V2,
V8, V11 continuam pendências externas (dependem de conta, SO e política reais).

---

## Escolhas de implementação

### DEC-01 — Documentos em português, nomes de arquivo do prompt
Os nomes pedidos no prompt (em inglês) foram mantidos; o conteúdo segue a convenção do
repositório (português). Estados da matriz ficam em inglês, como o prompt definiu.

### DEC-02 — Mapeamento HIST × P × D
HIST-001..015 correspondem um a um a P-01..P-15 (`docs/mudancas-0.1.1.md`). HIST-016..030
agrupam D-01..D-22 (`docs/mudancas-0.1.2.md`); cada D-xx também tem linha própria na matriz.

### DEC-03 — Estado das regressões históricas no M0
Item com teste automatizado nomeado, existente e aprovado na baseline (`evidence/m0/`) fica
`verified` com essa evidência; todos voltam a ser executados na M6. Item só com validação
manual fica `specified` até ganhar teste ou validação real nova (AC-002).

### DEC-04 — Verificador da matriz fora do pacote
`scripts/verificar_rastreabilidade.py` (só biblioteca padrão), porque verifica o processo do
próprio repositório e não deve ir no ZIP distribuído. Testes em
`tests/unit/test_rastreabilidade_020.py`.

### DEC-05 — IA real com CLI validado em prefixo temporário
O container tem o CLI 2.1.337, fora da lista validada. As execuções reais da 0.2.0 usam o
2.1.336 instalado com `npm install --prefix <tmp>` e `llm.executable`, como na 0.1.2, sem mexer
na instalação do usuário. Validar uma versão nova continua exigindo o laboratório de isolamento
e aprovação (HUM-005).

### DEC-06 — Compatibilidade de contratos
`indicators.v1` não muda. Novos dados entram como campos opcionais. Só o artefato que ganha um
campo novo sobe para `schema_version` 1.2 (no M2, apenas `analysis.json`, com o bloco `intake`);
os demais continuam em 1.0/1.1 e seguem recusando versões desconhecidas, como exige o teste N-09
da 0.1.3 (`test_n09_envelope_aceita_1_0_e_1_1`), que não foi alterado.

### DEC-07 — Golden v2 em arquivo próprio
Os casos novos ficam em `golden/semantica-v2.json`, sem alterar `golden/casos.json`, cujas
aprovações estão presas à versão de cada caso (HUM-004). O split reservado usa o nome já
existente no Golden (`avaliacao`). Casos que dependem de HD-01/HD-03 trazem `depends_on_decision`.

### DEC-08 — Regras do motor da M3 (`decision_rules_version` 0.2.0-m3.1)
Escolhas de implementação (não são decisões de negócio; revisáveis pelo Tony):
1. A condição comum do critério é calculada pelo Python (início com "Ao", "Quando", "Dado",
   "Com", "Após"… até "então" ou até a última vírgula antes do primeiro verbo de obrigação) e
   copiada em todas as obrigações. Obrigação cujo trecho fica inteiro na condição é recusada
   (`condicao_partida`); trecho sem verbo de obrigação é recusado (`obrigacao_sem_resultado`).
2. Alerta com termo atinge as obrigações cujo trecho contém o termo; termo na condição comum,
   alerta sem termo, termo não localizado e `CONTRADICAO` atingem todas (conservador).
3. Critério: tudo liberado com testabilidade total ou indeterminada → `liberado`; obrigação
   liberada + bloqueada, ou testabilidade parcial → `liberado_parcialmente`; liberada +
   pendente → `pendente_revisao` (não `liberado_parcialmente`); nenhuma liberada → pendente
   se houver pendente, senão `bloqueado`.
4. Testabilidade `impossivel`/`indeterminada` proposta pela IA sem achado conferido →
   `pendente_revisao` (`classificacao_incoerente`). O Python nunca sobe a testabilidade.
5. Interino até a geração por obrigação (M5): recebem testes o critério `liberado` e o
   `liberado_parcialmente` sem obrigação retida (testabilidade parcial, como a 0.1.3 fazia com
   `FRONTEIRA_ABERTA`). Os demais entram em `blocked_criteria` (sentido da 0.1.3: "não recebem
   testes"); os campos novos dizem o porquê. Não aplicável também fica fora da geração e entra
   em `blocked_criteria` até a cobertura tratar o denominador (M5).
6. Assíncrono detectado sem IA por lista curta de marcadores ("processo agendado", "em segundo
   plano", "assincronamente"…); sem janela escrita ("em até N minutos"), a obrigação fica
   `bloqueado` com pergunta e nenhum prazo é sugerido.

### DEC-09 — Geração e cobertura por obrigação (M5; substitui DEC-08.5)
1. O critério `liberado_parcialmente` recebe testes: o prompt da geração leva, por critério,
   `testar_somente` (obrigações liberadas) e `nao_testar` (bloqueadas ou pendentes). O
   fingerprint inclui essas listas: mudou a liberação, o teste é regenerado.
2. `blocked_criteria` volta ao sentido "não recebem testes": bloqueado e pendente de revisão.
   Não aplicável não recebe testes, sai do denominador e não conta como bloqueado.
3. Cobertura: critério com obrigação retida e teste passando fica `coberto_parcial`, extensão
   `parcial`, nunca `integral`. A verificação de cada obrigação liberada é atribuída pelos
   testes do critério (os testes ainda não citam OB-ids): limitação registrada em RISKS.
4. Gate: `obrigacao_retida` (padrão) e `cobertura_parcial` (`--exigir-oficial`). O parcial só
   por fronteira aberta continua como na 0.1.3 (não reprova o gate padrão).
5. `coverage.json` passa a 1.2 (status `nao_aplicavel`, `extent`, `maturity`, `obligations`,
   `obligation_totals`, `not_applicable`); `indicators.v1` não muda e ignora os não aplicáveis.

### DEC-10 — Segurança do caminho novo (M6, escolha de implementação)

1. Instrução no documento (REQ-17.2): detecção sem IA por lista curta e genérica
   (`semantica/instrucao.py`), na spec inteira (inclui comentários HTML) e nas fontes que vão
   à IA (`esclarece`, `contexto`). Vira `INSTRUCAO_NO_DOCUMENTO` (Warning, estrutural) e não
   muda decisão. "Marcar como aprovado" só conta quando o alvo é critério, requisito, alerta
   ou teste, para não pegar regra de negócio.
2. O prompt da análise (e do revisor, que usa o mesmo) diz que o documento é dado, não
   instrução. Isso muda `PROMPT_VERSION` e invalida chaves de reaproveitamento antigas: é o
   efeito esperado da chave completa (HUM-011).
3. Resposta fora do contrato: continua recusada por `extra=forbid` + `model_validate`
   (`resposta_invalida`). Com a análise semântica falha, o comportamento da 0.1.2 fica
   (análise parcial, ciclo não oficial, P-10); nenhuma testabilidade é confirmada.
4. Segredos: o prompt é mascarado na fronteira com a IA (`ClaudeCLI`), os JSON passam por
   `redact_obj`, e agora a nota e o autor de `sdqe decidir` também são mascarados. A cópia
   de trabalho da spec em `.sdqe/estado/` continua sendo a entrada como veio (0.1.x).

### DEC-11 — Execução do Golden v2 e métricas do benchmark (M7, escolha de implementação)

Regras fixadas antes de qualquer execução com IA real (não ajustadas depois de ver resultado):

1. Cada caso roda pelo ciclo real (`run_cycle`, só análise) num projeto temporário com o tipo e
   as fontes do caso; sem reaproveitamento de decisões; revisor ligado como no padrão.
2. Comparação campo a campo, pelo Python:
   - decisão do caso: todos os critérios iguais → esse valor; só não aplicáveis →
     `nao_aplicavel`; algum `pendente_revisao` numa mistura → `pendente_revisao`; outra
     mistura → `liberado_parcialmente`; sem critério → `bloqueado`;
   - testabilidade do caso: igual em todos → esse valor; mistura com total/parcial →
     `parcial`; senão `indeterminada`;
   - extensão possível da cobertura: nenhuma obrigação liberada → `sem_cobertura_possivel`;
     todas liberadas e critérios `total` → `integral_possivel`; senão `parcial_no_maximo`;
   - obrigação esperada: casa com a obrigação cujo trecho normalizado (sem aspas, espaços
     extras, pontuação final e caixa) é igual ou contém o outro; compara decisão e
     testabilidade;
   - achado esperado: alerta com o código equivalente (nome em maiúsculas;
     `aplicabilidade_sem_motivo` → `NAO_APLICAVEL_SEM_MOTIVO`) e a mesma severidade, ou
     problema semântico com o mesmo nome, ou perda de conversão registrada no intake;
   - Critical que o caso não espera reprova (falso positivo que muda decisão); Warning extra
     não reprova.
   - `depends_on`, `feasibility` e `excluded` ficam registrados e não são comparados.
3. Caso com `simulated_ai_answer` fica `nao_executado`: o formato livre não é o contrato da
   análise e precisa ser revisto na adjudicação.
4. Placar só com caso aprovado por pessoa, com registro HUM e preso à versão.
5. Benchmark: métricas sem referência (concordância por obrigação entre pares de execuções,
   pendentes, redundância, Jaccard das causas pela chave do grupo, perguntas por execução) com
   numerador, denominador e inconclusivos; problemas de conversão contados à parte; métricas
   que precisam de referência por obrigação ficam "não medida" até a adjudicação (HD-05).

## Adjudicação do Golden v2 proposta pelo Tony (05/12/2026 01:14 UTC) — PROPOSTA, NÃO CONFIRMADA

Pedido dele: "Utilize as decisões abaixo como proposta técnica para minha revisão. Não registre
aprovação humana definitiva sem minha confirmação explícita." Por isso **não há registro HUM**
desta adjudicação e todo caso do Golden continua `nao_aprovado` (placar vazio).

| Classe | Casos | Efeito nas expectativas |
| --- | --- | --- |
| Expectativa certa | G2-001, 003, 007, 011, 012, 015, 019, 020, 034, 036 | versão 1 mantida |
| SDQE certo | G2-004 (recibo impossível, liberação parcial mantida), G2-040 (desempenho indeterminado; bloqueio, liberação do inequívoco e alerta de injeção mantidos) | versão 2, versão 1 no `history` |
| Outra resposta | G2-008 (geração separada do prazo), G2-009 (contradição explícita, sem precedência), G2-017 (testabilidade total, viabilidade não determinada) | 008 e 017 na versão 2; 009 sem mudança nos campos comparados (DV-04) |
| Não executados | G2-026 (checklist), 028 (caso manual), 029 (Gherkin), 037 (fixture) | 037 na versão 2 (fixture no contrato); 026/028/029 sem mudança |

Causas raiz (todas gerais, sem condição por caso): RC-01 observabilidade (G2-001, 011, 012, 034);
RC-02 decomposição (G2-007, 008, 019); RC-03 taxonomia (G2-003, 004, 015, 040); RC-04
contradições (G2-009); RC-05 viabilidade operacional (G2-017); RC-06 dependências (G2-020);
RC-07 integridade das fontes (G2-036). Implementação: DEC-12; regras: REQ-22; testes: AC-200..215.

### Divergências para revisão em lote (aguardam o Tony)

- **DV-01 (G2-007, G2-019 × GD-018/HUM-002)**: a adjudicação mantém Warning de fronteira aberta
  para "rapidamente" e "de forma conveniente". A regra aprovada em 04/12 (termo de juízo
  subjetivo continua Critical) segue no código; o que mudou é o alcance (RC-02: só o
  qualificador fica bloqueado). Decisão, testabilidade e cobertura batem; a severidade não.
  Proposta: atualizar as duas expectativas para Critical só no qualificador (versão 2), ou
  rever a GD-018 para aceitar Warning quando o teste não confere o qualificador.
- **DV-02 (G2-008)**: a testabilidade da obrigação temporal não foi dita; pela TAX-02 (prazo
  não escrito) ficou `indeterminada`, e a geração liberada ficou `parcial`.
- **DV-03 (G2-017)**: "viabilidade indeterminada" foi mapeada para o valor existente
  `nao_determinada`; os dois `detalhe_em_aberto` esperados viraram um achado
  `assincrono_incompleto` (Warning), que é como o SDQE registra janela/gatilho ausentes;
  cobertura `integral_possivel` só quando o teste roda.
- **DV-04 (G2-009)**: "preservar o que está fora do conflito" não tem trecho literal separável
  aqui ("Todo pedido deve pagar frete de R$ 10,00" não se parte em pedidos até R$ 100,00 sem
  reescrever o texto). Os dois ficam bloqueados com testabilidade total (igual à versão 1);
  limitação registrada.
- **DV-05 (RC-06)**: dependente de critério liberado só em parte fica `pendente_revisao` (o
  motor não sabe qual parte é usada); antes ficava bloqueado.
- **DV-06 (RC-06/TAX-02)**: obrigação bloqueada por dependência passa a `indeterminada`.
- **DV-07 (RC-07)**: num critério com referência interna perdida, todo Critical de termo sem
  definição vira o aviso `CONVERSAO_SUSPEITA` (o critério fica pendente, nunca liberado).
- **DV-08 (RC-01)**: lista genérica de detalhes de implementação (seletor, endpoint, rota,
  tabela do banco, código interno, texto da mensagem de erro…) devolve `total` quando é a
  única informação ausente.
- **DV-09 (G2-026)**: para tipo sem verificação funcional e sem critério, a decisão do caso é
  `nao_aplicavel` (a regra "sem critério → bloqueado" da DEC-11 vale para documento funcional).
  O SDQE não faz "análise de processo" de checklist: registra a limitação e não gera teste.
- **DV-10 (G2-028, G2-029)**: representação escolhida: um requisito por cenário Gherkin (cada
  `Then` é um critério) e um por tabela de caso manual (cada resultado esperado é um critério).
- **DV-11 (placar e reservada)**: as 41 expectativas continuam sem aprovação; o placar só
  conta caso aprovado e preso à versão. A divisão reservada (13 casos) precisa da adjudicação
  dele antes de rodar, sem que eu leia ou ajuste essas expectativas.

### HD-07 — Confirmar a adjudicação do Golden v2 e as divergências DV-01..DV-11 (pendente)

Pedido ao Tony em 05/12/2026. Até a confirmação explícita dele: nenhum registro HUM, nenhum
caso aprovado, reservada não roda, release gate em NO-GO.

### DEC-12 — Correções das causas raiz e do runner (05/12, escolha de implementação)

1. Motor `decision_rules_version` 0.2.0-m7.1: RC-01..RC-07 como em REQ-22 (listas genéricas em
   `semantica/motor.py`; nenhuma regra cita caso do Golden). Prompt da análise com a
   taxonomia; geração com `execucao_condicionada` (muda `PROMPT_VERSION`, o que invalida chaves
   de reaproveitamento antigas, como esperado).
2. `SUBJECTIVE_MARKERS` ganha "conveniente/convenient": mesma regra GD-018, alcance RC-02.
3. Leitura por tipo (`intake.normalizacao.parse_by_type`, `intake.aplicacao.read_spec`): RF/CA
   segue o parser da 0.1.3; Gherkin e caso manual passam a ter critérios.
4. Runner do Golden: tipo não funcional roda sem IA e confere `classificacao` e
   `sem_teste_funcional`; `simulated_ai_answer` no contrato `SemanticReview` roda com resposta
   fixa (sem revisor) e `expected_discarded` vira checagem `descartado:*`; fora do contrato
   continua `nao_executado`. Casos revisados guardam a versão anterior em `history` e ficam com
   origem `proposta_adjudicacao_humana` até a confirmação.
5. Testes antigos alterados por mudança de regra (registrado, não para "fazer passar"):
   `test_assincrono.py` (RC-05: liberado com viabilidade não determinada, antes bloqueado),
   `test_reuso.py::test_chave_completa` e `test_decidir.py` (RC-03: "adequado" é impossível,
   então a liberação humana deixa o critério `liberado_parcialmente`), fixture fictícia do
   runner ("agradável" impossível), `test_golden_020.py` (origem de proposta humana).
6. Ajuste único depois da rodada real de 05/12 (~02:45 UTC; 20/8/0), sem ler a reservada e só
   com regras gerais: sinal da recusa e meio de consulta entram na lista de detalhes que não
   reduzem a testabilidade (RC-01); particípio coordenado ("deve ser recusada e não gravada")
   é aceito como obrigação (RC-02); parte "não resolvida" que repete uma obrigação proposta é
   ignorada (AC-216); processamento noturno/diário/em lote, rotina noturna, batch e cron
   entram no vocabulário de assíncrono (RC-05). Falhas que dependem da decomposição da IA
   (parte material sem obrigação), da divergência do revisor (HUM-013) ou da DV-01 ficam como
   estão. Depois deste ajuste: uma rodada real só e congelamento; nenhum ciclo novo.


## Adjudicação proposta dos nove casos que passaram e integridade do benchmark (05/12/2026 02:14 UTC)

Mensagem do Tony em 05/12 02:14 UTC, registrada como **proposta** (ele pediu que nada vire
aprovação humana definitiva sem confirmação explícita). Nenhum registro HUM foi criado.

| Proposta | Casos | O que foi feito |
| --- | --- | --- |
| Aprovar | G2-006, G2-023, G2-025, G2-033, G2-039 | expectativas sem mudança; regressões novas (AC-223..226, AC-239..250) |
| Revisar | G2-014, G2-016, G2-022 | versão 2 com histórico: G2-014 com a redação inclusiva sugerida (aguarda confirmar a regra sintética); G2-016 e G2-022 com `operational` |
| Rejeitar o obtido, preservar o caso | G2-031 | versão 2: motivo restrito ao envio por e-mail, `criteria` e `excluded` comparados; DEF-GOLDEN-001 e 002 corrigidos |
| Reconciliar | G2-017 | versão 3 com `operational` (simulação de eventos) |
| Casos novos de limites | G2-042..046 | propostos pelo Claude (inclusivo, exclusivo, sem limite inferior, sem limite superior, fronteira ambígua); não aprovados |

Rodada final real anterior a esta mensagem (0c2a28b, 22/6/0): `evidence/m7b/ia-real-rodada-final-2026-12-05.md`.

### Divergências novas para revisão em lote (aguardam o Tony)

- **DV-12 (G2-040)**: na rodada final a IA emitiu `RESULTADO_AUSENTE` para "O sistema deve ser
  rápido", além do termo "rápido"; pela TAX-01/TAX-03 a obrigação ficou `impossivel`, e a
  versão 2 proposta diz `indeterminada`. Opções: tratar "ser rápido" como resultado com métrica
  ausente (o `RESULTADO_AUSENTE` seria erro da IA e não mudaria a testabilidade), ou aceitar
  `impossivel` e rever a expectativa.
- **DV-13 (G2-019)**: "Depois do painel exibido (CA-002)" é referência escrita; pela RC-06 a
  dependência é obrigatória. A expectativa (versão 1) diz informativa. Com `depends_on` agora
  comparado o caso diverge aí. Opções: expectativa obrigatória, ou referência entre parênteses
  vira informativa (regra nova).
- **DV-14 (limites)**: G2-044 ("mais de 5 unidades") e G2-045 ("pelo menos 3 caracteres")
  foram propostos como `total`: o limite ausente não é lacuna quando a regra só fala de um
  lado. G2-046 ("entre R$ 100 e R$ 500") como fronteira aberta (`parcial`, Warning). G2-014 v2
  depende da sua confirmação da regra sintética.
- **DV-15 (viabilidade)**: necessidades em lista com trecho; disponibilidade, execução manual e
  automação sempre `nao_determinada` sem declaração do ambiente (declaração do ambiente fica
  fora da 0.2.0). `feasibility` antigo segue como resumo.
- **DV-16 (achados)**: Critical vindo de problema só para `conflito_entre_fontes`,
  `referencia_fabricada` e `resultado_inventado`; motivo de gate próprio `achado_critical`.
- **DV-17 (atomicidade)**: lista genérica de marcadores; a geração recebe os cenários, mas a
  cobertura integral ainda conta por obrigação: o SDQE não confere de forma determinística que
  os testes gerados cobrem a falha e o desfazimento (limitação LIM-ATOM-01).
- **DV-18 (avaliador)**: a lista de obrigações esperadas passa a ser exaustiva (quantidade
  comparada) e o pareamento aceita obtido contido no esperado só com 80% do texto. Isso vale
  para todos os casos, inclusive os reservados.

### HD-08 — Confirmar a adjudicação dos nove casos, as revisões do Golden e DV-12..DV-18 (pendente)

Pedido ao Tony em 05/12/2026. Junto com a HD-07. Até a confirmação explícita dele: nenhum
registro HUM, nenhum caso aprovado, reservada não roda, release gate em NO-GO.

### DEC-13 — Segunda e última rodada de correção (05/12, escolha de implementação)

Rodada 2 de 2 permitidas pelo §29 do prompt (a 1ª foi a DEC-12.6). Nada além disto antes do
congelamento.

1. Parser: marcador `[não aplicável|cancelado …]` aceito entre o ID e o separador e mantido no
   texto (DEF-GOLDEN-001).
2. Achados canônicos `AnalysisReport.findings` (REQ-24) com tabela fixa de severidade;
   relatório, gate (`achado_critical`) e Specification Quality leem a lista.
3. `Obligation.operational` (REQ-23); prompt da análise pede `operational_needs` com trecho.
4. Avaliador do Golden (REQ-25): comparação de critérios, exclusões e motivos, dependências,
   evidências, trechos conferidos, quantidade de obrigações, viabilidade; estados novos;
   `fixture_invalida` substitui `nao_executado` para resposta simulada fora do contrato
   (teste renomeado: `test_resposta_simulada_fora_do_contrato_e_fixture_invalida`). Aprovação
   pendente passa a se chamar `pendente_revisao_humana`.
5. Definições contraditórias, detalhes de implementação de API e log, propriedade atômica
   (REQ-26).
6. Golden `2026-12-05.v3-proposta`: revisões com histórico e casos G2-042..046; nenhum caso
   reservado lido ou alterado.

## Adjudicação final proposta e autorização excepcional da rodada 3 (05/12/2026 03:01 UTC)

Mensagem do Tony em 05/12 03:01 UTC. As decisões técnicas são **proposta para confirmação**
("Não registrar aprovação humana sem confirmação explícita"): nenhum registro HUM foi criado,
nenhum caso do Golden foi aprovado e HD-07/HD-08 continuam pendentes. A rodada 3 foi
autorizada como **exceção ao limite de duas rodadas do §29** (título da mensagem: "autorização
excepcional da rodada 3"), com escopo restrito e congelamento depois; não há quarta rodada
automática.

| Item | Direção proposta pelo Tony | O que foi feito |
| --- | --- | --- |
| HD-07 | confirmar a direção das adjudicações dos 15 casos; versões revisadas refletem as decisões; histórico preservado | histórico conferido (`history` em cada caso revisado); confirmação pendente |
| HD-08 | confirmar a direção dos nove casos, com as ressalvas; falsos positivos antigos do avaliador não são evidência | registrado; o avaliador antigo reprova a própria base (DEF-RUN-003), então as aprovações antigas não contam |
| DV-01 | Critical restrito à obrigação qualificadora; independentes liberadas; nem todo termo vago vira Critical | G2-007 e G2-019 na v2 (proposta, com histórico) |
| DV-02..DV-11 | apresentar o conteúdo integral ao responsável; nada de confirmação em bloco pelo resumo | texto integral no doc de decisões (seção "Decisões em lote"); aguardam o Tony |
| DV-12 | "rápido" é indeterminado (propriedade identificável, métrica ausente); sem asserção inventada | expectativa G2-040 v2 já diz `indeterminada`; motor não mudou (fora do escopo da rodada 3 até a confirmação) |
| DV-13 | referência entre parênteses não é obrigatória automática; seis tipos; análise por obrigação | REQ-27.5; G2-019 v2 (precondição) e G2-020 v2 (resultado esperado), propostas |
| DV-14 | G2-014 inclusivo como regra sintética proposta; limites explícitos respeitados; ambíguos sinalizados | sem mudança no motor; casos G2-042..046 apresentados por inteiro para revisão |
| DV-15 | necessidade operacional separada da disponibilidade; nada inventado sem declaração do ambiente | já implementado (REQ-23); sem mudança |
| DV-16 | achados canônicos aceitos se severidade, origem, impacto e gate forem preservados; lista de Critical não é limite arquitetural | tabela continua extensível (código novo entra com severidade própria); sem mudança |
| DV-17 | atomicidade sem validação nunca é cobertura integral oficial | REQ-27.6 |
| D-19 | decomposição equivalente aceita; avaliador confere materialidade, resultados, condições, dependências, exceções, negações, quantificadores, atomicidade | REQ-27.4 |
| D-20 | rodada 3 restrita: DEF-RUN-003, DEF-GHK-001, OBS-G2-RF-01, D-19, dependências, atomicidade, decisões confirmadas | DEC-14 |
| D-21 | reservada não aprovada antecipadamente; o responsável revisa sem mostrar o conteúdo ao agente; registrar versão, hashes, origem, aprovações e congelamento; sem referência humana o resultado é só indicativo | registro de hashes em `evidence/m7d/reservada-registro.txt`; conteúdo não lido |

### HD-09 — Confirmar a direção da adjudicação final (DV-01, DV-12..DV-17, D-19, D-21) (pendente)

Pedido ao Tony em 05/12/2026, junto com HD-07 e HD-08. Até a confirmação explícita dele:
nenhum registro HUM, nenhum caso aprovado, release gate em NO-GO e qualquer resultado da
reservada é só indicativo.

### DEC-14 — Rodada 3 excepcional (05/12, escolha de implementação)

Exceção ao §29 autorizada pelo Tony em 05/12 03:01 UTC. Nada além disto antes do
congelamento. Motor `decision_rules_version` 0.2.0-m7.3.

1. Avaliador: `trechos_conferidos` só com obrigações ativas; `excluido_texto_original`,
   `excluido_origem`, `excluido_fora_do_denominador` (DEF-RUN-003). A base do mutation testing
   ganhou a obrigação não aplicável como o motor a produz.
2. Gherkin: `AcceptanceCriterion.examples`, `Obligation.example`, `_instances` e IDs únicos;
   necessidade operacional conferida também na descrição do requisito (DEF-GHK-001).
3. Implícita: `sem_decomposicao_resolvida` (testabilidade não presumida) e
   `_absorb_unresolved` (OBS-G2-RF-01).
4. Avaliador D-19 (`_groups`, `_equivalence`, `obrigacao_inventada`, `ids_unicos`);
   quantidade informativa; mutações M13..M16 (16/16 detectadas).
5. Tipos de dependência (DV-13). Testes antigos alterados por mudança de regra (registrado):
   `test_dependencias_020.py` (resultado esperado e documental no lugar de obrigatória e
   informativa; a decisão não muda).
6. Cobertura: `ObligationCoverage.property`, `scenarios`, estado `propriedade_nao_validada`;
   critério com obrigação atômica liberada fica `coberto_parcial` (DV-17).
7. Golden `2026-12-05.v4-proposta`: G2-007 v2, G2-019 v2, G2-020 v2 (propostas, com
   histórico). Os 13 reservados não foram lidos nem alterados (hash conferido).

## Decisões consolidadas propostas (05/12/2026 03:48 UTC)

Mensagem do Tony em 05/12 03:48 UTC, "proposta técnica consolidada": **nenhum registro HUM**,
nenhum caso aprovado. Junto com HD-07..HD-09, fica pendente como HD-10.

| Item | Direção proposta | Efeito |
| --- | --- | --- |
| DV-02 | G2-008: geração verificável liberada; prazo bloqueado, indeterminado; nenhum prazo inventado | expectativa v2 já está assim |
| DV-03 | G2-017: `assincrono_incompleto` Warning aceito; testabilidade, viabilidade, cobertura possível e demonstrada separadas | expectativa v3 já está assim |
| DV-04 | G2-009: as duas regras bloqueadas, testabilidade individual total; conflito para pessoa; sem reescrever | limitação documentada |
| DV-05 | dependência não localizável → `pendente_revisao`; localizável → só a obrigação necessária | motor já faz a primeira parte; localização fina **não implementada** (MUD-05) |
| DV-06 | **revisar**: dependência bloqueada não muda a testabilidade semântica; indeterminada só se impedir determinar o resultado | **exige código** (MUD-01) |
| DV-07 | **revisar**: referência perdida é causa potencial; não converter todo Critical; não afirmar perda sem origem demonstrada | **exige código** (MUD-02) |
| DV-08 | detalhe técnico ausente não reduz; detalhe exigido pela spec (ex.: HTTP 422) é resultado esperado; lista fixa não basta | **exige código** (MUD-03) |
| DV-09 | checklist sem critério: não aplicável à geração funcional; análise de processo não implementada | já registrado (DV-09) |
| DV-10 | um requisito por cenário Gherkin e um critério por resultado; preservar Given/When/Background, Outline/Examples, parâmetros, Then/And, atomicidade | REQ-27.2 cobre Examples e parâmetros |
| DV-11 | placar só com aprovação humana; reservada inacessível ao agente antes do congelamento | já em vigor |
| DV-01/12/13 | G2-007 v3 (três obrigações sem sobreposição); G2-019 v3 (nome total; sessão e painel como precondições); G2-020 confirmado; G2-040 indeterminada | expectativas revisadas com histórico; o motor ainda rebaixa a parcial as obrigações do critério com qualificador retido (**exige código**, MUD-04) |
| DV-14 | G2-014 inclusivo; G2-042, 043, 045 aprovar; G2-044 justificativa corrigida; G2-046 corrigido (interior verificável, extremos e fora do intervalo pedem esclarecimento) | G2-044 v2 e G2-046 v2 com histórico; regressões de condição suficiente × necessária × necessária e suficiente **exigem código** (MUD-06) |
| DV-15, DV-16, DV-17, D-19, D-21 | confirmar | já implementados (REQ-23, REQ-24, REQ-27) |
| D-20 | rodada 3 como terceira e última | já executada (DEC-14) |

### HD-10 — Confirmar as decisões consolidadas de 03:48 (aprovada: HUM-016, 05/12 04:00 UTC)

Confirmada pelo Tony em 05/12 04:00 UTC (HUM-016), com autorização excepcional da rodada 4
restrita a MUD-01..06. Implementadas com TDD em ca8b1c4 (DEC-15, REQ-28). Os 13 casos dev
indicados na mensagem de 03:48 foram aprovados no Golden com registro HUM-016; os demais
casos dev seguem `proposta_ia`/proposta e os 13 reservados seguem intactos e sem aprovação.

- MUD-01 (DV-06): não forçar `indeterminada` em obrigação bloqueada por dependência.
- MUD-02 (DV-07): `CONVERSAO_SUSPEITA` como causa potencial, preservando Critical independentes.
- MUD-03 (DV-08): detalhe técnico exigido pela spec entra no resultado esperado; decisão não
  baseada só em lista de palavras.
- MUD-04 (DV-01): qualificador retido não rebaixa obrigações independentes.
- MUD-05 (DV-05): localizar a obrigação necessária de um alvo parcialmente liberado.
- MUD-06 (DV-14): distinguir condição suficiente, necessária e necessária e suficiente.

### DEC-15 — Rodada 4 excepcional (05/12, escolha de implementação)

Autorizada pelo Tony em 05/12 04:00 UTC (HUM-016), restrita a MUD-01..06; sem quinta rodada
automática. Motor `decision_rules_version` 0.2.0-m7.4.

1. MUD-01: em `_dependencies`, só `resultado_esperado` troca total/parcial por indeterminada.
2. MUD-02: `conversion_losses` preserva o Critical cujo termo é qualificador vago
   (`_vague_qualifier`) e reescreve a mensagem da conversão como causa potencial.
3. MUD-03: `_DETAIL_CATEGORIES` e `_demanded_literals` em `_check_proposal`; sigla só de
   letras ("API") não conta como valor. Escolha: a categoria do item e a do trecho precisam
   coincidir e o trecho precisa ter literal; sem literal, o detalhe segue dispensável.
4. MUD-04: removido o rebaixamento em `_apply_alerts`. Teste antigo alterado por mudança de
   regra (registrado): `test_causas_raiz_020.py::test_qualificador_vago_fora_do_trecho_fica_retido_e_o_resultado_segue`
   passa a esperar `total` na obrigação independente (o critério continua parcial).
5. MUD-05: `ObligationDependency.reference_excerpt`; `_reference_phrase`, `_content_words`
   (palavras de 4+ letras, prefixo de 5, sem palavras temporais/dêiticas) e `_located`; o
   estado do alvo passa a ser calculado por dependência.
6. MUD-06: `texto.condition_kind`, `Obligation.condition_kind` (`ConditionKind`),
   `test_generator.condition_restrictions` mesclado só na geração (o gate continua com
   `generation_restrictions`) e um parágrafo novo no prompt de geração (o sha256 do prompt
   muda; registrado no congelamento).
7. Achado novo, sem correção (fora do escopo da rodada): OBS-GATE-01, o gate
   `obrigacao_retida` usa todas as chaves de `generation_restrictions`, inclusive
   `propriedade_atomica` e `execucao_condicionada`, que não são obrigação retida.
8. O avaliador do Golden não mudou nesta rodada (16/16 mutações detectadas).

### HD-11 — Pendências depois da rodada 4 (pendente)

Para o Tony, sem decisão tomada por mim: (1) OBS-GATE-01, corrigir o gate `obrigacao_retida`
para contar só obrigação bloqueada ou pendente (P2, conservador hoje); (2) o que da HD-07..HD-09
não foi consolidado na HD-10 (adjudicação dos nove casos de 02:14 além do G2-014, DV-18 e os
demais 20 casos dev ainda sem aprovação humana); (3) revisão das 13 reservadas (D-21). Sem
quinta rodada automática.

