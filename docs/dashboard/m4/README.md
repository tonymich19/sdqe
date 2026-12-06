# M4: relatórios detalhados do dashboard do SDQE

Branch `claude/project-thread-4kxgn7`. A main está congelada até o fim do hackathon (07/12/2026): o M4 segue em branch e PR em rascunho.
Cada submilestone começa por spec e proposta visual, que o Tony aprova antes da implementação.

| Submilestone | Rota | Status |
|---|---|---|
| M4.0 Enriquecimento do contrato (`indicators` 1.1) | — | **proposta aguardando aprovação** ([m4.0/proposta.md](m4.0/proposta.md)) |
| M4.1 Quality Report | `#/qualidade` | proposta v1 sobre o contrato 1.0 ([m4.1/proposta.md](m4.1/proposta.md)); D-04 aprovada; v2 depois do M4.0 |
| M4.2 Traceability Matrix | `#/rastreabilidade` | não iniciado |
| M4.3 Test Execution Report | `#/execucao` | não iniciado |
| M4.4 Specification Mutation Report | `#/mutacao-spec` | não iniciado |
| M4.5 Change Impact Report | `#/impacto` | não iniciado |
| M4.6 Quality Gate Report | `#/quality-gate` | não iniciado |

Regras que valem para todos: só o Design System aprovado no M2 e os componentes do M3; o
Overview aprovado não muda; tudo offline em `file://`; o painel não recalcula indicadores nem
decisões do Quality Gate; nada de dados, históricos ou evidências inventados; ausência é N/A
com motivo; origem simulada sempre marcada; avisos de integridade referencial preservados;
limitações do contrato identificadas antes de implementar; SDD, TDD e revisão das specs pelo
próprio SDQE. Núcleo e contrato `indicators.v1` só mudam com autorização do Tony.
