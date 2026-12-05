# Human Override (P0/P1 do roadmap) — spec e decisões de desenho

**Status:** proposta. Nada aqui foi implementado. A implementação começa depois que o Tony
aprovar as decisões D-HO-01 a D-HO-09 (Constituição, Artigo XI: decisões arquiteturais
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

## Decisões de desenho para o Tony

| # | Decisão | Recomendação | Alternativa |
|---|---|---|---|
| D-HO-01 | Onde fica a contestação | Estender o `sdqe decidir` (mesmo log, mesma chave de reaproveitamento). | Comando novo `sdqe contestar`. |
| D-HO-02 | Justificativa | `--justificativa` obrigatória em toda liberação (`OB=liberado`); manter bloqueado não exige. `--nota` continua como referência opcional. | Obrigatória só quando a obrigação tem Critical. |
| D-HO-03 | Origem do ato humano (C-2) | Registrar `origin`. Só vale `terminal_interativo` quando stdin e stdout são terminal **e** a pessoa digita o ID da pergunta. Fora disso, a decisão é gravada como `nao_confirmada` e **não libera nada** até `sdqe decidir --confirmar DH-…` num terminal. Nenhuma opção ou variável de ambiente força a origem. Limitação declarada: isso identifica um ato em terminal, **não autentica** a pessoa. | Aceitar qualquer origem e só marcar `nao_interativo` (liberaria mesmo sem confirmação). |
| D-HO-04 | Decisões já gravadas sem `origin` | Tratadas como `nao_confirmada`: precisam de `--confirmar` para voltar a valer. | Manter valendo como antes, marcadas `nao_declarada`. |
| D-HO-05 | Marca de exceção | Registro `override` na obrigação (`decision_id`, `by`, `on`, `justification`, `origin`, `original_decision`, `original_severity`) e `override_obligations` no critério. Mudança **aditiva** no `analysis.json` (schema 1.2 → 1.3). Severidade, alertas e pergunta respondida ficam como estão (CONST-002). | Só `decision_origin = "excecao_humana"`, sem detalhes. |
| D-HO-06 | Exceção ≠ comprovação (Art. V) | No `coverage.json`, critério com override leva `exception: true`, fica no denominador da Requirement Coverage e **nunca** no numerador. No `indicators.v1`: `counts.exception`, motivo `excecao_humana` (classificação nunca "adequado") e, na conformidade, nunca "conforme" (no máximo "indicio_conformidade"). Falhas de teste continuam contando como falhas. Mudança aditiva no `coverage.json` e no `indicators.v1`. | Tirar o critério com exceção do denominador (como N/A). |
| D-HO-07 | Quality Gate | Perfil padrão: motivo `excecao_humana` visível no manifest, que **não reprova sozinho** (a pessoa assumiu o risco). Perfil oficial (`--exigir-oficial`): reprova, código 1. O Critical continua contando na Specification Quality ("critico"). | Reprovar sempre (código 1) enquanto houver exceção. |
| D-HO-08 | Escopo desta entrega | Só o Critical semântico por obrigação, que já tem pergunta. Fora: Critical estrutural do requisito inteiro, `achado_critical` de conflito entre fontes, reclassificação de severidade (ato separado, nova decisão, CONST-002) e exibição no dashboard (fica para o M4). | Incluir o Critical estrutural. |
| D-HO-09 | Entrada na `main` | PR em rascunho até depois de 07/12; merge só com ordem do Tony. | Mergear antes do evento (risco abaixo). |

### Risco de entrar na `main` antes do hackathon

A mudança toca o núcleo (`cli.py`, `semantica/reuso.py`, `spec_analyzer.py`,
`coverage_impact.py`, `pipeline.py`) e três contratos (`analysis.json`, `coverage.json`,
`indicators.v1`, todos de forma aditiva). A `main` acabou de passar pelo ensaio geral (PR #12) e
pelo modo consultivo no Actions (PR #13). Um merge agora invalida esse ensaio: seria preciso
repetir o `verificar.sh` completo e o ensaio com IA real no Windows antes de segunda. A D-HO-04
também muda o comportamento de quem já usou `sdqe decidir`. Por isso a recomendação é não
mergear antes do evento.

## Spec

`requisitos.md` (RF-001 a RF-006, CA-001 a CA-027), no formato que o próprio SDQE analisa.
Revisões do SDQE em `revisao-sdqe/`.
