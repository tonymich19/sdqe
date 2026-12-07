# M6 — Validação e entrega final do dashboard (plano)

Plano escrito no alinhamento de 06/12/2026 (diretriz do Tony de 20:52 UTC, seção 8). O M6 consolida
e valida a primeira versão completa do dashboard (Overview, seis relatórios e geração pelo M5).
Começa depois do M4 e do M5. Cada item vira evidência em `docs/dashboard/m6/evidencias/`.
Executado em 07/12/2026: resultado em [entrega.md](entrega.md).

## 1. Validação funcional

| Item | Como validar | Evidência esperada |
| --- | --- | --- |
| Overview | regressão visual contra as referências do M3 e e2e existentes | capturas e relatório do Playwright |
| Seis relatórios (M4.1–M4.6) | e2e de cada critério das specs do M4, com documentos reais das demos e variantes sintéticas declaradas | relatório por CA |
| Navegação, filtros, pesquisa | e2e: do card do Overview ao item e à evidência; filtros no hash da URL | idem |
| Evidências | cada evidência exibida aponta para artefato e ponteiro do documento; aviso de integridade quando não confirmada | idem |
| Geração pelo CLI | `sdqe painel` nas demos e nos cenários da seção 4 | saída do terminal e pasta gerada |
| Geração integrada | `sdqe ciclo --painel` aprovado, reprovado e incompleto | códigos de saída e saída do terminal |

## 2. Validação dos dados

Correspondência indicador ↔ artefatos (`sdqe indicadores --verificar`, inclusive as regras 1.1),
compatibilidade 1.0/1.1 (projeção 1.0 igual ao documento congelado), integridade referencial,
consistência temporal (freshness, `newer_failed_attempts`), classificações copiadas sem mudança,
inferências marcadas, indisponíveis com motivo, decisões humanas válidas × inválidas ×
desatualizadas, e o Quality Gate idêntico ao do núcleo.

## 3. Validação técnica

Testes unitários e de integração do núcleo (`scripts/verificar.sh`, cobertura ≥ 90%), do painel
(`npm run verificar`, limiares atuais do Vitest), e2e, contrato (validador gerado do schema),
regressão visual, acessibilidade (axe-core, WCAG 2.1 A e AA, claro e escuro), segurança (CSP, XSS
com documentos maliciosos, nenhuma requisição externa), navegadores (Chromium, Firefox e WebKit,
como no CI do M3), offline (`file://` com rede bloqueada), volume (documento de projeto grande
≤ 20 MB, tempo de abertura medido) e tratamento de erros (documento inválido, adulterado,
incompleto).

## 4. Projetos distintos

Cenários mínimos, cada um marcado como **real** (projeto existente, com autorização) ou
**sintético** (montado para o teste):

| Cenário | Fonte prevista |
| --- | --- |
| Especificação sem código | sintético (só `sdqe analisar`) |
| Código sem testes | sintético |
| Execução completa | demos Python e TS (reais do repositório) |
| Execução reprovada | demos (gate reprovado pelo Critical de CA-005) |
| Execução incompleta | sintético (etapa interrompida) |
| Sem mutação | demo sem `mutar` |
| Sem CI/CD | todos os acima rodam local |
| Dados inválidos ou desatualizados | sintético (artefato adulterado, spec alterada) |
| Outras tecnologias (Salesforce, Kotlin/Android, JS web) | só com projeto real autorizado; sem ele, registrar como não validado |

Suporte a uma tecnologia só é declarado com evidência de execução real.

## 5. Documentação de entrega

README, guia de instalação, guia do dashboard, referência do CLI (`sdqe painel`, `--painel`),
glossário dos indicadores e dos motivos (tabela do núcleo, `glossary` do contrato 1.1),
documentação do contrato (`docs/indicadores.md`, `docs/indicadores-detalhe.md`,
`docs/compatibilidade.md`), limitações conhecidas, exemplos de execução, orientações de segurança e
compartilhamento, e roadmap (`docs/dashboard/ROADMAP.md`). O critério de aceite da documentação: uma
pessoa de fora da empresa consegue instalar o SDQE, gerar o dashboard de uma demo e entender cada
tela sem ajuda.

## 6. Pendências de validação herdadas dos marcos do M4

Registradas a pedido do Tony na aprovação do M4.1 (06/12/2026 22:37 UTC). Não bloqueiam o avanço
dos marcos; se alguma revelar um problema crítico real, ele é tratado antes de concluir o marco
afetado.

| ID | Pendência | Origem | Como validar no M6 |
| --- | --- | --- | --- |
| PV-01 | Medir a performance dos filtros, da pesquisa e da abertura do painel de detalhe em documentos de grande volume | M4.1 (só o tempo até a primeira tabela foi medido) | e2e sobre o documento de `scripts/volume_indicadores.py --saida`, medindo cada filtro, a busca e a abertura do painel, com tempos registrados por navegador |
| PV-02 | Rodar os testes de volume de forma automatizada no ambiente de validação | M4.1 (CA-078 é pulado quando o documento não existe, como no CI) | job ou script do M6 que gera o documento e roda o e2e de volume sem passo manual |
| PV-03 | Confirmar os resultados de compatibilidade com Firefox e WebKit | M3 e M4.1 (roteiro `@compat` só roda no CI) | registrar a execução do roteiro `@compat` dos relatórios nos três navegadores, com versões |
| PV-04 | Revisão semântica das especificações com IA | M4.0 v3 e M4.1 v2 (só revisão estrutural 0/0/0); vale também para as specs do M4.2 em diante | `sdqe analisar` com revisão semântica, nos mesmos termos das rodadas do M3 |
| PV-05 | Revisão humana do glossário | M4.0 (`docs/dashboard/m4/m4.0/glossario-revisao.md`) | decisão do Tony em cada linha da coluna de revisão |
