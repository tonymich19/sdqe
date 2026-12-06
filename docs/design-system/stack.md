# Stack e arquitetura do Dashboard SDQE (M2)

Status: **aprovada pelo Tony em 04/12/2026**: alternativa A (TypeScript, Sass e esbuild),
Chart.js para gráficos, Vitest, Playwright e axe-core para testes, relatórios estáticos que
abrem offline sem servidor, assets locais sem CDN. A seção 6 registra o que já foi feito no
M2.2 e a seção 7 o roteiro.

## 1. O que a stack precisa atender

| Critério | O que significa aqui |
|---|---|
| Portabilidade | abre em Windows, macOS e Linux, em qualquer navegador atual |
| Distribuição com o SDQE | vem junto com `pip install sdqe`; o usuário não instala Node nem servidor |
| Execução local | funciona na máquina de quem roda o SDQE, sem conta e sem serviço externo |
| CI/CD | o pipeline gera o painel como artefato e qualquer pessoa baixa e abre |
| Relatório offline | abre em `file://`, sem internet: CSS, JS, fontes e ícones vão junto |
| Manutenção | sete telas, um contrato versionado; mudanças no contrato precisam aparecer no frontend |
| Testabilidade | dá para testar seleção de dados, estados visuais e navegação com documentos de exemplo |
| Fidelidade ao Design System | usa o CSS e a marcação do AdminLTE como estão, com o tema do SDQE por cima |
| Sem infraestrutura extra | nada de servidor só para ver relatórios |

Duas restrições técnicas do `file://` decidem boa parte da escolha:

1. Navegadores bloqueiam `fetch()` de arquivo local em `file://` (Chrome e Edge). O painel não
   pode ler `indicators.v1.json` com `fetch`; os dados precisam vir num `<script>` ou ser
   escolhidos pelo usuário num seletor de arquivo.
2. `<script type="module">` também é bloqueado em `file://` no Chrome. O código precisa sair
   como script clássico (um arquivo IIFE), como o próprio AdminLTE faz.

## 2. Alternativas

### A. Pacote estático com TypeScript compilado (recomendada)

O código fonte fica em TypeScript e é compilado com esbuild para **um** script clássico. O CSS
é o do AdminLTE compilado a partir do Sass com as variáveis do SDQE. O resultado (HTML, CSS,
JS, fontes e ícones) entra no pacote Python como arquivos de dados, pronto.

* **Prós:** abre em `file://`; quem instala pelo pip não precisa de Node; os tipos do
  TypeScript são gerados a partir de `docs/schemas/indicators.v1.schema.json`, então uma
  mudança no contrato quebra a compilação em vez de quebrar a tela; usa a marcação do AdminLTE
  sem camada de componentes; testes de unidade e de navegador são diretos.
* **Contras:** quem mantém o frontend precisa de Node para compilar; o CI ganha um job de
  frontend; o pacote fica cerca de 1 a 2 MB maior (CSS do AdminLTE minificado tem 314 KB,
  mais fonte, ícones e Chart.js).

### B. HTML estático com JavaScript sem compilação

Mesmo resultado de A, mas escrito em JavaScript puro, em scripts clássicos, sem etapa de
build. O tema do SDQE vira um CSS de sobreposição em cima do `adminlte.min.css`.

* **Prós:** zero Node no repositório; qualquer pessoa edita e recarrega.
* **Contras:** sem checagem de tipos contra o contrato; vários scripts com variáveis globais;
  sem Sass, parte do tema não pega (vários componentes do Bootstrap guardam a cor primária
  já compilada, então trocar `--bs-primary` não muda botões, por exemplo) e a sobreposição
  cresce com o tempo.

### C. HTML gerado em Python (templates)

O SDQE gera páginas HTML prontas, uma por tela, com os dados já escritos, usando templates
(Jinja2 ou `string.Template`).

* **Prós:** uma linguagem só; testes em pytest; HTML final legível sem JavaScript.
* **Contras:** os filtros de investigação (seis atalhos, filtros nas tabelas) precisam de
  JavaScript do mesmo jeito; Jinja2 seria a segunda dependência do SDQE; a lógica de
  apresentação passa a morar dentro do pacote Python, mais perto do núcleo do que deveria.

### D. SPA com framework (React ou Vue, com Vite)

* **Prós:** componentes, ecossistema grande, roteamento e estado prontos.
* **Contras:** o AdminLTE é marcação Bootstrap, não componentes React ou Vue; seria preciso
  reescrever os componentes (perde fidelidade) ou envolver a marcação (perde o ganho do
  framework); o bundle cresce; o Vite gera módulos ES por padrão e precisa de configuração
  para `file://`. É mais estrutura do que sete telas de leitura pedem.

### E. Servidor local (FastAPI, Flask, Streamlit)

Descartada: é a infraestrutura extra que o requisito proíbe, e o relatório deixa de abrir
offline como arquivo.

### Comparação

| Critério | A. TS compilado | B. JS sem build | C. Python gera HTML | D. SPA | E. Servidor |
|---|---|---|---|---|---|
| Abre em `file://`, offline | sim | sim | sim | com ajustes | não |
| Usuário precisa de Node | não | não | não | não | não |
| Mantenedor precisa de Node | sim | não | não | sim | não |
| Fidelidade ao AdminLTE | alta | alta, tema parcial | alta | média | alta |
| Contrato checado na compilação | sim | não | parcial (pydantic) | sim | parcial |
| Filtros interativos | sim | sim | precisa de JS à parte | sim | sim |
| Testabilidade | alta | média | alta no HTML, baixa nos filtros | alta | média |
| Peso de manutenção | médio | cresce com o tempo | médio | alto | alto |

## 3. Arquitetura proposta (alternativa A)

### Pastas

```
frontend/                       código fonte do painel (não vai para o pacote)
  src/
    contrato.gen.ts             tipos gerados de docs/schemas/indicators.v1.schema.json
    carregar.ts                 lê o documento e confere kind e indicators_version
    selecionar.ts               escolhe campos do documento; sem aritmética
    estados.ts                  tabela única de padrões de estado (adaptacao-sdqe.md, seção 4)
    rotas.ts                    rotas por hash, com filtros na URL
    telas/                      overview, qualidade, rastreabilidade, execucao,
                                mutacao-spec, impacto, quality-gate
  estilos/sdqe.scss             importa o Sass do AdminLTE e aplica o tema do SDQE
  testes/                       unidade (vitest) e navegador (Playwright)
src/sdqe/painel/static/         saída compilada, entra no pacote Python
```

### Fluxo dos dados

1. `sdqe indicadores` gera `indicators.v1.json` (já existe, não muda).
2. Uma etapa nova copia o painel compilado para uma pasta e grava `dados.js` com
   `window.SDQE_INDICADORES = { ...documento... }`. Essa pasta abre com dois cliques.
3. O painel também aceita um `indicators.v1.json` escolhido pelo usuário num seletor de
   arquivo, para abrir documentos de outras execuções sem regenerar a pasta.
4. Opcional: um modo "arquivo único" junta tudo num HTML só, para anexar a um CI ou mandar
   por e-mail.

### Validação do documento em tempo de execução

Os tipos do TypeScript só valem para o código que o painel compila. O documento chega de fora
(`dados.js` gerado por outra execução, ou um arquivo escolhido pelo usuário), então o painel
valida o documento **antes** de mostrar qualquer coisa:

1. Confere `kind = "indicators"`, `schema_version = "1.0"` e
   `indicators_version = "indicators.v1"`.
2. Valida contra `docs/schemas/indicators.v1.schema.json` (draft 2020-12, `$id`
   `sdqe/indicators/1.0`), inclusive as regras `allOf` de disponibilidade, classificação e
   evidência.
3. Se falhar, mostra uma tela de erro com o caminho e a mensagem de cada problema, em texto, e
   não desenha nenhum indicador.

Como a CSP do painel não permite `eval`, o validador não pode ser o Ajv compilando o schema no
navegador. No M3 o build gera o validador com o "standalone code" do Ajv (`ajv/dist/standalone`)
a partir do schema, e o resultado entra no bundle como função comum. No M2.2 a mesma
validação roda em Node, no build (`design-system/ferramentas/scripts/validar-dados.mjs`, com
Ajv 2020), e recusa um documento quebrado de propósito como contraprova.

### Proteção contra XSS

* **`dados.js`.** O documento é gravado como
  `window.SDQE_INDICADORES = Object.freeze(<json>);`, com `<`, `>`, `&`, U+2028 e U+2029
  trocados por `\uXXXX` (função `jsonSeguro` em `scripts/build.mjs`). Um texto como
  `</script><script>alert(1)</script>` dentro de um motivo ou de um trecho da spec não fecha o
  script nem vira código. O documento é validado antes de ser gravado.
* **HTML de arquivo único (M5).** Quando o painel for gerado num HTML só, o documento entra em
  `<script type="application/json" id="sdqe-dados">` com o mesmo escape e é lido com
  `JSON.parse(el.textContent)`; nunca entra como código nem como HTML.
* **Na tela.** Todo texto do documento entra com `textContent` ou atributos de dados, nunca com
  `innerHTML`, `insertAdjacentHTML` ou template de HTML. Links montados a partir do documento
  só aceitam fragmentos (`#/...`).
* **CSP.** As páginas têm
  `default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'`.
  Sem script inline, sem `eval`, sem rede. Conferido no Chromium em `file://`: nenhuma violação
  no console.

### Regras que a arquitetura garante

* **Sem recálculo.** `selecionar.ts` só lê campos. Um teste percorre os documentos de exemplo
  e confere que todo número exibido existe como campo do documento (`metric.display`,
  `counts.*`, `numerator`, `denominator`). Somas e porcentagens no frontend reprovam o teste.
* **Contrato fixo.** O painel recusa documento com `indicators_version` diferente de
  `indicators.v1` e mostra o motivo. Se o schema exportado mudar, os tipos gerados mudam e a
  compilação aponta o que quebrou.
* **Texto como texto.** Tudo que vem do documento (trechos da spec, motivos, nomes de teste)
  entra com `textContent`, nunca como HTML.
* **Dados simulados marcados.** Os documentos de exemplo montados à mão levam
  `data_origin = simulado` e aparecem com a faixa "Dados simulados".
* **Sem CDN.** Bootstrap, AdminLTE, Chart.js, ícones e a fonte entram no pacote. Licenças:
  AdminLTE MIT, Bootstrap MIT, Bootstrap Icons MIT, Chart.js MIT, Source Sans 3 OFL 1.1.

### Testes

| Nível | Ferramenta | O que cobre |
|---|---|---|
| Unidade | vitest | `selecionar`, `estados`, `rotas` e filtros |
| Contrato | geração de tipos no CI | o schema exportado e os tipos do frontend batem |
| Navegador | Playwright | cada tela com documentos reais das demos Python e TS e um documento simulado com todos os estados |
| Acessibilidade | axe-core no Playwright | contraste e rótulos; estados com texto além da cor |

### O que toca o SDQE

A alternativa A não muda cálculos, o núcleo nem `indicators.v1`. Ela precisa de duas coisas
fora do núcleo, que ficam para o M5 e pedem aprovação:

1. Os arquivos compilados como dados do pacote (`src/sdqe/painel/static/`).
2. O comando `sdqe painel --saida DIR`, que copia o painel e grava `dados.js` a partir do
   documento já gerado.

Até o M5 o painel é uma pasta separada no repositório, aberta com um `dados.js` gerado pelo
build ou pelo seletor de arquivo.

## 4. Decisão

Alternativa **A**, aprovada: TypeScript compilado com esbuild para um script clássico, CSS do
AdminLTE compilado com o tema do SDQE em Sass, tudo empacotado e aberto em `file://`.

## 5. Decisões aprovadas

1. Alternativa A.
2. Painel aberto em `file://` com `dados.js` e seletor de arquivo; sem servidor.
3. Assets locais, sem CDN, no painel do SDQE. O catálogo do Design System copiado do AdminLTE
   (`design-system.html`, aba Overview e Components) continua usando o CDN como o original.
4. Chart.js para gráficos; Vitest, Playwright e axe-core para testes.

## 6. O que o M2.2 já montou

Em `design-system/ferramentas/` (Node só para quem mantém; nada disso vai para o pacote):

| Script | O que faz |
|---|---|
| `npm run build` | compila `scss/sdqe.scss` (tema sobre o Sass do AdminLTE 4.10.4) para `assets/sdqe/css/sdqe.min.css`; copia AdminLTE JS, Bootstrap, Bootstrap Icons, Chart.js e Source Sans 3 para `assets/sdqe/vendor/` com as licenças; valida o documento simulado e grava `dados.js` com escape |
| `npm run validar:dados` | valida o documento simulado (identificadores, schema com Ajv 2020, `data_origin = simulado`) e confere que um documento quebrado é recusado |
| `npm run validar:navegador` | abre as páginas no Chromium por `file://` e confere console e CSP, requisições externas, campos contra o documento, axe-core (WCAG 2.1 A e AA) e tira screenshots claro e escuro |

O TypeScript, as rotas e os testes Vitest entram no M3, com o código do Overview.

## 7. Roteiro

| Marco | Escopo |
|---|---|
| M2 | Design System: extração do AdminLTE, catálogo, tema SDQE, proposta visual do Overview (esta etapa) |
| M3 | Implementação do Overview em TypeScript, lendo qualquer documento `indicators.v1` válido |
| M4 | Relatórios detalhados (Quality Report, Traceability Matrix, Test Execution, Specification Mutation, Change Impact, Quality Gate) |
| M5 | Integração definitiva: arquivos no pacote Python e comando `sdqe painel` ; geração local e integrada ao fluxo, sem CI/CD (atualizado em 06/12/2026: `docs/dashboard/ROADMAP.md`) |
