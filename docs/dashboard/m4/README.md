# M4: relatórios detalhados do dashboard do SDQE

Branch `claude/project-thread-4kxgn7`, a partir da `main` com o M3 mergeado (`6b17187`).
Cada submilestone começa por spec e proposta visual, que o Tony aprova antes da implementação.

| Submilestone | Rota | Status |
|---|---|---|
| M4.1 Quality Report | `#/qualidade` | **proposta aguardando aprovação** ([m4.1/proposta.md](m4.1/proposta.md)) |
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
