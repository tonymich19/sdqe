# Human Override (P0/P1 do roadmap) — spec e decisões de desenho

**Status:** D-HO-01 a D-HO-09 aprovadas pelo Tony em 05/12/2026 20:44 UTC (HO-001). A revisão
da spec v2 pelo SDQE foi satisfatória e a implementação foi feita com TDD (ver `EVIDENCIAS.md`).
Aguarda a revisão do Tony; sem merge (Constituição, Artigo XI: decisões arquiteturais
relevantes são documentadas; nenhum agente simula aprovação humana).

**Base:** `main` em `791af5f` (Constituição 1.0.0 aprovada, CONST-001; C-1 decidida, CONST-002).
**Branch:** `claude/project-thread-txt5bn`, PR em rascunho. Não entra na `main` antes do
hackathon de 07/12/2026 sem autorização explícita do Tony.

## Fluxo pedido (ROADMAP, P0 — Human Override)

1. Contestar um Critical.
2. Registrar a decisão e a justificativa humanas.
3. Retomar as validações parciais.
4. Preservar o histórico e os riscos.

## O que já existe na `main` (vindo da 0.2.0)

- `sdqe decidir PERGUNTA --versao V --obrigacao OB=liberado|bloqueado --por P [--nota]`
  (`src/sdqe/cli.py`, `src/sdqe/semantica/reuso.py`). A decisão fica presa à versão da pergunta e à
  chave completa do critério, e no ciclo seguinte as obrigações liberadas recebem testes. Isso já
  cobre os passos 1 e 3, e a severidade original não é alterada.
- Lacunas (ADERENCIA.md, Art. V e C-2): justificativa opcional; `--por` é texto livre e nada
  distingue um ato humano de um processo; a liberação aparece só como `decision_origin =
  "reaproveitada"` e conta como cobertura normal; não há como listar o histórico.

## Decisões de desenho (versão 2, com os ajustes do Tony de 05/12/2026 20:40 UTC)

Tony escolheu "aprovar com ajustes" e pediu: (1) D-HO-03 não pode ser apresentada como garantia
de que o ato é humano, porque agentes também operam pseudoterminais; (2) D-HO-06 mantém que
critério liberado por exceção não conta como cobertura; (3) D-HO-07 distingue explicitamente
aprovação integral de aprovação com exceções, inclusive nos relatórios e no Quality Gate.
As nove decisões abaixo foram aprovadas em 05/12/2026 20:44 UTC (registro HO-001 no fim deste arquivo).

### D-HO-01 — Onde fica a contestação
Estender o `sdqe decidir` já existente, sem comando novo de contestação. A contestação usa o
mesmo log (`.sdqe/decisoes-humanas.jsonl`), a mesma pergunta versionada e a mesma chave de
reaproveitamento. Ganha `--justificativa` e `--confirmar DH-…`. Spec: RF-001.

### D-HO-02 — Justificativa obrigatória
`--justificativa` é obrigatória em toda liberação (`OB=liberado`) de obrigação que a análise
deixou `bloqueado` ou `pendente_revisao`, com pelo menos um caractere que não seja espaço. Manter
bloqueado não exige. `--nota` continua como referência opcional. A linha grava a justificativa e,
por obrigação, `original_decision`, `original_severity` e `alert_ids`. Spec: RF-001, CA-001..006,
CA-028..030.

### D-HO-03 — Registro da origem do ato (sem garantia de autenticidade)
O SDQE grava `origin`. Vale `terminal_interativo` só quando stdin e stdout são terminal e a pessoa
digita o ID da pergunta; fora disso, `nao_interativo`, e a decisão fica `nao_confirmada`: gravada,
mas sem efeito, até `sdqe decidir --confirmar DH-…` num terminal. Nenhuma opção nem variável de
ambiente força a origem.

**Limitação, declarada na ajuda do comando, no guia e nos relatórios:** isso é uma barreira
contra o uso automático acidental, **não** uma prova de que uma pessoa agiu. Um agente pode abrir
um pseudoterminal e digitar a confirmação. O campo `origin` descreve o canal do ato, nunca a
identidade de quem o praticou, e `--por` continua sendo texto declarado. Nenhum texto do SDQE
chama a decisão de "autenticada" ou "verificada". A proteção real contra simulação continua sendo
de processo (Art. V): agentes do projeto não rodam `decidir` nem `--confirmar`. Autenticação de
verdade (por exemplo, commit assinado ou aprovação no GitHub) fica fora desta entrega.
Spec: RF-002, CA-007..012, CA-031..032.

### D-HO-04 — Decisões gravadas antes desta versão
Linhas sem `origin` passam a valer como `nao_confirmada` e precisam de `--confirmar` para voltar a
ter efeito. Muda o comportamento de quem já usou `sdqe decidir` na `main` (desde 05/12, PR #7).
Spec: CA-012.

### D-HO-05 — Marca de exceção na análise
A obrigação liberada por pessoa quando a análise não a liberou ganha `override` (`decision_id`,
`by`, `on`, `justification`, `origin`, `original_decision`, `original_severity`); o critério ganha
`override_obligations`. Severidade, alertas e a pergunta (respondida) não mudam (CONST-002). Se a
chave do critério muda, a exceção expira e aparece como "exceção expirada" no resumo. Decisão mais
abaixo no arquivo prevalece (revogar = `OB=bloqueado`). Mudança aditiva: `analysis.json` 1.2 → 1.3.
Spec: RF-003, CA-013..017, CA-033.

### D-HO-06 — Exceção não conta como cobertura (mantida)
Critério com override leva `exception: true` no `coverage.json`, continua elegível (no
denominador da Requirement Coverage) e **nunca** entra no numerador, mesmo com todos os testes
passando. No `indicators.v1`: `counts.exception`, motivo `excecao_humana`, classificação nunca
"adequado"; na Specification Compliance, nunca "conforme" (no máximo "indicio_conformidade" com
`excecao_humana`). Falhas de teste desses critérios contam como falhas. O Critical continua
contando na Specification Quality ("critico"). Spec: RF-004, RF-005, CA-018..022, CA-034.

### D-HO-07 — Aprovação integral × aprovação com exceções
Novo status do Quality Gate: `aprovado_com_excecoes` (código 0) no perfil padrão, quando o único
motivo é `excecao_humana`. `aprovado` fica reservado para execução completa sem nenhum motivo. No
perfil oficial (`--exigir-oficial`), exceção reprova (código 1, `reprovado`). O mesmo status
aparece no `manifest.json`, no resumo do terminal ("Quality Gate: aprovado com exceções" + os
critérios), no indicador `quality_gate` do `indicators.v1` e no painel, com rótulo e visual
próprios, diferentes de "Aprovado". Para quem usa só o código de saída, 0 continua 0: a
distinção está no status e no resumo. **Contrato:** o enum `status` do gate muda em `run.v1`
e `indicators.v1`; o painel valida o schema de forma estrita, então o PR regenera o validador e
o mapa `GATE` do frontend (um documento novo não abre num painel antigo). Spec: RF-005,
CA-023, CA-024, CA-036, CA-037.
`excecao_humana` nunca esconde outro motivo: com `critical_bloqueio`, `obrigacao_retida` ou
falha de teste, o gate continua `reprovado`. O modelo consultivo de CI hoje traduz o código 0
como "aprovado"; depois do evento ele passa a ler `quality_gate.status` do manifest (a `main`
não muda antes). Código de saída novo (por exemplo 3) foi descartado: 0/1/2 são contrato de CI.

### D-HO-08 — Escopo
Só o Critical semântico por obrigação, que já tem pergunta. Ficam fora: Critical estrutural do
requisito inteiro, `achado_critical` de conflito entre fontes, reclassificação de severidade
(ato separado, exige nova decisão pela CONST-002) e telas novas do dashboard além do estado do
gate (o detalhe das exceções fica para o M4). Spec: RF-006 (só histórico e resumo), CA-025..027,
CA-035.

### D-HO-09 — Entrada na `main` e versão do hackathon
Branch própria, PR em rascunho, TDD, sem merge, tag ou release até ordem explícita do Tony; a
`main` (`791af5f`, ensaio geral do PR #12 e modo consultivo dos PRs #11 e #13) fica intocada para o
evento de 07/12. Recomendação: mergear só depois do hackathon.

### Risco de entrar na `main` antes do hackathon

A mudança toca o núcleo (`cli.py`, `semantica/reuso.py`, `spec_analyzer.py`,
`coverage_impact.py`, `pipeline.py`, `indicadores/`), três contratos (`analysis.json`,
`coverage.json`, `indicators.v1`) e o enum do gate (`run.v1`, painel). Um merge agora invalida o
ensaio geral: seria preciso repetir o `verificar.sh`, o build do painel e o ensaio com IA real no
Windows antes de segunda. A D-HO-04 também muda o comportamento de quem já usou `sdqe decidir`.

## Advisory Mode sem mexer no núcleo (pergunta de 05/12 20:40 UTC)

Sim, a `main` atual já tem. É o modo consultivo pelo CI (PRs #11 e #13), sem mudança no núcleo:
`exemplos/ci/sdqe-consultivo.yml` roda `sdqe ciclo --sem-ia`, captura o código real (0, 1 ou 2),
publica aviso, resumo e `.sdqe/runs/` como artefato, e o job nunca barra. Guia em
`docs/constituicao/MODO-CONSULTIVO.md`. Rodou no Actions em 05/12 20:18 UTC (job verde, aviso
código 1, artefato publicado). Localmente, o mesmo efeito vem de tratar o código de saída
(`sdqe ciclo ...; echo $?`) sem usar o resultado como gate. Não existe flag `--consultivo` no CLI;
o `diagnosticar --avisar` é só para o diagnóstico de isolamento.

## Revisão da spec pelo SDQE

- v1 (27 critérios), estrutural: 0 alertas. Com IA real (Windows, `claude-opus-5-5`, execução
  `20261205T203550Z-5296cf`, US$ 0,63): 3 Critical, 14 Warning, 1 Info. Os Critical pediam a
  definição de "critério elegível", "evidência revisada" e "revisão das asserções".
- v2 (45 critérios): definições do M1 trazidas para o RF-005, textos exatos das linhas do resumo,
  critérios para `pendente_revisao`, `--confirmar` recusado, ajuda "não autentica", mudança de
  configuração, resumo do `ciclo`, formato do `sdqe excecoes`, sequências fechadas no CA-027 e o
  status `aprovado_com_excecoes`. Estrutural: 0 alertas. Com IA real (execução
  `20261205T204133Z-c7661a`, commit `c6e8fcd`, 37 critérios, US$ 0,85): **0 Critical**, 9 Warning,
  2 Info, nenhum critério bloqueado, nenhum esclarecimento pedido.
- v3 (46 critérios): pedidos da HO-001 (CA-040..045) e correção dos 9 Warning e 2 Info da v2
  (conteúdo da linha do CA-004, `--confirmar` com ID inexistente/confirmado/expirado (CA-046),
  CA-014 com `blocked_criteria` e `obrigacao_retida`, configuração normalizada, regra da
  Specification Quality citada, CA-024 nos três lugares, ordem e data do `sdqe excecoes`, o que
  N conta, IA fixa no CA-027, contradição do CA-009, rótulo exato do painel).
  Observação da v2: o motivo `critical_bloqueio` do gate também cobre critérios
  `pendente_revisao` sem Critical (comportamento atual da `main`); fica como risco residual.

## Spec

`requisitos.md` (RF-001 a RF-006, CA-001 a CA-046), no formato que o próprio SDQE analisa.
Revisões do SDQE em `revisao-sdqe/`.

## Registro de decisões humanas

### HO-001 — D-HO-01..09 aprovadas, com condições (05/12/2026 20:44 UTC)

Mensagem do Tony no thread do projeto. Aprovou as nove decisões, condicionando o início da
implementação à conclusão satisfatória da revisão da spec v2, e pediu:

1. **D-HO-05:** mudança semântica relevante invalida a exceção mesmo com o mesmo ID de critério.
   Atendido na spec (RF-003, CA-040..044): a chave é calculada sobre o conteúdo (texto do
   critério, descrição do requisito, texto das dependências obrigatórias, trechos das obrigações,
   fontes, configuração, versões e modelo) e a versão da pergunta; só a diferença de espaços em
   branco não invalida. Limite: texto da spec fora do requisito (introdução, glossário solto) não
   entra na chave; ver riscos residuais no PR.
2. **D-HO-07:** testar a propagação de `aprovado_com_excecoes` em todos os consumidores, sem
   nunca virar aprovação integral. Atendido na spec (CA-045): código de saída, manifest, resumo,
   `indicators.v1`, `sdqe indicadores --verificar`, painel e o modelo de CI consultivo.
3. **D-HO-08:** reclassificação humana de severidade registrada no roadmap e vinculada à
   Constituição. Atendido em `docs/constituicao/ROADMAP.md` (acréscimo marcado, Arts. V, VI e XI).
4. Documentar o Advisory Mode existente como contingência do hackathon, com limitações e
   instruções. Atendido em `docs/constituicao/MODO-CONSULTIVO.md`, seção "Contingência para o
   hackathon".

Condições que continuam valendo: TDD na branch do PR #15; `main` e versão validada para o
hackathon preservadas; sem merge, publicação ou tag sem autorização explícita do Tony.
