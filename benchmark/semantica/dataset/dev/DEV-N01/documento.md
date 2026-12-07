# Agendamento de consultas — clínica multiprofissional

Origem: documento novo escrito para o benchmark (rascunho IA, revisão humana pendente).

## RF-001 — Marcar consulta

O paciente marca uma consulta escolhendo profissional, data e horário livre.

### Critérios de aceitação
- CA-001: Ao confirmar um horário livre, a consulta deve ser criada com status "Agendada" e o horário deve deixar de aparecer como livre.
- CA-002: A consulta só pode ser marcada com no mínimo 2 horas e no máximo 60 dias de antecedência.
- CA-003: Se o paciente já tiver consulta com o mesmo profissional no mesmo dia, a nova marcação deve ser recusada com a mensagem "Você já tem consulta com este profissional neste dia".
- CA-004: Pacientes com cadastro incompleto não podem marcar consulta, exceto retornos, salvo se o retorno for com outro profissional.
- CA-005: O sistema deve exibir os horários livres de forma organizada.

## RF-002 — Cancelar consulta

### Critérios de aceitação
- CA-006: O paciente pode cancelar uma consulta "Agendada" até 24 horas antes do horário; o status deve mudar para "Cancelada" e o horário deve voltar a aparecer como livre.
- CA-007: Cancelamentos com menos de 24 horas de antecedência devem ser recusados.
- CA-008: O paciente pode cancelar uma consulta "Agendada" a qualquer momento antes do horário, sem custo.
- CA-009: Depois de três cancelamentos no mesmo mês, o paciente fica com marcação suspensa.

## RF-003 — Convênio

### Critérios de aceitação
- CA-010: Consultas por convênio exigem número de carteirinha válido e plano ativo, ou guia de autorização emitida pelo convênio.
- CA-011: O valor da coparticipação deve ser exibido antes da confirmação, em reais.
- CA-012: Consultas particulares devem ter o valor cobrado conforme a tabela vigente.

## RF-004 — Lembretes

### Critérios de aceitação
- CA-013: Um lembrete deve ser enviado ao paciente antes da consulta.
- CA-014: Se o paciente responder "NÃO" ao lembrete, a consulta deve ser cancelada e o horário liberado.

## RF-005 — Fila de espera

### Critérios de aceitação
- CA-015: Quando um horário for liberado, o primeiro paciente da fila de espera daquele profissional deve ser avisado e ter 30 minutos para aceitar; se não aceitar nesse prazo, o próximo da fila deve ser avisado.
- CA-016: A fila de espera aceita no máximo 10 pacientes por profissional e por dia.
