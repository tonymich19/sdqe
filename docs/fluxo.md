# Fluxo de trabalho com o SDQE

**Data:** 04/12/2026. Pedido do Tony. O PRD é **opcional** (correção do Tony em 04/12/2026).

```mermaid
flowchart TD
    A([Início]) --> P{O projeto tem PRD?}
    P -- Sim --> B[Planning: o time recebe o PRD]
    B --> C["SDQE analisa o PRD e faz perguntas concretas,<br/>cada uma com o trecho e a linha que a motivaram<br/>(sdqe prd)"]
    C --> D{A regra necessária<br/>está clara no PRD?}
    D -- Não --> E[O time confirma com a pessoa responsável]
    E --> F["Registra a resposta no PRD ou numa decisão vinculada<br/>(DEC-xxx com Responsável e Resposta)"]
    F --> C
    D -- Sim --> G[A IA do time escreve a parte correspondente da spec]
    P -- Não --> G
    G --> H["SDQE valida a spec: estrutura, clareza, consistência e testabilidade<br/>Com PRD: compara com o PRD (omissão, contradição, acréscimo sem respaldo)<br/>Sem PRD: comparação 'não aplicável'"]
    H --> I{Spec clara<br/>e coerente?}
    I -- "Critical num critério" --> J["Encaminha só esse critério para esclarecimento<br/>e corrige a parte afetada"]
    J --> H
    I -- "Critérios liberados<br/>(os demais seguem)" --> K[Agentes do time implementam com base na spec]
    I -- "Critérios liberados" --> L["SDQE gera, só da spec validada,<br/>testes automáticos e roteiros manuais<br/>e propõe a classificação com motivo e dependências"]
    L --> M{"Pessoa designada aprova<br/>ou ajusta a classificação<br/>(sdqe aprovar)"}
    M -- Ajustar --> L
    M -- Aprovar --> N[Código testável e classificação aprovada]
    K --> N
    N --> O{Tipo de teste}
    O -- Automático --> Q[SDQE executa]
    O -- Manual --> R[Pessoa executa e registra resultado e evidência no roteiro]
    Q --> S["Resultados separados por tipo<br/>+ origem provável de cada falha (código, spec ou teste)"]
    R --> S
    S -- "Mudança no PRD ou na spec" --> H
```

## Etapas, comandos e agentes

Os cinco agentes continuam os mesmos. Cada etapa nova cabe na responsabilidade de um deles.

| Etapa | O que acontece | Comando | Agente |
| --- | --- | --- | --- |
| 1. Planning e PRD (opcional) | Perguntas concretas sobre informação ausente, ambígua ou contraditória. Cada pergunta traz o trecho literal e a linha. Pergunta sem trecho verificável é descartada. | `sdqe prd` | 1. Analisador da Especificação |
| 2. Esclarecimento antes da spec | Uma regra com pergunta `Critical` aberta fica `pendente`. A spec que a citar recebe `Critical` (`ESCRITA_ANTES_DO_ESCLARECIMENTO`). As regras claras seguem. O SDQE só lê as respostas e nunca as escreve. | `sdqe prd` | 1 |
| 3. Escrita da spec | A IA do time escreve a parte da spec, com a seção opcional `### Origem no PRD`. O SDQE não gera testes nessa etapa. | (fora do SDQE) | — |
| 4. Validação da spec | Estrutura, clareza e testabilidade. Com PRD, há também a comparação com o PRD, com o trecho conferido. Um `Critical` bloqueia só o critério afetado, que vai para a lista de esclarecimentos. Sem PRD, a comparação fica `nao_aplicavel` e não bloqueia nada. | `sdqe ciclo` / `sdqe analisar` | 1 |
| 5. Implementação e geração | Testes automáticos e roteiros manuais saem só dos critérios validados da spec. O PRD nunca entra no pedido ao gerador. | `sdqe ciclo` | 2. Gerador de Testes |
| 6. Aprovação humana | A proposta automático/manual traz motivo e dependências. Uma pessoa designada aprova ou corrige, e a correção exige motivo. O registro guarda quem, quando, a proposta e a decisão. Se o critério mudar, a aprovação expira. | `sdqe aprovar` | 2 (proposta), 4 (situação) |
| 7. Execução e retorno | Os testes automáticos rodam. Os manuais são lidos do roteiro preenchido e só valem com resultado observado, evidência e executor. A cobertura automática e os cenários manuais aparecem separados. Cada falha recebe uma origem provável e a lista do que verificar de novo. Mudanças no PRD ou na spec marcam os critérios atingidos para revalidação. | `sdqe ciclo` | 3 (execução), 4 (cobertura, origem, impacto) |

## Formatos

PRD (`prd.path`):

```markdown
## RN-002 — Frete grátis
Clientes cadastrados com pedido de pelo menos 100 têm frete grátis.
```

Decisão vinculada (`prd.decisions`), escrita pelo time depois de falar com a pessoa responsável. **[04/12, pedido do Tony]** A decisão só responde a pergunta se citar o ID, a regra e a versão que o `sdqe prd` mostra ao lado da pergunta. Se qualquer um dos três não conferir, a pergunta continua aberta e o SDQE avisa `vinculo_nao_confere`. A versão muda quando a regra, o texto da regra, a pergunta ou o trecho mudam; assim, uma decisão antiga nunca responde a uma pergunta nova que reutilizou o mesmo ID. Uma decisão só com `Regra` (sem `Pergunta`) serve apenas de contexto.

```markdown
## DEC-001 — Moeda do mínimo
- Pergunta: PQ-RN-002-01
- Regra: RN-002
- Versão: 3f2a9c1d0b7e
- Responsável: Maria (Produto)
- Data: 2026-12-04
- Resposta: o mínimo é 100 reais; pedidos em outra moeda são convertidos.
```

Origem na spec (opcional, só faz sentido com PRD):

```markdown
### Origem no PRD
- RN-002
```

Roteiro manual (`testes-manuais/CA-004.md`, gerado). A pessoa preenche a seção final:

```markdown
## Execução (preenchida por quem executa)
- Situação: passou            (pendente | passou | falhou)
- Resultado observado: frete de 15 cobrado
- Evidência: captura-ca-004.png
- Executado por: Ana (QA)
- Data: 2026-12-04
```

Configuração de um teste manual (opcional, em `sdqe.json`): `"manual_settings": {"CA-018": "Papel A4, orientação retrato"}`. O roteiro ganha a seção "Configuração definida para esta execução" e o campo obrigatório `- Ambiente usado:` (navegador, escala, margens). A configuração vale só para o teste: não entra na spec nem vira requisito, e não valida outras configurações. Se ela mudar, o resultado preenchido vai para `testes-manuais/historico/` e o roteiro volta a pendente.

Termos que dependem só do ambiente do teste (papel, navegador, escala, margens, tela, dispositivo) não geram Critical por `termo_sem_definicao`: quem executa fixa e registra esse ambiente no roteiro. Eles viram Warning (`detalhe_em_aberto`).

Termos de conjunto, lista, limite ou formato ("não permitido", "formato válido de e-mail") recebem uma de três classificações, por regra fixa:

| A spec... | Classificação | Gravidade |
| --- | --- | --- |
| escreve o conteúdo (para complemento, só se disser que a lista é completa) e o trecho citado confere literalmente | escrito | sem alerta |
| não escreve, mas há casos inequívocos que o teste pode usar | fronteira aberta | Warning `fronteira_aberta`; o critério fica como **teste parcial** na cobertura, nunca como completamente coberto |
| não escreve e não há caso inequívoco, ou a definição citada não está na spec | sem definição | Critical `termo_sem_definicao` |

## Test Specification e recomendações (P1, opcional)

Entre a validação da spec (etapa 4) e a geração (etapa 5) pode entrar a Test Specification
(Constituição, Art. III): `sdqe especificar-testes` propõe os cenários de cada critério liberado,
uma pessoa revisa e aprova com `sdqe aprovar-test-spec`, e só então os cenários aprovados guiam
a geração. Com `test_spec.exigir_aprovacao`, critério sem Test Spec aprovada não recebe teste.
Depois da execução, `sdqe recomendar` lista lacunas e testes manuais, exploratórios e E2E/API
sugeridos. Detalhes: `docs/test-spec/README.md`.

## O que o SDQE não faz

- Não escreve a spec. A etapa 3 é da IA do time. Pôr a redação dentro do SDQE seria uma responsabilidade nova, fora dos cinco agentes, e precisa de decisão.
- Não responde dúvidas nem escreve decisões.
- Não executa testes manuais: só lê o que a pessoa registrou.
- A origem da falha é uma hipótese por regra fixa, explicada no campo `basis`. Quem confirma é o time.
