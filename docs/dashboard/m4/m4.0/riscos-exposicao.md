# M4.0 — Riscos de exposição de dados sensíveis (indicators 1.1)

Ajuste 8 da aprovação do M4.0 (06/12/2026) e princípio 3.7 (privacidade) da Constituição 1.1.0,
Art. XIV. Este documento diz o que o contrato 1.1 passa a copiar, de onde vem, que proteção já
existe e o que fica por conta de quem compartilha o relatório. Não muda fórmula, gate nem código.

## 1. O que muda em relação ao 1.0

No 1.0, o `indicators.json` levava estados, contagens, identificadores e ponteiros para as
evidências, mas quase nenhum texto livre. No 1.1, `detail` e `evidence[].excerpt` copiam texto
dos artefatos da execução para que o painel mostre a investigação sem abrir outros arquivos. O
painel é um HTML estático com os dados embutidos: quem recebe o arquivo recebe o texto.

A tabela completa campo → fonte está em [docs/indicadores-detalhe.md](../../../indicadores-detalhe.md).

## 2. Campos novos que carregam texto livre

| Origem | Campos do 1.1 | O que pode conter |
|---|---|---|
| Especificação (`analysis.json`, `coverage.json`, `spec_mutation.json`) | `detail.message`, `suggestion`, `term`, `text`, `note`, `requirement_title`, `original_text`, `mutated_text`, `rationale`; `excerpt` do critério | Regras de negócio, nomes de clientes, valores, limites internos, nomes de sistemas |
| Execução dos testes (`execution.json`) | `detail.message`, `excerpt` do resultado | Mensagem de erro e trecho de traceback: caminhos locais, nomes de máquina e usuário, valores de variáveis, dados de teste, às vezes conteúdo de requisição ou de banco |
| Mutação de código (`mutation.json`) | `original`, `replacement`, `file`, `excerpt` | Trechos do código-fonte da aplicação |
| Registros humanos (`registros_humanos.json`, roteiros manuais) | `traceability[]` e `failure_reviews[]` (`author`, `reviewed_by`, `reviewed_at`), `manual_result.observed`, `executed_by`, `reclassification.by`/`confirmed_by` | Nomes ou identificadores de pessoas, datas, observações escritas à mão |
| Impacto de mudança (`impact.json`) | `previous`/`current` (`spec_path`, `label`, `git_commit`, hashes) | Caminho da especificação na máquina, rótulos de versão, commit |
| Contexto do gate (`manifest.json`, `coverage.json`) | `risk_gate`, `exceptions` | Política de risco do projeto e critérios liberados por exceção |

Hashes, IDs de requisito e critério e contagens já existiam no 1.0 e não são tratados aqui.

## 3. Proteção que já existe

- **Mascaramento na gravação dos artefatos.** Todo artefato da execução gravado pelo pipeline
  (`Pipeline.save`, `src/sdqe/pipeline.py`) passa por `redact_obj` (`src/sdqe/redaction.py`):
  chaves privadas, tokens conhecidos (`sk-`, `ghp_`, `github_pat_`, AWS, Slack, JWT, Bearer),
  atribuições do tipo `senha=…`/`token=…` e valores de variáveis de ambiente com nome de segredo
  viram `[REDACTED]`. Isso inclui `registros_humanos.json`, que o ciclo grava como etapa.
- **O 1.1 só copia.** `detail` e `excerpt` são cópias de artefatos já mascarados; o
  `--verificar` exige igualdade com a fonte. Um texto que não está no artefato não pode entrar
  no `indicators.json` sem que a verificação acuse `detalhe_divergente` ou `trecho_divergente`.
- **Trecho limitado.** `excerpt` tem no máximo 500 caracteres e só existe para quatro
  ponteiros (critério, resultado, mutante de código, mutante de spec).
- **Painel sem rede.** O painel abre em `file://`, com CSP e sem CDN (M2/M3): os dados não saem
  da máquina por conta do painel. Todo texto é escapado antes de entrar no HTML (XSS, M2).
- **Sem IA no caminho.** `sdqe indicadores` e o painel não chamam modelo de linguagem: nada do
  conteúdo é enviado a um serviço externo por eles.

## 4. Riscos que continuam

| Id | Risco | Por que o mascaramento não cobre | Tratamento |
|---|---|---|---|
| RX-01 | Mensagem de erro de teste com dado pessoal ou de cliente (CPF, e-mail, nome, endereço) | `redact` procura credenciais, não dados pessoais | Documentado; usar dados sintéticos nos testes; revisar antes de compartilhar |
| RX-02 | Segredo fora dos padrões conhecidos (senha sem rótulo, token de formato próprio) | O mascaramento é por padrão e é defesa em profundidade, não garantia (diz o próprio módulo) | Documentado; não colocar segredo em mensagens de asserção |
| RX-03 | Código-fonte proprietário em `mutation.json` (`original`, `replacement`) | Não é segredo, é conteúdo: não se mascara | Documentado; o relatório é tão sensível quanto o código |
| RX-04 | Regra de negócio confidencial na especificação | Idem | Documentado; o relatório é tão sensível quanto a spec |
| RX-05 | Nome de pessoa em registro humano (`author`, `reviewed_by`, `executed_by`, `confirmed_by`) | É o próprio dado da autoria, exigido pela rastreabilidade (Art. V) | Documentado; preferir identificador funcional quando o relatório sair da equipe |
| RX-06 | Caminho local e nome de usuário em traceback e em `spec_path` | Não tem padrão de segredo | Documentado |
| RX-07 | Artefato editado à mão depois da gravação, sem passar pelo mascaramento | A edição fora do SDQE muda o hash; a seleção e a integridade acusam | Já coberto pela integridade (hash e frescor) |
| RX-08 | Ambiente diferente entre gravação e geração | `redact` usa as variáveis de ambiente do momento da gravação; o `indicadores` não mascara de novo (mascarar de novo quebraria a igualdade com a fonte) | Documentado; decisão D-M40-07 abaixo |

## 5. Compartilhamento do relatório

- O `indicators.json` 1.1 e o painel gerado a partir dele têm a mesma sensibilidade que a
  especificação, o código e os logs de teste do projeto, juntos. Tratar como artefato interno.
- Não publicar o painel nem o JSON em repositório público, issue, PR público, chat externo ou
  serviço de terceiros sem revisão. O próprio SDQE não publica nada (princípio 3.6: sem
  dependência de CI/CD).
- Quem precisar de uma versão para fora pode usar a projeção 1.0 (`projetar_1_0`), que remove
  `detail`, zera `excerpt` e mantém só estados, contagens e IDs. Hoje isso é uma função do
  núcleo, não um comando; um `--sem-detalhe` fica como candidato ao M5, se o Tony quiser.
- Nos dados de exemplo do repositório (público) só entram projetos de demonstração
  (`demo-estoque-python`, `demo-ts`, revisão do M1). Nenhum dado de empresa entra em artefato
  público (Art. XIV e seção 12 da diretriz de 06/12).

## 6. Decisão registrada

**D-M40-07.** O `sdqe indicadores` não aplica um segundo mascaramento sobre `detail` e
`excerpt`. Motivo: o detalhe é cópia verificável da fonte (ajuste 1); mascarar de novo, com o
ambiente da geração, criaria divergência entre o relatório e o artefato e esconderia do
`--verificar` a origem do texto. O mascaramento continua num ponto só: a gravação do artefato.
Reversível: se o Tony preferir, um modo de exportação reduzida (projeção 1.0) entra no M5.
