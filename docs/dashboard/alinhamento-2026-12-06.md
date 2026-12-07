# Alinhamento documental — diretriz "Quality Investigation Hub" (06/12/2026)

Resposta à diretriz do Tony de 06/12/2026 20:52 UTC ("SDQE — Alinhamento da Constituição,
especificações e roadmap do Dashboard"), seção 13. Branch `claude/project-thread-4kxgn7`,
PR #22 em rascunho. Nada foi mergeado; a main continua congelada.

## 1. Arquivos analisados

`docs/constituicao/CONSTITUTION.md`, `DECISOES.md`, `ADERENCIA.md`, `ROADMAP.md`;
`docs/hackathon/CONGELAMENTO.md`; `docs/dashboard/m3/requisitos.md` e `entrega.md`;
`docs/dashboard/m4/README.md`, `m4.0/proposta.md`, `m4.0/requisitos.md`, `m4.1/proposta.md`,
`m4.1/requisitos.md`; `docs/design-system/stack.md` e `adaptacao-sdqe.md`; `docs/guia.md`;
`docs/compatibilidade.md`; `docs/decisoes-de-implementacao.md`; `frontend/scripts/build.mjs` e
`dados.mjs`; `src/sdqe/cli.py` (comando `indicadores`); a memória do projeto sobre M0–M4.

## 2. Arquivos alterados ou criados

| Arquivo | Mudança |
| --- | --- |
| `docs/constituicao/CONSTITUTION.md` | 1.0.0 → 1.1.0: complementos dos Arts. V, VII e X; Arts. XII, XIII e XIV novos |
| `docs/constituicao/DECISOES.md` | CONST-003 |
| `docs/constituicao/ADERENCIA.md` | §6: mapa dos princípios 3.1–3.7 × texto 1.0.0 × situação real |
| `docs/constituicao/ROADMAP.md` | acréscimo: CI/CD opcional no P2, ponteiro para o roadmap do dashboard e evoluções futuras |
| `docs/dashboard/ROADMAP.md` (novo) | posicionamento, estado real M0–M6, escopo de M4.0–M4.6, transversais, generalização, M5, M6, dependências, futuras, metodologia |
| `docs/dashboard/DECISOES.md` (novo) | D-DASH-01 a D-DASH-12 |
| `docs/dashboard/m5/requisitos.md` (novo) | spec do M5: RF-001 a RF-008, CA-001 a CA-025 |
| `docs/dashboard/m5/revisao-sdqe/` (novo) | projeto da revisão da spec do M5 pelo SDQE |
| `docs/dashboard/m6/plano-validacao.md` (novo) | plano do M6 |
| `docs/dashboard/m4/README.md` | posicionamento, estado real do M4.0, regra de continuidade da seção 11 |
| `docs/design-system/stack.md` | linha do M5 no roteiro |
| `docs/guia.md` | seção "Dashboard (painel)" e item de segurança sobre o conteúdo do dashboard |
| `docs/pendencias/id-do-problema-do-motor.md` (novo) | defeito pré-existente achado no M4.0 |

## 3. Princípios constitucionais adicionados ou complementados

Ver `docs/constituicao/DECISOES.md` (CONST-003) e `ADERENCIA.md` §6. Resumo: 3.1 e 3.6 → Art. XII;
3.2 → Art. XIII; 3.3 → Art. XIV; 3.4 → complemento do Art. VII; 3.5 → complemento do Art. V; 3.7
→ complemento do Art. X. Linhas que já estavam no texto 1.0.0 não foram repetidas.

## 4. Decisões existentes preservadas

Constituição 1.0.0 inteira (nenhuma linha removida ou reescrita), CONST-001 e CONST-002; Human
Override (D-HO-01..08, reclassificação só informativa); regras do dashboard do M0 (N/A ≠ 0%, sem
pontuação sem evidência, cobertura ≠ conformidade, falha crítica não mascarada); M2 (Design
System, offline, CSP, sem CDN no painel); M3 (Overview aprovado, avisos de integridade, "Possível
lacuna nos testes"); M4.0 (D-M40-01..05 e os 10 ajustes); congelamento da main; Art. V do
CONGELAMENTO (agente não roda `decidir --confirmar`, `aprovar` etc.).

## 5. Especificações atualizadas

- `docs/dashboard/m5/requisitos.md` (nova).
- `docs/dashboard/m4/m4.0/requisitos.md` v2 (escrita antes da diretriz, já cobre os requisitos
  fundamentais do M4.0 da seção 4; a v3 trata os alertas da revisão com IA, item 10).
- `docs/dashboard/m4/m4.1/requisitos.md` já tem as três dimensões pedidas (Specification Quality,
  Specification Compliance, Code Mutation); a v2 dela vem depois do M4.0, como planejado.
- Escopo de M4.2 a M4.6 fixado em `docs/dashboard/ROADMAP.md` §3; cada um ganha spec própria antes
  da implementação.

## 6. Critérios de aceitação novos ou modificados

- M5: CA-001 a CA-025 (novos), cobrindo todos os itens mínimos da seção 7.8: geração local (CA-001),
  sem CI/CD nem PR (CA-021), reutilização dos artefatos (CA-003, CA-004), indicadores e gate sem
  mudança (CA-007, CA-008), aprovadas, reprovadas e incompletas (CA-008, CA-010, CA-018), offline
  (CA-020), dados ausentes (CA-009), erros de geração (CA-011 a CA-014), caminho do relatório
  (CA-001, CA-016), pessoas e ferramentas (CA-022, CA-023), sem publicação e com aviso (CA-021,
  CA-024, CA-025).
- M4.0: CA-110 a CA-146 da spec v2 (06/12, antes da diretriz).

## 7. Roadmap atualizado

`docs/dashboard/ROADMAP.md` §2 (estado real) e §4–§7. O M4.0 aparece como **não concluído**.

## 8. Dependências e ordem de implementação

M4.0 → M4.1 (com o grupo "Tabelas, filtros e painel lateral" do catálogo, D-04) → M4.2 a M4.6 →
M5 → M6. Detalhe em `docs/dashboard/ROADMAP.md` §6.

## 9. Contradições identificadas e resolvidas

| Contradição | Resolução |
| --- | --- |
| A Constituição diz que só muda com aprovação explícita; a diretriz pede as mudanças | A própria diretriz é a aprovação para os itens da seção 3 (CONST-003); nada além deles foi mudado |
| A diretriz nomeia a empresa no princípio 3.1; o repositório é público e não a nomeia, e a seção 12 pede não expor informações internas | Texto genérico ("organização em que o SDQE é aplicado e validado"), registrado como D-DASH-10 e reversível |
| O roadmap da Constituição põe "Integração com CI/CD" no P2; o Art. XII diz que CI/CD é opcional | Acréscimo no `ROADMAP.md`: integração opcional; o gate por risco já roda local |
| Art. X fixa o Claude CLI; 3.1 pede independência de provedor de IA | Independência é princípio de arquitetura; o único provedor implementado e validado é o Claude CLI (registrado em `ADERENCIA.md` §6 como Parcial, sem declarar suporte a outros) |
| `docs/design-system/stack.md` previa o M5 só como empacotamento e `sdqe painel`; a diretriz acrescenta geração integrada | Linha do M5 atualizada; geração integrada por opção explícita (D-DASH-06) para não mudar comandos existentes em silêncio |
| M4: cada etapa "aprovada pelo Tony antes da implementação" × seção 11 (continuidade sem aprovação individual) | Continuidade sem nova aprovação para etapas já autorizadas; escopo novo, decisão irreversível ou contradição real continuam indo ao Tony (`m4/README.md`) |

## 10. Limitações e pendências reais

- M4.0 não concluído: faltam spec v3 (alertas da revisão com IA), validador do painel e Overview com
  1.0 e 1.1, demos com `--verificar`, testes de volume, documento de riscos de exposição,
  `docs/indicadores-detalhe.md` e exemplos reais enriquecidos.
- Revisão com IA da spec M4.0 v2 (06/12, Windows do Tony, Claude CLI 2.1.336, isolada, 1 chamada,
  US$ 0,4963 estimado): 3 Critical, 13 Warning, 2 Info. Os 3 Critical são reais e de redação
  (CA-129 cita critérios de outra spec; CA-145 não identifica as referências visuais); os Warnings
  pedem critérios para regras já descritas. Serão tratados na v3. 40 `semantic_problems`, quase
  todos `obrigacao_sem_resultado` em critérios com várias afirmações, que é limitação conhecida da
  decomposição em obrigações.
- Pendência nova do núcleo (pré-existente desde a 1.0): item de problema Critical do motor gera
  `id_inexistente` e impede `sdqe indicadores` de gravar o documento
  (`docs/pendencias/id-do-problema-do-motor.md`). Não afeta as demos sem IA; pode afetar uma
  execução com IA que produza problema Critical.
- Specs do M5 e do M6 sem revisão semântica com IA; só estrutural.
- Tecnologias além de Python e TypeScript não validadas.

## 11. Evidências das validações executadas

- `scripts/verificar.sh` (ruff, mypy, rastreabilidade, pytest com cobertura) verde no commit
  `7e84bd9`: cobertura total 94,04%.
- Equivalência 1.0 × 1.1: 5 cenários congelados (demo Python com ciclo, mutar, mutar-spec e
  mudança de spec; demo TS; revisão do M1 com 15 alertas) iguais campo a campo na projeção 1.0.
- Revisão estrutural pelo SDQE (`sdqe analisar --sem-ia`): M4.0 v2 0/0/0 (37 critérios);
  M5 v1 0/0/0 (8 requisitos, 25 critérios).
- Revisão semântica com IA da M4.0 v2: execução `20261206T205039Z-799d4a` no Windows do Tony.

## 12. Branch e Pull Request

Branch `claude/project-thread-4kxgn7`, PR #22 em rascunho
(https://github.com/tonymich19/sdqe/pull/22). Sem merge, tag ou release.
