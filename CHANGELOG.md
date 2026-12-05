# Changelog

## Não lançado: P1 — Test Specification e recomendações (05/12/2026)

Desenho aprovado pelo Tony (D-TS-01..05, `docs/test-spec/ESPECIFICACAO.md`). Aditivo: sem
Test Spec, o `ciclo` não muda.

- `sdqe especificar-testes [--sem-ia] [--refazer CA-xxx]`: Test Specification por critério
  liberado, com comportamento (Art. IV), qualidade não funcional e estratégia de execução
  separados; cenário sem trecho literal da spec é descartado.
- `sdqe aprovar-test-spec CA-xxx --por NOME`: revisão humana presa ao hash do critério e dos
  cenários; expira quando um deles muda.
- `ciclo`: cenários aprovados entram no pedido ao gerador; `test_spec.exigir_aprovacao` retém os
  critérios sem Test Spec aprovada (`generation.awaiting_test_spec`).
- `sdqe recomendar`: lacunas de cobertura e recomendações manuais, exploratórias e E2E/API,
  sem IA.
- Schemas novos: `test-spec`, `test-spec-approvals`, `test-spec-run`, `recommendations`.

## 0.1.3 (04/12/2026): camada de indicadores (M1 do dashboard)

Funcionalidade nova, sem frontend. Spec com os critérios CA-001 a CA-109:
`docs/requisitos-indicadores.md`. Explicação: `docs/indicadores.md`.

- `sdqe indicadores [--saida ARQ]`: documento `indicators.v1` com Specification Quality
  (Validation Readiness), Requirement Coverage (e Reviewed Coverage), Specification
  Compliance, Test Pass Rate (e Manual Pass Rate), Code e Specification Mutation Score
  separados e Quality Gate. Classificação, disponibilidade e atualidade ficam em campos
  separados; ausência é N/A, nunca 0% ou 100%. JSON canônico e determinístico.
- `sdqe indicadores --verificar ARQ`: schema, regras do contrato e integridade das evidências
  (ids, artefatos, execuções, JSON Pointers e hashes).
- Quality Gate produzido pelo núcleo e gravado no manifest; o código de saída sai da mesma
  função (equivalência com a 0.1.2 testada).
- `sdqe revisar-falha`: origem confirmada por pessoa, presa aos hashes do critério, do teste e
  do código. O ciclo grava `registros_humanos.json`.
- Manifest com hashes da configuração e dos registros humanos e `data_origin`
  (`real`, `simulado` ou `nao_declarada`); `mutation.json` com suíte e hashes.
- `manifest.json` e `mutation.json` em `schema_version` `1.1`. A compatibilidade é só para
  frente: veja `docs/compatibilidade.md`.
- Schemas publicados para `test_quality`, `spec_mutation`, `testability`, registros humanos,
  rastreabilidade, aprovações e `indicators`.
- Hardening (RF-009): manifest com `inputs.test_files` e `artifact_sha256`; artefato alterado
  depois da execução fica inválido (`artefato_adulterado`); o `file_sha256` de `qualificar` é
  conferido com o arquivo da fonte primária; `sdqe rastrear` grava a revisão das asserções com
  os hashes do teste e dos critérios, e `conforme` só vale com evidência verificável.
  Análise dos mutantes sobreviventes: `docs/evidencias/hardening-m1.md`.

## 0.1.2 (04/12/2026): estabilização e distribuição

Correções, sem funcionalidade nova. Defeito por defeito, com o teste de regressão de cada um:
`docs/mudancas-0.1.2.md`. Validações reais: `docs/evidencias/validacao-0.1.2.md`.

- Estados das etapas: `ok`, `falhou`, `parcial`, `bloqueado`, `pulado`, `nao_aplicavel`. Geração
  bloqueada ou toda rejeitada e execução sem nenhum teste não contam mais como sucesso; o
  impacto no primeiro ciclo é `nao_aplicavel`. Status global e código de saída seguem os estados.
- Métricas de IA separadas: solicitações, bloqueios preventivos, tentativas, sessões abertas,
  sondas, chamadas com dados do projeto, falhas, tokens e custo estimado. Bloqueio antes de
  abrir sessão não conta como sessão nem chamada.
- `sdqe diagnosticar`: sem linhas duplicadas, sem auto-referência, sem corte; versão do CLI não
  validada sai com 1.
- Mensagens de isolamento completas e com concordância correta; dica da chave em `llm.env_extra`
  na falha de autenticação.
- Cobertura "não medida" quando nenhum teste roda; origem `qualificada` (automática, não é
  aprovação); `--exigir-oficial` não aceita cobertura não medida nem qualificada.
- Build no ZIP: `scripts/empacotar.sh` gera o pacote com `src/sdqe/BUILD` e o SHA-256; o
  instalador preserva o build.
- Demos com `"llm": {"model": "opus"}`.
- Isolamento: investigação dos plugins, hooks e skills embutidos no Claude CLI 2.1.336
  (`scripts/laboratorio-isolamento/embutidos.py`); sessão inconclusiva se o plugin embutido
  `agents-md` rodar sem o log confirmar a memória de projeto desligada. Versões validadas: só
  2.1.336.

## 0.1.1 (04/12/2026): correções da avaliação externa da 0.1.0

Isolamento do Claude CLI com sonda sintética na mesma sessão, ambiente mínimo, origem da
cobertura e aprovação humana dos testes, modelo efetivo, tokens e custo registrados, build no
`--version`. Detalhes: `docs/mudancas-0.1.1.md`.

## 0.1.0

Primeira versão: análise da spec, geração e execução de testes, cobertura, impacto, mutação do
código e da spec, Golden Dataset e benchmark.
