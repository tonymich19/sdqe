# SDQE 0.2.0 — Plano de regressão

Inventário das regressões obrigatórias. O mapeamento item → teste está na coluna
`regression_test_id` de `TRACEABILITY.csv`, e o verificador confere que cada teste citado
existe (AC-001). Este arquivo diz **quando** e **como** cada grupo roda.

## 1. Em todo commit (CI e `scripts/verificar.sh`)

- Suíte completa (`pytest --cov --cov-fail-under=90`), incluindo os 23 testes da 0.1.2 em
  `tests/unit/test_estados.py`, os de isolamento em `tests/unit/test_isolamento.py`, gate
  (`tests/unit/test_quality_gate.py`), cobertura/aprovação
  (`tests/integration/test_aprovacao_testes.py`), indicadores e schemas.
- Verificador da matriz (modo padrão).
- Baseline: 925 aprovados, 1 pulado, 93,53% (`evidence/m0/baseline-verificar.txt`). Qualquer
  queda no número de testes aprovados sem justificativa registrada é regressão.

## 2. Itens sem teste automatizado (AC-002, a fazer na M6)

| Item | Hoje | Plano |
| --- | --- | --- |
| HIST-008 (P-08) resíduos em `~/.claude/projects` | validação real de 04/12 (0 → 0) | teste `live` que conta arquivos antes e depois de um ciclo com IA real + evidência |
| HIST-012 (P-12) autenticação no instalador | manual | teste do `instalar.sh` com CLI falso: mostra versão e "Autenticado: sim/não", sem segredo |
| HIST-013 (P-13) Quickstart reproduzível | log de ambiente limpo de 04/12 | roteiro do README em diretório temporário, sem rede para a IA (só até a análise estrutural) + evidência com IA real |
| HIST-028 instalação limpa e reinstalação | validação real da 0.1.2 | script em venv temporária: instalar ZIP, `sdqe --version`, reinstalar, conferir BUILD |
| D-16 dica de `env_extra` na falha de autenticação | validação real | teste com CLI falso que devolve erro de autenticação com chave em `env_extra` |

## 3. Na M6 (regressão e segurança)

1. Suíte completa + `--estrito` do verificador (deve listar só pendências conhecidas).
2. IA real com CLI validado (DEC-05): `sdqe diagnosticar`, `pytest -m live` (`SDQE_LIVE=1`),
   uma demo Python e uma TS de ponta a ponta, com contagem de resíduos.
3. Caminhos de falha: versão não validada, violação na sonda, sessão sem `init`, política que
   impõe MCP, autenticação com chave fictícia.
4. Manifests e migração: artefatos gravados pela 0.1.2 e 0.1.3 (fixtures
   `tests/fixtures/schemas-0.1.2/` e demos) lidos pela 0.2.0 sem mudar a interpretação.
5. `indicators.v1` das demos validado contra o schema publicado (AC-180).
6. Golden atual (`golden/casos.json`, 26 casos) sem IA e com IA: nenhum caso aprovado pode
   passar a falhar.
7. Pacote: `scripts/empacotar.sh` duas vezes (mesmo SHA-256), instalação limpa e reinstalação.

## 4. Regra para defeito novo

Teste que reproduz → falha registrada em `evidence/` → correção → teste e regressão
relacionada → matriz atualizada (seção 24 do prompt).

## 5. Avaliador do Golden (05/12/2026)

8. `python scripts/mutacao_avaliador.py --comparar-com 4c9af7e`: base aprovada e 12/12
   mutações materiais detectadas (antes: 5/12). Roda também em `pytest`
   (`tests/unit/test_mutacao_avaliador.py`).
9. Antes da reservada: `golden_v2.fixture_problems` sem problema em nenhum caso de
   desenvolvimento; matriz `RUNNER_AUDIT.md` cobrindo todo campo do modelo.

## 6. Rodada 3 (05/12/2026, DEC-14)

10. Regressões novas: `test_rodada3_runner.py`, `test_gherkin_exemplos.py`,
    `test_implicita_classificacao.py`, `test_decomposicao_equivalente.py`,
    `test_dependencias_tipos.py`, `test_cobertura_atomicidade.py`,
    `test_variacoes_sinteticas.py` (AC-251..265). Cada uma começou vermelha
    (`evidence/m7d/tdd-vermelho-*.txt`).
11. `scripts/verificar.sh`: 1282 aprovados, 2 pulados, cobertura 94,02%
    (`evidence/m7d/verificar-rodada3.txt`).
12. `python scripts/mutacao_avaliador.py --comparar-com c3996f7`: 16/16; o avaliador de
    c3996f7 reprova a própria base, então as detecções dele não valem
    (`evidence/m7d/mutacao-avaliador.txt`).

## 7. Rodada 4 (05/12/2026, DEC-15, HUM-016)

13. Regressões novas: `tests/unit/test_rodada4.py` (AC-266..271, 27 testes). Começaram
    vermelhas: 24 falhas antes da mudança (`evidence/m7e/tdd-vermelho-mud01-06.txt`); as 3
    que já passavam fixam o comportamento que não podia mudar (resultado esperado fica
    indeterminado, detalhe não escrito segue dispensável, parte não localizável fica pendente).
14. Teste antigo alterado por mudança de regra (MUD-04): `test_causas_raiz_020.py::test_qualificador_vago_fora_do_trecho_fica_retido_e_o_resultado_segue`.
15. `scripts/verificar.sh`: 1309 aprovados, 2 pulados, 94,09% (`evidence/m7e/verificar-rodada4.txt`).
16. `python scripts/mutacao_avaliador.py --comparar-com 0b90477`: atual 16/16; avaliador
    inalterado (`evidence/m7e/mutacao-avaliador.txt`, com a nota sobre a coluna de comparação).

