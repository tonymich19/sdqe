# Documento da revisão do M1 (com alertas)

`indicators.v1-revisao-m1-alertas.json` é saída real do `sdqe indicadores` 0.1.3 (build
6b17187), sem nenhuma edição à mão. Serve para o M4.1 exercitar alertas da spec, que nenhum
outro documento do repositório tem (o simulado do M2 e as demos têm `counts.alerts = 0`).

Como foi gerado (05/12/2026):

1. Cópia de `/mnt/project-files/sdqe-dashboard-m1/revisao-sdqe/` (projeto da revisão da spec do
   M1 pelo SDQE com IA, em 04/12/2026).
2. Na cópia, as execuções posteriores a `20261204T191515Z-7ff461` foram removidas, para que o
   `sdqe indicadores` use essa execução (a rodada de IA com 15 alertas e 3 critérios bloqueados).
3. `sdqe indicadores --saida indicators.v1-revisao-m1-alertas.json` e
   `sdqe indicadores --verificar` ("Integridade: sem violações").

`project.data_origin` é `nao_declarada`, como o núcleo gravou. Só `specification_quality` tem
medida; os demais indicadores vêm `ausente` com `sem_execucao`.
