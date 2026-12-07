# M4: relatórios detalhados do dashboard do SDQE

O dashboard é uma Central de Investigação de Qualidade (Quality Investigation Hub): o escopo de
cada relatório, os requisitos transversais e a generalização estão em
[../ROADMAP.md](../ROADMAP.md) (seção 3), alinhados à diretriz do Tony de 06/12/2026 20:52 UTC.

Branch `claude/project-thread-4kxgn7`. A main está congelada até o fim do hackathon (07/12/2026): o M4 segue em branch e PR em rascunho.
Cada submilestone começa por spec, proposta visual e plano de testes. Pela seção 11 da diretriz de
06/12/2026, a continuidade entre etapas já autorizadas não pede nova aprovação individual; mudança
significativa de escopo, decisão irreversível ou contradição real continuam indo ao Tony.

| Submilestone | Rota | Status |
|---|---|---|
| M4.0 Enriquecimento do contrato (`indicators` 1.1) | — | proposta e D-M40-01..05 aprovadas (06/12 20:35); spec v2 ([m4.0/requisitos.md](m4.0/requisitos.md)); núcleo 1.1 implementado na branch; painel 1.0/1.1, volume e riscos em andamento |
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
próprio SDQE. Núcleo e contrato `indicators.v1` só mudam com autorização do Tony (a 1.1 do M4.0
está autorizada).
