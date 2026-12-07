# M6 — Validação e entrega final do dashboard: entrega

Execução do [plano de validação](plano-validacao.md), sob a autorização do Tony de 06/12/2026
22:37 UTC para seguir M4.2 → M6. Branch `claude/project-thread-4kxgn7`, PR #22 (rascunho; a main
segue congelada). Sem merge, tag ou release. Evidências em [evidencias/](evidencias/).

## 1. Resultado

O dashboard está completo: Overview (M3), os seis relatórios (M4.1 a M4.6) e a geração local e
integrada ao fluxo (M5), sem CI/CD e sem cálculo no navegador. As validações que dependem só do
código passaram. A revisão das specs com IA (PV-04) rodou no computador do Tony em 07/12 e os quatro
Critical foram corrigidos nas specs. Continua aberta só a PV-05 (revisão humana do glossário), que
depende dele.

## 2. Validação funcional (seção 1 do plano)

| Item | Evidência | Resultado |
|---|---|---|
| Overview | regressão visual contra as referências do M3 (job `visual` do CI e `npm run verificar`) | sem diferença |
| Seis relatórios | e2e por critério de cada spec do M4 (`frontend/testes/e2e/*.spec.ts`), com documentos reais das demos e variantes sintéticas declaradas | 181 testes no Chromium, todos passaram |
| Navegação, filtros, pesquisa | e2e do card do Overview ao item e à evidência; filtros no hash | idem |
| Evidências e integridade | testes de evidência quebrada nos relatórios (variantes `evidencia-quebrada-*` do M4.2 ao M4.6 e casos de integridade do M4.1) | idem |
| Geração pelo CLI | `tests/integration/test_painel_cli.py` (23) e [cenarios.md](evidencias/cenarios.md) | passaram |
| Geração integrada | `ciclo --painel` reprovado (1) e incompleto (2), código de saída preservado ([cenarios.md](evidencias/cenarios.md)) | passaram |
| Dashboard gerado pelo Python aberto no navegador | `frontend/testes/e2e/painel-gerado.spec.ts` no job `painel` do CI | passou |

## 3. Validação dos dados (seção 2 do plano)

Coberta pela suíte do núcleo (pytest 1506 testes, 94,08% de cobertura, no commit a4e0ff7 e no CI
de cada commit depois dele): `sdqe indicadores --verificar` com as regras 1.1, projeção 1.0 igual
às fixtures congeladas (`tests/fixtures/indicadores-1.0`), integridade referencial, atualidade,
decisões humanas válidas e inválidas. O `sdqe painel` roda a mesma validação antes de gravar; o
cenário "dados adulterados" ([cenarios.md](evidencias/cenarios.md)) termina em 2 sem gerar, e o
cenário "dados desatualizados" gera o dashboard com os indicadores marcados como desatualizados.

## 4. Validação técnica (seção 3 do plano)

| Item | Evidência | Resultado |
|---|---|---|
| Núcleo | `scripts/verificar.sh` (pytest, ruff, rastreabilidade) | 1506 passaram, 2 pulados, 1 xfail estrito; 94,08% |
| Painel, unidade | Vitest | 529 testes, 99,11% de linhas |
| Painel, e2e | Playwright Chromium | 181 + dashboard gerado + volume |
| Acessibilidade | axe-core WCAG 2.1 A e AA, claro e escuro, em todas as telas | sem violação |
| Segurança | CSP, variantes `xss` em cada relatório, rede bloqueada | conteúdo hostil exibido como texto, nenhuma requisição externa |
| Navegadores (PV-03) | [navegadores.md](evidencias/navegadores.md) | Chromium, Firefox 155.0 e WebKit 26.6 passaram |
| Volume (PV-01, PV-02) | [volume.md](evidencias/volume.md) | maior tempo 3,98 s (abertura, Firefox); filtro, pesquisa e painel até 2,22 s; nenhuma ação perto do limite de 10 s |
| Pacote | `npm run empacotar -- --conferir` no CI; estáticos conferidos contra o manifesto antes de cada geração | confere |

## 5. Projetos distintos (seção 4 do plano)

Ver [cenarios.md](evidencias/cenarios.md), gerado por `scripts/m6_cenarios.py`:

| Cenário | Tipo | Resultado |
|---|---|---|
| Especificação sem código | sintético | dashboard gerado, gate "não disponível no documento" |
| Código sem testes | sintético | ciclo 2, gate incompleto, dashboard gerado |
| Execução completa Python e TypeScript | real (demos do repositório) | gate reprovado (estado das demos), dashboard gerado |
| Execução reprovada | real (demos) | código 1 preservado com `--painel` |
| Execução incompleta | sintético (tempo limite de 0,01 s) | código 2 preservado, dashboard gerado |
| Sem mutação | real (demo TypeScript só com `ciclo`) | mutação "ausente", sem zero |
| Sem CI/CD | todos | rodaram localmente, sem rede |
| Dados inválidos ou desatualizados | sintético | adulterado: não gera (2); desatualizado: gera e marca |
| Outras tecnologias (Salesforce, Kotlin/Android, JS web) | — | **não validado**: não há projeto real autorizado; nenhum suporte é declarado |

## 6. Documentação de entrega (seção 5 do plano)

| Documento | Onde |
|---|---|
| README (comando `sdqe painel` e roadmap) | `README.md` |
| Instalação, CLI (`sdqe painel`, `--painel`), segurança e compartilhamento | `docs/guia.md` |
| Guia do dashboard, tela por tela | [../guia-do-dashboard.md](../guia-do-dashboard.md) (novo no M6) |
| Contrato e glossário | `docs/indicadores.md`, `docs/indicadores-detalhe.md`, `docs/compatibilidade.md`, `glossary` do contrato 1.1 |
| Exemplos | `docs/dashboard/m4/m4.0/exemplos/` e [cenarios.md](evidencias/cenarios.md) |
| Limitações conhecidas | `docs/guia.md` e o guia do dashboard |
| Roadmap | [../ROADMAP.md](../ROADMAP.md) |

O critério do plano (uma pessoa de fora instala, gera o dashboard de uma demo e entende cada tela
sem ajuda) só pode ser confirmado por uma pessoa; a documentação para isso está pronta.

## 7. Pendências de validação (seção 6 do plano)

| ID | Situação | Evidência |
|---|---|---|
| PV-01 | feita: abertura, filtro, pesquisa e painel medidos em Chromium, Firefox e WebKit | [volume.md](evidencias/volume.md) |
| PV-02 | feita: o job `painel` do CI gera o documento de volume e roda os testes de volume sem passo manual | [volume.md](evidencias/volume.md) |
| PV-03 | feita | [navegadores.md](evidencias/navegadores.md) |
| PV-04 | feita em 07/12: 8 specs, uma rodada cada, US$ 4,26, 4 Critical / 101 Warning / 9 Info. Os 4 Critical (marca do texto fixo em CA-001 e definição do Overview no CA-020 do M5) foram corrigidos nas specs; os Warnings ficam registrados | [revisao-ia.md](evidencias/revisao-ia.md) |
| PV-05 | **aberta, depende do Tony**: decisão em cada linha de `docs/dashboard/m4/m4.0/glossario-revisao.md` | — |

Nenhuma verificação revelou problema crítico de comportamento; os Critical da PV-04 eram de redação das specs. Achado menor corrigido no M6: a medição da
matriz filtrava por um estado que o documento de volume não tem (0 linhas); passou a usar o pior
caso (todas as linhas ficam).

## 8. O que não foi feito

- Merge, tag e release: dependem de autorização (congelamento da main).
- Suporte declarado a outras tecnologias: sem projeto real autorizado.
- PV-05: depende do Tony.
- Os 101 Warnings da PV-04: registrados como dívida de spec, sem mudança.

## 9. Achados no uso real (PricePulse-backend, 07/12/2026)

Rodadas pedidas pelo Tony no computador dele, com IA: análise de 5 specs (S4, S5, S6, S7, S11;
US$ 2,22) e ciclo completo da S7 em Kotlin (21 testes gerados, 21 passaram; mutação 42,9%;
US$ 3,30). Os dados ficam no computador dele; nada do projeto entra neste repositório.

| Achado | Gravidade | Correção |
|---|---|---|
| Clone no Windows com `core.autocrlf=true` convertia os estáticos do painel para CRLF e `sdqe painel` recusava todos | crítico (dashboard não abria no Windows) | `.gitattributes` com `src/sdqe/painel/estatico/** -text` (730a8d0), validado no Windows |
| Item de problema Critical do motor dava `id_inexistente` e o documento não era gravado (pendência pré-existente) | crítico (dashboard não abria em spec real com conflito entre fontes) | verificação aceita o id do achado recalculado do mesmo `analysis.json` (59db424; `docs/pendencias/id-do-problema-do-motor.md`) |
| `sdqe painel` usava o documento gravado antes de um ciclo novo, sem aviso | alto (dados velhos no dashboard) | documento anterior à última execução é calculado de novo, com aviso na saída |
| `cmd` sem a pasta atual no PATH (`NoDefaultCurrentDirectoryInExePath=1` no ambiente da sessão) | ambiente | nenhuma; registrado |
