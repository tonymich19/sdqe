# Proposta de stack e arquitetura do Dashboard SDQE (M2.4)

Status: **proposta para aprovação**. Nada foi implementado. A escolha final é do Tony.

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
fora do núcleo, que ficariam para o M3 e pedem aprovação:

1. Os arquivos compilados como dados do pacote (`src/sdqe/painel/static/`).
2. Um comando novo, por exemplo `sdqe painel --saida DIR`, que copia o painel e grava
   `dados.js` a partir do documento já gerado.

Se a preferência for não tocar no pacote agora, o painel pode começar como pasta separada no
repositório, aberta pelo seletor de arquivo, e o comando entra depois.

## 4. Recomendação

Alternativa **A**: TypeScript compilado para um script clássico, CSS do AdminLTE compilado com
o tema do SDQE, tudo empacotado e aberto em `file://`. Ela é a única que junta abertura
offline, fidelidade ao AdminLTE e checagem do contrato na compilação; o custo é ter Node no
ambiente de quem mantém o frontend e um job a mais no CI.

Se Node no repositório não for aceitável, a segunda opção é **B**, sabendo que o tema do SDQE
fica parcial e que não há checagem automática contra o contrato.

## 5. Decisões para aprovar

1. Alternativa A (ou B).
2. Painel aberto em `file://` com `dados.js` e seletor de arquivo; sem servidor.
3. Assets empacotados, sem CDN, no painel do SDQE (o catálogo do Design System continua usando
   o CDN do AdminLTE como está).
4. No M3: arquivos compilados dentro do pacote e o comando `sdqe painel`, ou começar como pasta
   separada.
