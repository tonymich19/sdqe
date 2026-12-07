# Protocolo do benchmark: análise semântica opcional (A × B × C)

Versão 1, 07/12/2026. Pedido do Tony às 10:47 UTC. Branch `claude/project-thread-coaas9`. Sem merge na `main`, sem release.

## 1. Pergunta

Dá para tornar a análise semântica opcional no SDQE, reduzindo custo, tempo e complexidade, sem comprometer de forma significativa as demais funcionalidades de Quality Engineering?

## 2. Cenários

| Cenário | Comando do ciclo | IA |
| --- | --- | --- |
| **A**, baseline | `sdqe ciclo --mutacao` | análise, decomposição e revisão semânticas, comparação com o PRD e geração de testes |
| **B**, sem análise semântica | `sdqe ciclo --sem-analise-semantica --mutacao` | só a geração de testes (e a análise do PRD, se houver pergunta nova) |
| **C**, sem IA | `sdqe ciclo --sem-ia --mutacao` | nenhuma |

Depois do ciclo, os três cenários rodam os mesmos passos: `sdqe qualificar --repeticoes 3`, `sdqe mutar-spec --sem-ia` e `sdqe indicadores`.

O C é referência de custo e capacidade. Ele não gera testes, então não é comparado com o B como se fosse a mesma coisa.

## 3. Projetos

| Projeto | Origem | Commit | Spec SDQE | Testes existentes | Licença e regra de uso |
| --- | --- | --- | --- | --- | --- |
| Demo de estoque Python | `exemplos/demo-estoque-python` | branch | do repositório (3 RF, 6 CA) | suíte de referência versionada (gerada antes pelo SDQE) | do SDQE |
| Demo de estoque TypeScript | `exemplos/demo-estoque-ts` | branch | do repositório (3 RF, 6 CA) | idem | do SDQE |
| Invoice Application (backend FastAPI) | github.com/okidijimmy200/-invoice-application | `adea49f` | spec v6 da rodada 6, PRD, decisões v3, perguntas e aprovações da avaliação anterior (4 RF, 18 CA) | `backend/tests` do projeto (10 testes) | sem licença declarada: uso local, nada do projeto nem da spec derivada é gravado no repositório |
| SpecDD Benchmark (JS, Jest) | github.com/specdd/benchmark | `ef01dc7` | conversão mecânica das specs `.sdd` (3 RF, 39 CA) | `tests/` do projeto (44 testes) | Apache-2.0 |
| PricePulse | repositório privado do Tony | — | — | — | **fora até o Tony decidir** (ver seção 10) |

Os materiais do Invoice e do SpecDD ficam fora do repositório (pasta de materiais do projeto) e são passados com `--materiais`. Os clones ficam fora do repositório e são passados com `--externos`.

As specs são as reais, com o código implementado. O benchmark não usa o Golden Dataset semântico: o objetivo é medir o fluxo inteiro.

## 4. Estado inicial (controle)

- **S0** (A e B): o projeto no commit fixo, sem nenhum teste gerado pelo SDQE e sem `.sdqe/`. A pasta de testes gerados começa vazia.
- **S0 + testes existentes** (C): o C não gera testes, então executa os testes que o projeto já tem. No Invoice e no SpecDD é a suíte própria do projeto (`test_paths` aponta para ela). Nas demos, que não têm suíte própria, é a suíte de referência versionada, que o SDQE gerou numa rodada anterior: isso é reutilização de resultado histórico e está declarado como desvio D-01.

Cada execução (projeto × cenário × repetição) usa uma **cópia própria** do projeto, com `.sdqe/` novo. Nenhum artefato de um cenário chega a outro. As dependências (`node_modules`, venv do Invoice) são compartilhadas só para leitura.

## 5. Variáveis fixas

| Variável | Valor |
| --- | --- |
| Commits dos projetos | os da tabela da seção 3 |
| Specs, PRD, decisões, aprovações | os mesmos arquivos em todos os cenários |
| Modelo de IA | `opus` em A e B (o modelo efetivo é registrado no manifest) |
| Claude CLI | o mesmo executável em A e B (no Windows: `claude.exe` do prefixo `cli336`) |
| Configuração | mesmo `sdqe.json` gerado pelo executor; só o modo do ciclo muda (e `test_paths` no C) |
| Mutantes de código | mesmos operadores e mesma amostra (`max_mutants`), aplicados ao mesmo código |
| Mutantes de spec | mesmos operadores determinísticos (`mutar-spec --sem-ia`) |
| Versão do SDQE | o commit da branch, gravado em `execucao.json` |

## 6. Métricas

Todas são lidas dos artefatos que o SDQE grava. Nada é estimado na coleta.

| Métrica | Fonte |
| --- | --- |
| Custo, chamadas, tokens (entrada, saída, cache), tempo da IA, custo por etapa | `manifest.llm` de cada comando |
| Tempo total e por comando | relógio do executor (`execucao.json`) |
| Testes planejados, arquivos gerados e rejeitados | `generation.json` |
| Testes executados, aprovados, reprovados, com erro, sem critério | `execution.json` |
| Cobertura dos critérios (com teste, integral), critérios bloqueados | `coverage.json`, `analysis.json` |
| Mutation Score de código e de spec | `mutation.json`, `spec_mutation.json` |
| Qualidade dos testes (escada: executável, passou, qualificado, estável) | `test_quality.json` (3 repetições) |
| Quality Gate (status, código, motivos, dimensões não avaliadas) | `manifest.quality_gate`, `dimensoes.json` |
| Estabilidade entre repetições | Jaccard dos critérios com teste aprovado e dos critérios bloqueados; gate igual nas repetições; desvio padrão das métricas numéricas |
| Precisão da rastreabilidade, defeitos reais, falsos positivos e negativos | **adjudicação humana** em `adjudicacao.csv` (uma linha por teste; nada vem preenchido) |
| Funcionalidades indisponíveis | `CAPABILITY-MATRIX.md` e `dimensoes.json` |

Qualidade dos testes, além da quantidade: escada de qualificação, Mutation Score (os testes matam mutantes?), adjudicação de cada teste (verifica mesmo o critério? o rastreio está certo?) e, para os critérios ambíguos que o A bloqueia e o B testa, se o teste do B fixou uma interpretação arbitrária.

## 7. Adjudicação

O Claude não adjudica os próprios resultados. A folha `adjudicacao.csv` traz, para cada teste executado, o critério declarado, o resultado e a mensagem. A pessoa marca: rastreio correto (sim/não), verifica o critério (sim/parcial/não) e, para falhas, defeito real ou falso positivo. Sem adjudicação, essas métricas aparecem como "não medidas".

## 8. Fases

1. **Piloto econômico**: 1 repetição de A e B nos 4 projetos públicos. C com 3 repetições (custo zero).
2. **Ampliação**, só depois da aprovação do Tony: mais 2 repetições de A e B (3 por cenário).
3. Opcional, com autorização separada: `mutar-spec` com IA em A e B (mutação de spec que depende da suíte gerada).

## 9. Regras de custo e autorização

- O executor não chama a IA sem `--executar`. A e B só rodam com ele.
- Antes de cada fase paga, o custo é estimado (COST-BENEFIT-ANALYSIS.md, seção 1) e o Tony aprova **em texto, na conversa** (o modo automático do Windows não aceita só o cartão).
- O login é da assinatura Max: os valores em US$ são o preço equivalente de API que o CLI registra, não cobrança à parte.
- Teto por fase: se o custo acumulado passar do teto aprovado, a fase para e o relatório usa o que já rodou.

## 10. Onde roda

- **C**: no container (sem IA). Feito em 07/12.
- **A e B**: no Windows do Tony, por Remote Control, em `C:\repository\sdqe-validacao-020`, com o `claude.exe` do prefixo `cli336`. O CLI do container não tem login. Os três cenários de um mesmo projeto rodam na mesma máquina; o C é repetido lá para o tempo ser comparável.
- **PricePulse**: o projeto é privado e o SDQE é público. A proposta é usar uma cópia local no Windows, sem gravar nada dele no repositório nem nos resultados versionados (só números agregados). Só entra se o Tony confirmar.

## 11. Desvios declarados

| ID | Desvio | Efeito |
| --- | --- | --- |
| D-01 | No C das demos, os "testes existentes" são a suíte gerada antes pelo SDQE | O C das demos mostra o que o fluxo determinístico faz com uma suíte rastreada; não mostra o que o SDQE gera sem IA (nada) |
| D-02 | No C, `test_paths` aponta para a suíte própria do Invoice e do SpecDD | É a única configuração que muda entre os cenários; necessária para "testes existentes" |
| D-03 | `mutar-spec` roda sem IA no piloto | Sem IA os mutantes de spec ficam "sem implementação" e o score de spec é N/A nos três cenários. A comparação de mutação de spec fica para a fase 3 |
| D-04 | O tempo do C no container não é comparável ao tempo de A e B no Windows | O C é repetido no Windows junto com A e B |

## 12. Reprodução

```bash
# no container ou no Windows, na raiz do SDQE (branch claude/project-thread-coaas9)
python -m benchmark.semantica_opcional.bench rodar --saida <saida> \
  --projetos demo-py demo-ts invoice specdd --cenarios C --repeticoes 3 \
  --externos <clones> --materiais <materiais> --python <python do Invoice>

# A e B (pagos): só depois da autorização
python -m benchmark.semantica_opcional.bench rodar --saida <saida> \
  --projetos demo-py demo-ts invoice specdd --cenarios A B --repeticoes 1 \
  --externos <clones> --materiais <materiais> --python <python do Invoice> \
  --executavel <claude.exe> --modelo opus --executar

python -m benchmark.semantica_opcional.bench coletar --saida <saida>
```

Clones: `git clone https://github.com/okidijimmy200/-invoice-application invoice && git -C invoice checkout adea49f`; `git clone https://github.com/specdd/benchmark specdd && git -C specdd checkout ef01dc7`, depois `npm install --ignore-scripts` e `npm install --no-save --ignore-scripts jest-junit` dentro do `specdd`. Venv do Invoice: `pip install -r invoice/backend/requirements.txt`.
