# Changelog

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
