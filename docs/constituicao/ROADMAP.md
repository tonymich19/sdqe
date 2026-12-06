<!--
Texto transcrito sem alteração de conteúdo da mensagem do Tony de 05/12/2026 18:11 UTC
(seções 2 a 4 da proposta da Constituição). Só foi acrescentada formatação Markdown.
Status: proposta para aprovação.
-->

# SDQE — Roadmap de evolução, visão arquitetural e posicionamento

## 2. Roadmap de evolução

### PRIORIDADE IMEDIATA — HACKATHON

#### P0 — Estabilidade operacional

- Garantir execução completa do fluxo.
- Preservar evidências e resultados.
- Evitar regressões às vésperas do evento.

#### P0 — Human Override

- Permitir contestação de Critical.
- Registrar decisão e justificativa humana.
- Retomar validações parciais.
- Preservar histórico e riscos.

#### P0 — Advisory Mode

Alternativa caso o Human Override não esteja suficientemente estável. O SDQE apresenta resultados e recomendações sem bloquear automaticamente as entregas.

### EVOLUÇÃO FUNCIONAL

#### P1 — Test Specification

- Especificação independente dos testes.
- Rastreabilidade com a especificação do produto.
- Classificação de cenários funcionais e não funcionais.
- Revisão humana.

#### P1 — Test Recommendations

- Recomendações de testes manuais.
- Recomendações de testes exploratórios.
- Sugestões de automação end-to-end.
- Identificação de lacunas de cobertura.

### EVOLUÇÃO ESTRATÉGICA

#### P2 — Decision Calibration

- Redução de falsos positivos.
- Consistência entre execuções.
- Golden Dataset revisado por humanos.
- Separação entre severidade, testabilidade e bloqueio.

#### P2 — Risk-Based Quality Gates

- Integração com CI/CD.
- Aprovação proporcional ao risco.
- Redução progressiva da dependência de validações manuais.
- Autonomia sustentada por evidências.

## 3. Visão arquitetural proposta

Arquitetura conceitual futura do SDQE, não uma representação de funcionalidades já implementadas.

<!-- A mensagem original não trouxe o diagrama desta seção. -->

## 4. Posicionamento do SDQE

A evolução que estamos discutindo consolida quatro pilares:

**Specification First**
Qualidade orientada por requisitos.

**Independent Quality**
Verificação independente do desenvolvedor.

**Evidence-Based Assurance**
Qualidade demonstrada por evidências.

**Human Governance**
Autoridade e supervisão humanas.

---

<!-- Acréscimo autorizado pelo Tony em 05/12/2026 20:44 UTC (pedido 3 da HO-001, docs/human-override/README.md).
O texto acima, transcrito da proposta, não foi alterado. -->

## Acréscimo — Reclassificação humana de severidade (pós Human Override)

Registrada como evolução separada do Human Override, que muda só a decisão de bloqueio
(CONST-002, D-HO-08). Ainda não planejada nem implementada; exige nova decisão do mantenedor.

- **Artigo V:** a reclassificação preserva a classificação original, a justificativa, a autoria e o
  histórico; nenhum agente reclassifica ou simula a aprovação humana; uma exceção autorizada não
  equivale à comprovação de qualidade.
- **Artigo VI:** severidade, testabilidade e decisão de bloqueio continuam dimensões distintas;
  reclassificar a severidade não libera nada por si.
- **Artigo VII:** a severidade original continua visível nos relatórios; um Critical rebaixado
  nunca é mascarado por indicadores agregados.
- **Artigo XI:** a mudança é documentada, com testes e evidências proporcionais ao risco.
- Pré-requisitos: Human Override na `main` e um mecanismo de identidade do responsável mais forte
  que o registro de terminal (D-HO-03 não autentica a pessoa).

---

<!-- Acréscimo de 06/12/2026, diretriz do Tony de 20:52 UTC (CONST-003). O texto acima não foi alterado. -->

## Acréscimo — CI/CD opcional e roadmap do dashboard

- **P2 — Risk-Based Quality Gates:** "Integração com CI/CD" é integração **opcional**. Pelo
  Artigo XII, nenhuma etapa do SDQE depende de pipeline; o gate por risco já roda local
  (`sdqe ciclo --gate-risco`) e os modelos de `exemplos/ci/` são complementares.
- **Dashboard (Quality Investigation Hub):** o roadmap M0–M6, com o M5 reorientado para geração
  local e integrada ao fluxo, fica em `docs/dashboard/ROADMAP.md`.
- **Evoluções futuras, fora do escopo obrigatório:** skill de orquestração (`/sdqe arquivo.md`) e
  Slack MCP com humano no circuito (`docs/dashboard/ROADMAP.md`, seção 7).
