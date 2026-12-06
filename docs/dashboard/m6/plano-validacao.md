# M6 — Validação e entrega final do dashboard (plano)

Plano escrito no alinhamento de 06/12/2026 (diretriz do Tony de 20:52 UTC, seção 8). O M6 consolida
e valida a primeira versão completa do dashboard (Overview, seis relatórios e geração pelo M5).
Começa depois do M4 e do M5. Nada aqui está executado; cada item vira evidência em
`docs/dashboard/m6/evidencias/` quando rodar.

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
