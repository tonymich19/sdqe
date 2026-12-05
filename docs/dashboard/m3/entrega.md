# Entrega do M3: Overview do dashboard do SDQE

Data: 05/12/2026. Branch `claude/project-thread-ehkbha` (PR #9). Status: **M3 e hardening
aprovados pelo Tony em 05/12/2026 04:40 UTC; mergeado na main** (sem tag nem release). Ver a
seção 11.

O Overview aprovado no M2 virou um painel funcional em `frontend/`, que lê qualquer documento
`indicators.v1` válido e abre por `file://`, sem servidor e sem rede. O núcleo não foi alterado.

## 1. Critérios de aceitação

[`requisitos.md`](requisitos.md), versão final v6: 14 requisitos (RF-000 a RF-013) e 85 critérios
(CA-001 a CA-085, dos quais CA-080 a CA-085 vieram do hardening), no formato que o próprio SDQE lê. Todo critério tem pelo menos um teste com o número
dele no nome (`grep -r CA-0NN frontend/testes`); CA-065 é conferido pelo próprio
`npm run test:cobertura`.

## 2. Revisão da spec pelo SDQE

Projeto de revisão em [`revisao-sdqe/`](revisao-sdqe/) (`sdqe.json`, `spec/contexto.md`; a spec
é copiada para `spec/requisitos.md`). A revisão com IA rodou no computador do Tony (Claude CLI
2.1.336, a versão validada; o CLI do container não tem login e é 2.1.337).

| Rodada | Spec | Critérios | Critical | Warning | Info | Custo (estimado, preço de tabela) |
|---|---|---|---|---|---|---|
| estrutural (`--sem-ia`) | v1 a v4 | 67 a 79 | 0 | 0 | 0 | sem IA |
| IA 1 | v1 | 67 | 2 | 10 | 0 | US$ 0,3883 |
| IA 2 | v2 | 67 | 0 | 10 | 1 | US$ 0,3865 |
| IA 3 | v3 | 75 | 0 | 18 | 1 | US$ 0,5274 |
| IA 4 | v4 | 79 | 4 | 8 | 1 | US$ 0,4309 |
| estrutural (`--sem-ia`) | v5 | 79 | 0 | 0 | 0 | sem IA |
| IA 5 | v5 | 79 | 1 | 12 | 2 | US$ 0,5332 |
| estrutural (`--sem-ia`) | v6 | 85 | 0 | 0 | 0 | sem IA |

* Rodada 1: os dois Critical (CA-027 "na ordem descrita" e CA-053 "reconhecidos") vieram do
  conferidor do motor, porque a IA citou a definição com "..." e não literalmente. A v2 escreveu
  a ordem dentro do CA-027 e definiu filtro reconhecido e ignorado na descrição do RF-010.
* Rodadas 2 e 3: só Warning. Cada rodada pediu fronteiras mais finas (limite exato de 20 MB,
  texto das mensagens, chave repetida nos filtros, o que é "exibido completo", tema Automático,
  limite de 992 px da sidebar). A v3 e a v4 incorporaram todos, com critérios novos
  (CA-068 a CA-079). O número de Warning não converge para zero: a cada critério novo a IA
  revisa de novo os vizinhos. Warning não bloqueia critério.
* Saídas completas: `/mnt/project-files/sdqe-dashboard-m3/revisao-sdqe/` (`saida-analisar-*.txt`,
  `requisitos-v1.md` a `requisitos-v4.md`) e, no computador do Tony,
  `C:\repository\sdqe-validacao-020\m3-revisao\`.

### 2.1 Rodada 4 e spec v5

A rodada 4 (v4, HEAD `16bf44d`, execução `20261205T034442Z-84c5f1`, isolada) saiu com código 1:
4 Critical, 8 Warning, 1 Info, 23.708 tokens de entrada e 14.268 de saída, US$ 0,4309.

| Critical | Leitura | Tratamento na v5 |
|---|---|---|
| CA-062 × CA-076 (dois alertas, um de cada lado) | Contradição real: CA-062 pedia console limpo em *qualquer* página, e a pasta sem dados.js registra a falta do arquivo | CA-062 vale para a pasta gravada pelo build; CA-076 diz que o erro do arquivo ausente é esperado. Os testes já faziam essa separação |
| CA-078 "fora da lista preferida" | Veio do conferidor do motor: a IA citou a definição de forma não literal | O CA-078 agora diz o code preferido (criterio_sem_teste) dentro do próprio texto |
| CA-075 "o rótulo da disponibilidade" | Lacuna real: os rótulos de disponivel e nao_aplicavel não estavam escritos | O CA-075 lista os cinco rótulos (Disponível, Incompleto, Inválido, Sem dados, Não se aplica), os mesmos que o painel já exibe |

Os Warning (arquivo JSON que não é objeto ou vazio, como conferir canvas desenhado, fronteira de
992 px, qual é o logo, conteúdo da variante "estados") ficam registrados sem critério novo: a
cada rodada aparecem fronteiras mais finas, e Warning não bloqueia critério. O arquivo que não é
objeto já é testado pela variante `nao-objeto`.

A v5 passou na revisão estrutural (0/0/0) e depois teve a 5ª rodada com IA, descrita em 2.2.

### 2.2 Rodada 5 (spec v5) e spec v6 do hardening

A rodada 5 (HEAD `84aa494`, execução `20261205T040300Z-e48539`, isolada) deu 1 Critical,
12 Warning e 2 Info, com 23.916 tokens de entrada, 19.301 de saída e US$ 0,5332. Saiu com
código 1 porque o gate da própria análise reprovou (`critical_bloqueio` em CA-022).

**Investigação dos Critical, rodadas 1 a 5**

| Rodada | Critical | Origem | Problema real da spec? |
|---|---|---|---|
| 1 | CA-027, CA-053 | conferidor: a IA citou a definição com "..." | Não; trecho citado não era literal. Corrigido na v2 mesmo assim |
| 4 | CA-062 × CA-076 | revisão da IA | **Sim**, contradição. Corrigida na v5 |
| 4 | CA-075 | revisão da IA | **Sim**, rótulos faltando. Corrigido na v5 |
| 4 | CA-078 | conferidor: trecho `cobertura: criterio_sem_teste` | Não. O trecho **está** na spec; foi recusado por ter 2 palavras (mínimo 3) |
| 5 | CA-022 | conferidor: trecho `quality_gate.source.run_id` | Não. O trecho **está** na spec (RF-004); foi recusado por ter 1 palavra |

Os dois casos do conferidor das rodadas 4 e 5 têm a mesma causa no motor: a regra de
`MIN_DEFINITION_WORDS = 3` recusa a definição curta, mas a mensagem diz "não está literalmente
na spec". Registrei isso como pendência do núcleo, com reprodução e proposta, em
`docs/pendencias/conferidor-definicao-curta.md`. O núcleo não foi alterado. Na v6, o CA-022
escreve o valor esperado (`20261204T220143Z-03a533`) no próprio critério.

Os Warning da rodada 5 pedem fronteiras mais finas (992 px, href `javascript:`, o logo, a
variante "estados", ambiente das capturas). O do ambiente das capturas (CA-067) foi tratado pelo
CA-085. Os demais ficam registrados; Warning não bloqueia critério.

A v6 acrescenta os critérios do hardening (CA-080 a CA-085) e muda o CA-032. Passou na revisão
estrutural (0/0/0). **A spec v6, versão final do M3, não passou por revisão semântica com IA.**
A última revisão com IA foi a rodada 5, sobre a v5. Os critérios CA-080 a CA-085 e a nova
redação do CA-032 só foram conferidos pela revisão estrutural (`--sem-ia`) e pelos testes.

## 2A. Hardening (05/12/2026)

| Pedido | O que mudou | Critérios e testes |
|---|---|---|
| Aviso no indicador afetado por referência quebrada | O card mostra, acima da classificação, "Integridade da evidência não confirmada." e "A classificação mostrada é a recebida do núcleo, sem alteração, mas não deve ser tratada como plenamente confiável." O atalho mostra "Evidência não confirmada". Afetado = a quebra sai do indicador, ou ele cita uma evidência cujo artifact não existe | CA-080, CA-081 (unit), CA-084 (E2E) |
| Classificação preservada | `data-estado`, selo e cor continuam os do documento | CA-080 |
| Mutantes sobreviventes | "Possível lacuna nos testes — requer investigação", no atalho e no motivo do card | CA-032 |
| Integridade referencial × hash | O quadro chama a conferência de "Integridade referencial" e diz que o painel "não verificou criptograficamente os hashes (sha256)", porque não tem acesso aos artefatos | CA-083 |
| Quality Gate com aviso | Com referência quebrada no documento, o gate mostra "O documento tem referências de evidência quebradas… não foi recalculada pelo painel", e "inclusive ligadas ao próprio Quality Gate" quando é o caso; vale também para o gate nulo | CA-082 |
| Firefox e WebKit offline | Testes `@compat` (contexto offline, console, CSP, requisições, hash, seletor de arquivo, aviso, XSS). Rodam no CI; aqui o download dos navegadores é bloqueado pela rede do ambiente | CA-084 |
| Regressão visual no CI | Job `visual` na imagem `mcr.microsoft.com/playwright:v1.63.0-noble`, com referências próprias em `frontend/testes/e2e/referencias-ci` | CA-085 |

Os avisos não trazem contagens: o número de quebras não é campo do documento (CA-001). A lista
completa fica em "Situação dos dados". Nenhum outro componente foi redesenhado; só os avisos são
novos, com o `alert-warning` do Bootstrap.

Captura da variante `evidencia-quebrada`: `docs/dashboard/m3/capturas/evidencia-quebrada.png`.

## 3. Arquitetura

| Peça | Escolha |
|---|---|
| Código | TypeScript estrito, compilado pelo esbuild para **um** script clássico (IIFE), que roda em `file://` |
| Estilo | Sass: `estilos/painel.scss` importa o `sdqe.scss` aprovado no M2 sem mudança |
| Gráficos | Chart.js 4.6.2 com o preset de tema do AdminLTE (`chart-tema.js` do M2, copiado) |
| Contrato | `npm run gerar` gera `src/gerado/contrato.ts` (json-schema-to-typescript) e `src/gerado/validador.js` (Ajv 2020 standalone, sem `eval` nem `new Function`) a partir de `docs/schemas/indicators.v1.schema.json`; `npm run gerar:conferir` falha se o schema mudar e os gerados não |
| Dados | `dados.js` (`window.SDQE_INDICADORES`, escapado) ou seletor de arquivo (até 20 MB); validação inteira antes de mostrar qualquer coisa |
| DOM | uma função `h()` que só cria nós de texto e recusa atributos `on*` e links que não sejam `#/...` ou `./...`; nenhum `innerHTML` no código (teste CA-002) |
| Independência | o painel não lê nada de `src/sdqe` e o núcleo não cita `frontend/` (teste CA-003) |
| Tamanho | `dist/` 1,7 MB: `painel.js` 158 KB (o validador gerado é a maior parte), CSS 318 KB, resto é vendor e fonte |

Regras de dados aplicadas: o painel não soma, não divide e não reclassifica; todo número exibido
tem o JSON Pointer em `data-campo` e um teste confere cada um contra o documento (CA-001), em
todos os documentos de teste; N/A aparece com o motivo, nunca 0; métrica secundária nula mostra
"motivo não disponibilizado no documento" (o contrato não liga a secundária a um motivo);
mutante sobrevivente aparece como "Lacuna nos testes, não defeito confirmado"; falha de teste
como "ainda não é defeito confirmado"; confirmada por pessoa, em investigação e não verificado
ficam separados; classificação, disponibilidade, atualidade, origem e inferência têm canais
visuais próprios.

**Integridade das evidências (novo, RF-003).** O painel confere se cada id citado em
`metric.evidence`, `secondary_metrics[].evidence`, `reasons[].evidence`,
`availability_reason.evidence`, `items[].evidence`, `source.artifacts`,
`source.complementary` e `critical_history[].resolution.evidence` existe em `evidence[]` ou
`artifacts[]`. Referência quebrada aparece em "Situação dos dados" com o caminho; não muda
indicador nem recusa o documento.

## 4. Resultados dos testes

| Suíte | Resultado |
|---|---|
| Vitest (unidade, contrato, telas no jsdom) | **154 passaram** (148 antes do hardening) |
| Cobertura do frontend (`src/`, sem `src/gerado/`) | **100% linhas, 100% funções, 92,44% ramos** (meta 90/90/85) |
| Playwright no Chromium por `file://` (E2E, acessibilidade, offline, XSS, navegação, visual, `@compat`) | **62 passaram** |
| Playwright com a rede do sistema desligada (`unshare -rn`, sem interface de rede) | **62 passaram** |
| Firefox e WebKit, roteiro `@compat` offline (CI do GitHub) | **8 passaram** (4 em cada) |
| Regressão visual no CI, imagem fixada (job `visual`) | **2 passaram** (8 regiões, claro e escuro) |
| `scripts/verificar.sh` do núcleo (ruff, mypy strict, pytest) | **926 passaram, 1 pulado, 1 xfail**; cobertura **93,53%** (mínimo 90%) |

Documentos usados: o simulado do M2; as demos Python e TypeScript geradas agora por
`sdqe indicadores` (0.1.3, `testes/dados/`); 11 variantes válidas (gate incompleto, aprovado e
nulo, 12 itens no gate, cobertura ausente, estados incompleto/inválido/não se aplica/inferido,
origem real e não declarada, desatualizado com `as_of` nulo e completude falsa, evidência
quebrada, XSS) e 6 inválidas (versão errada, ausente + adequado, sem snapshot, incompleto +
adequado, valor sem evidência, não objeto).

**Meta de cobertura proposta para o frontend:** 90% de linhas, 90% de funções e 85% de ramos em
`frontend/src`, sem o código gerado. Está nos `thresholds` do `vitest.config.ts`; abaixo disso
`npm run test:cobertura` sai com erro. Ramos ficam em 85% porque parte deles são defesas para
campos opcionais do contrato (`?? []`) que o schema já garante.

**Acessibilidade.** axe-core (wcag2a, wcag2aa, wcag21a, wcag21aa), temas claro e escuro, sem
violações em: Overview com o simulado, a demo Python, a variante de estados e o gate nulo; sem
dados; documento inválido; página provisória; página não encontrada; carregamento. Todo elemento
com estado (`data-estado-de`) tem o rótulo do estado em texto (CA-075).

**Segurança.** XSS com `<img onerror>`, `</script><script>`, `javascript:` e U+2028 em `as_of`,
labels, mensagens, códigos, itens e `run_id`, por `dados.js` e pelo seletor: nada executa, o
único `img` é o logo e o texto aparece literal. Filtro malicioso no hash vira texto. `dados.js`
não contém `</script` e volta igual ao original. CSP sem `unsafe-inline` e sem `eval`, sem
violações no console.

### 4.1 CI do GitHub

No último commit do PR (`ec4ed86`), os três jobs passaram (`verificar`, `painel` e `visual`), nos
eventos push e pull_request. O mesmo já valia em `dcd1542`, o último commit com código:

* `painel`: 154 testes Vitest com cobertura acima da meta; 60 testes Playwright no Chromium (a
  suíte sem as comparações com as referências locais); roteiro `@compat` no Firefox 155.0 e no
  WebKit 26.6 do Playwright 1.63.0, 4 testes em cada, todos aprovados.
* `visual`: as 8 regiões (gate, atalhos, cards e situação, claro e escuro) batem com as
  referências de `referencias-ci/`, com tolerância de 1% dos pixels.

**Como as referências do CI foram feitas.** A primeira execução do job na imagem
`mcr.microsoft.com/playwright:v1.63.0-noble` gravou as capturas. Como a rede deste ambiente não
baixa artefatos do GitHub, o job também as imprime no log (tar + base64), e eu as tirei de lá.
Elas têm o mesmo tamanho das referências locais e diferem delas em 2,9% a 4,7% dos pixels por
região, só por renderização de fonte. Por isso ficam em pasta própria: uma referência só vale
para o ambiente em que foi gravada.

**WebKit e modo offline.** No WebKit do Playwright, o contexto offline faz `page.goto` em
`file://` falhar com "internal error" (visto na primeira execução no CI). Lá o roteiro roda com
toda URL http, https, ws e wss abortada por rota e registrada; o teste exige que a lista de
requisições externas fique vazia. No Chromium e no Firefox vale o modo offline do navegador.

## 5. Funcionamento offline

* Teste CA-061: contexto do Chromium em modo offline, com toda requisição que não é `file://`
  abortada e registrada. O Overview abre completo (gate, 6 atalhos, 6 cards, 5 gráficos
  desenhados, situação dos dados) e nenhuma requisição sai de `file://`.
* A suíte inteira do Chromium (62 testes) rodou também dentro de `unshare -rn`, um namespace sem interface
  de rede (`curl https://example.com` falha lá dentro), e passou.
* **Defeito do M2 achado aqui:** o pacote local declara a fonte como "Source Sans 3 Variable",
  mas o AdminLTE pede "Source Sans 3". No M2 a fonte local nunca era usada e o navegador caía na
  fonte do sistema. O painel do M3 corrige isso em `estilos/painel.scss` (só a família da fonte);
  o teste offline confere que a Source Sans 3 e os ícones carregam (`document.fonts`). As
  páginas do Design System do M2 continuam como foram aprovadas.

## 6. Capturas

* [`capturas/overview-claro.png`](capturas/overview-claro.png) e
  [`capturas/overview-escuro.png`](capturas/overview-escuro.png): página inteira, 1440 × 900,
  escala 2, documento simulado.
* `capturas/m2-*.png` e `capturas/m3-*.png`: as quatro regiões lado a lado.

## Regressão visual

Overview do M3 contra o Overview aprovado no M2 (`design-system/.../sdqe/index.html`), mesmo
documento simulado, 1440 × 900, tema claro, pixelmatch com limiar 0,1 (área diferente de
tamanho conta como diferente). Números em `capturas/m2-x-m3.json`.

| Região | Pixels diferentes | Com a fonte que o M2 usou de fato | Por quê |
|---|---|---|---|
| Quality Gate | 10,50% | 1,35% | fonte; o resto é a quebra de linha dos selos dos itens |
| Atalhos | 10,13% | **0,00%** | só a fonte: os seis atalhos saem idênticos ao aprovado |
| Indicadores | 9,11% | 8,61% | os cards de mutação mostram as métricas secundárias (Proporção classificada e pontuável), que a anatomia aprovada pede (item 4) e a página do M2 omitiu; a altura muda e desloca o resto |
| Situação dos dados | 38,93% | 40,51% | linha nova da integridade das evidências (RF-003) e a completude que lista `missing`, `incomplete` e `invalid` com os valores do documento |

A segunda coluna troca, só no teste, a fonte do M3 pela que o M2 renderizou, para separar o
efeito da correção da fonte das mudanças de conteúdo.

As regiões do M3 ficaram versionadas em `frontend/testes/e2e/referencias/` (claro e escuro), e o
teste falha quando uma captura nova difere mais de 1%. Essas referências locais ficam fora do CI
do GitHub, porque a renderização de fonte do runner difere da do ambiente que as gravou; elas
rodam localmente e no `npm run verificar`. No CI, a regressão visual roda no job `visual`, contra
as referências de `referencias-ci/`, gravadas na imagem fixada do Playwright (seção 4.1, CA-085).

## 7. Pendência do núcleo

[`docs/pendencias/normalizacao-ids-rastreabilidade.md`](../../pendencias/normalizacao-ids-rastreabilidade.md):
causa (comparação por inclusão de texto entre a forma de caminho aceita por `sdqe rastrear` e
a forma com pontos do `execution.json`), impacto, teste de reprodução
(`tests/unit/test_pendencia_normalizacao_ids.py`, `xfail(strict=True)`) e proposta de correção.
Não corrigido: pede autorização específica.

## 8. Limitações conhecidas

1. **Telas do M4 não existem.** As rotas mostram a página provisória com os filtros
   reconhecidos e ignorados.
2. **Sem `sdqe painel` (M5).** A pasta do painel é montada por `node scripts/build.mjs --dados`;
   quem usa o SDQE ainda precisa de Node para gerar a pasta, ou recebe a pasta pronta.
3. **Métrica secundária nula não tem motivo próprio no contrato.** O painel diz "motivo não
   disponibilizado no documento" e mostra a lista de motivos do indicador logo abaixo, sem
   ligar um ao outro. Ligar exige mudar o contrato (decisão do Tony).
4. **Contagens por severidade dos alertas, críticos sem resolução e tentativas que falharam**
   ficam para os relatórios do M4.
5. **Fonte:** o painel corrige a família da fonte; as páginas do Design System do M2 não foram
   mudadas.
6. **Referências visuais:** as de `referencias/` valem para o ambiente de desenvolvimento e
   ficam fora do CI. O CI usa as de `referencias-ci/`, gravadas na imagem fixada do Playwright.
7. **Mensagens do Ajv** sem tradução específica aparecem como "palavra-chave: mensagem em inglês".
8. **Navegadores:** a suíte inteira roda no Chromium. Firefox e WebKit rodam só o roteiro
   `@compat`, e só no CI (aqui o download é bloqueado). WebKit do Playwright não é o Safari do
   macOS; Safari real e Edge não foram testados. No WebKit, a rede é bloqueada por rota, não
   pelo modo offline do navegador (ver 4.1).
9. **Integridade referencial não é verificação criptográfica.** O painel não lê os artefatos e
   não confere hashes; a atualidade e os hashes vêm do que o núcleo registrou.
10. **Revisão semântica:** o conferidor do motor recusa definições curtas com mensagem enganosa
    (pendência registrada). A v6 da spec não teve rodada com IA.
11. **Pendências do núcleo sem correção:** normalização dos IDs de teste e mensagem do
    conferidor. Ambas pedem autorização.

## 9. Custos de IA

| Uso | Custo |
|---|---|
| Revisão da spec pelo SDQE com IA (5 rodadas, opus, `claude-opus-5-5`) | US$ 2,2663 estimado (preço de tabela) |
| Tokens das 5 rodadas | entrada 111.423, saída 78.753 |
| Implementação e testes (esta sessão do Claude Code) | não medido pelo SDQE; o painel em si não usa IA |

## 10. Commits

| Commit | O que é |
|---|---|
| `48b281e` | spec v1, projeto de revisão e registro da pendência do núcleo |
| `283bb55` | spec v2 (rodada 1 da IA) |
| `8d47b2d` | spec v3 (rodada 2) |
| `16bf44d` | painel, testes, CI, spec v4 e capturas |
| `0ded314` | relatório de entrega |
| `84aa494` | spec v5 (rodada 4) |
| `5446295` | hardening: avisos de integridade, texto dos mutantes, spec v6, `@compat`, job visual, pendência do conferidor |
| `248c5f2` | referências novas do CI também no log do job |
| `2e4a147` | WebKit com a rede bloqueada por rota |
| `dcd1542` | referências da regressão visual do CI |
| `ec4ed86` | relatório final do hardening |
| (encerramento) | este relatório atualizado para o encerramento |

## 11. Encerramento do M3

* **Aprovação:** o Tony aprovou o M3 e o hardening em 05/12/2026 04:40 UTC e pediu o merge com
  todos os jobs do CI aprovados. Merge por squash na `main`. **Sem tag e sem release.**
* **CI:** `verificar`, `painel` e `visual` aprovados no último commit antes do merge (seção 4.1).
* **Spec:** a versão final é a v6 (CA-001 a CA-085). **A v6 não passou por revisão semântica com
  IA**; a última rodada com IA foi sobre a v5 (seção 2.2).
* **Evidências e referências visuais preservadas no repositório:** `docs/dashboard/m3/capturas/`
  (páginas inteiras claro e escuro, regiões do M2 e do M3, `m2-x-m3.json`, variante
  `evidencia-quebrada`), `frontend/testes/e2e/referencias/` (referências locais),
  `frontend/testes/e2e/referencias-ci/` (referências do CI) e `docs/dashboard/m3/revisao-sdqe/`
  (projeto da revisão). Saídas completas das rodadas com IA em
  `/mnt/project-files/sdqe-dashboard-m3/` e no computador do Tony em
  `C:\repository\sdqe-validacao-020\m3-revisao\`.
* **Pendências do núcleo que continuam abertas** (cada correção pede autorização):
  1. Normalização dos IDs de teste: `sdqe rastrear` aceita o ID em forma de caminho, mas a
     conformidade só reconhece a forma com pontos
     ([`normalizacao-ids-rastreabilidade.md`](../../pendencias/normalizacao-ids-rastreabilidade.md),
     teste `xfail(strict=True)`).
  2. Conferidor de definições curtas: a regra `MIN_DEFINITION_WORDS = 3` recusa citações literais
     com menos de 3 palavras e a mensagem diz que o trecho "não está literalmente na spec"
     (CA-022 e CA-078;
     [`conferidor-definicao-curta.md`](../../pendencias/conferidor-definicao-curta.md)).
* **Próximo marco:** M4, relatórios detalhados, em branch própria.
