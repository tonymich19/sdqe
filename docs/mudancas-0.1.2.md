# SDQE 0.1.2: defeitos corrigidos

Versão de estabilização, sem funcionalidade nova fora do escopo pedido. Os defeitos vieram da
inspeção da 0.1.1 (04/12/2026), reproduzidos antes da correção com o CLI falso dos testes e com
o Claude CLI real. Cada linha diz o teste de regressão. Todos os testes novos foram escritos
antes da correção e falharam (13 falhas registradas em
`sdqe-v012-entrega/tdd-vermelho-estados.txt`, fora do repositório).

Testes: `tests/unit/test_estados.py`, salvo onde outro arquivo é citado.

## Estados das etapas e códigos de saída

| ID | Defeito na 0.1.1 | Correção na 0.1.2 | Teste de regressão |
| --- | --- | --- | --- |
| D-01 | geração com todos os requisitos bloqueados antes de executar (versão do CLI) ficava `ok` | `generation: bloqueado`; a execução fica `bloqueado`; status `incompleta`, código 2 | `test_geracao_toda_bloqueada_nao_e_ok` |
| D-02 | geração 100% rejeitada por falha real da IA ficava `ok` | `generation: falhou` | `test_geracao_toda_rejeitada_por_falha_real_e_falhou` |
| D-03 | execução sem nenhum teste ficava `ok` e mostrava "Execução: 0/0 passaram" | `execution: falhou`, erro `nenhum_teste_executado`, console "Execução: nenhum teste executado" | `test_execucao_sem_nenhum_teste_falhou` |
| D-04 | sem teste executado, a cobertura mostrava "0 de N" e "Critérios sem teste" (P-11 voltava pelo ciclo) | cobertura **não medida**: `measured: false`, critérios `nao_medido`, nenhum critério em `uncovered_criteria` | `test_geracao_toda_bloqueada_nao_e_ok`, `test_execucao_sem_nenhum_teste_falhou`, `tests/integration/test_aprovacao_testes.py::test_analisar_sem_execucao_diz_cobertura_nao_medida` |
| D-05 | impacto no primeiro ciclo ficava `pulado`, como se tivesse sido desligado | `nao_aplicavel` | `test_estados_e_codigo_de_saida_coerentes`, `tests/integration/test_cycle.py` |
| D-06 | revisão semântica impedida antes de enviar dados ficava `falhou` e o console dizia "revisão semântica falhou" | `analysis_semantic: bloqueado`; console "revisão semântica bloqueada (nenhum dado do projeto enviado)" | `test_revisao_semantica_bloqueada_aparece_como_bloqueada`, `tests/unit/test_isolamento.py::test_ciclo_com_isolamento_violado_para_a_ia_e_segue_sem_ela` |
| D-07 | só `falhou` deixava a execução `incompleta`; estados não distinguiam bloqueio, pulo e não aplicável | estados `ok`, `falhou`, `parcial`, `bloqueado`, `pulado`, `nao_aplicavel`; `incompleta` (código 2) se algum estiver `falhou`, `parcial` ou `bloqueado`; console lista "Etapas não concluídas" | `test_estados_e_codigo_de_saida_coerentes` e os anteriores |
| D-08 | "rejeitado  (" com espaço duplo no console | texto sem espaço duplo | `test_geracao_toda_bloqueada_nao_e_ok` |

## Métricas de IA

| ID | Defeito na 0.1.1 | Correção na 0.1.2 | Teste de regressão |
| --- | --- | --- | --- |
| D-09 | bloqueio antes de abrir sessão contava como "1 chamada" e "1 sessão" | manifest `llm` com `requests`, `preventive_blocks`, `attempts`, `sessions_opened`, `probes`, `calls_made`, `failures`; bloqueio preventivo zera sessões, sondas, chamadas, falhas e tokens; cada registro de chamada diz `preventive`, `session_opened`, `probe_sent`, `prompt_sent` | `test_metricas_com_bloqueio_preventivo_ficam_zeradas`, `test_metricas_violacao_na_sonda_abre_sessao_sem_chamada`, `test_metricas_sessao_isolada`, `test_sonda_versao_nao_validada_nao_abre_sessao` |
| D-10 | o benchmark contava bloqueios preventivos como chamadas (e no denominador de JSON válido) | só tentativas reais | `test_benchmark_nao_conta_bloqueio_preventivo_como_chamada` |

## Diagnóstico e mensagens

| ID | Defeito na 0.1.1 | Correção na 0.1.2 | Teste de regressão |
| --- | --- | --- | --- |
| D-11 | `sdqe diagnosticar` imprimia o mesmo erro duas vezes (achado e erro) | o erro só aparece se não estiver entre os achados | `test_diagnosticar_sem_duplicacao_e_sem_corte` |
| D-12 | a mensagem dizia "Rode `sdqe diagnosticar`" dentro do próprio `diagnosticar` | a dica fica só no console dos outros comandos | `test_diagnosticar_sem_duplicacao_e_sem_corte`, `test_diagnosticar_violacao_sem_auto_referencia` |
| D-13 | mensagens de isolamento cortadas em 200 e 300 caracteres e no máximo 6 achados ("…Nenhum") | sem corte | `test_console_de_isolamento_sem_corte`, `test_diagnosticar_sem_duplicacao_e_sem_corte` |
| D-14 | "isolamento do Claude CLI violada" (concordância) | "violado" / "inconclusivo" | `test_diagnosticar_violacao_sem_auto_referencia` |
| D-15 | `diagnosticar` saía com 2 (erro de uso) para versão do CLI não validada | sai com 1 (bloqueada); 2 fica para CLI ausente ou sem login | `test_diagnosticar_sem_duplicacao_e_sem_corte` |
| D-22 | evidência dos sobreviventes da mutação da spec cortada em 160 caracteres ("a spec precisaria"), texto do mutante em 120 e erros em 300 | sem corte | `test_evidencia_de_sobrevivente_da_mutacao_da_spec_sem_corte` |
| D-16 | falha de autenticação com chave em `llm.env_extra` só sugeria `claude auth login` | a mensagem cita também a chave repassada | validação real (cenário de autenticação) |
| — | mensagens sanitizadas (já corretas na 0.1.1) | mantido | `test_mensagens_do_console_sao_sanitizadas` (token fictício no erro do CLI não aparece no console) |

## Build e demos

| ID | Defeito na 0.1.1 | Correção na 0.1.2 | Teste de regressão |
| --- | --- | --- | --- |
| D-17 | numa distribuição ZIP sem `.git`, o build saía `desconhecido`; o instalador gravava "git desconhecido" | `scripts/empacotar.sh` grava `src/sdqe/BUILD` (versão, commit, data) no ZIP; `pyproject` empacota o `BUILD`; o instalador não sobrescreve o `BUILD` do ZIP | `test_build_empacotado_no_pacote`, `test_build_lido_do_arquivo` e instalação real do ZIP |
| D-18 | as demos não fixavam o modelo (o resultado dependia do padrão da conta) | `"llm": {"model": "opus"}` nas duas demos; o usuário pode trocar ou remover | `test_demos_fixam_o_modelo` |

## Cobertura e governança

| ID | Defeito na 0.1.1 | Correção na 0.1.2 | Teste de regressão |
| --- | --- | --- | --- |
| D-19 | `--exigir-oficial` passava (código 0) com `--sem-execucao`, sem cobertura medida | o gate sai com 1 quando a cobertura não foi medida | `test_gate_nao_aceita_cobertura_nao_medida` |
| D-20 | a cobertura não distinguia teste qualificado de experimental | origem `qualificada` (nível `qualificado` na última `sdqe qualificar`, presa ao SHA-256 do arquivo); não conta como oficial no gate; perde o valor se o teste muda | `test_qualificada_nao_e_oficial_no_gate`, `test_qualificacao_perde_valor_se_o_teste_muda` |
| — | aprovação humana para oficializar (já correta) | mantida: só `aprovar-testes` e `aprovar-suite`, por pessoa | `tests/integration/test_aprovacao_testes.py` |

## Isolamento (endurecimento)

| ID | Achado | Mudança | Teste de regressão |
| --- | --- | --- | --- |
| D-21 | o plugin embutido `agents-md` roda em todo turno, mesmo com o perfil; ele não lê AGENTS.md/CLAUDE.md só porque a memória de projeto está desligada | sessão **inconclusiva** (`contexto_de_projeto_nao_confirmado`) se o módulo rodar sem o log confirmar a memória desligada | `test_agents_md_embutido_com_memoria_de_projeto_desligada_e_aceito`, `test_agents_md_embutido_sem_confirmar_memoria_desligada_e_inconclusivo` |

Investigação completa dos embutidos: `docs/validacao-isolamento-cli.md`, seção "Plugins, hooks
e skills embutidos no CLI (v0.1.2)". A lista de versões validadas continua só com 2.1.336.

## Compatibilidade

- Comandos e formatos continuam. Campos novos: `CoverageReport.measured`,
  `CriterionCoverage.status = nao_medido`, origem `qualificada`, `TestQuality.file_sha256`,
  estados `bloqueado` e `nao_aplicavel` em `steps`, campos de bloqueio e sessão em cada chamada
  de `llm.calls_detail`.
- `LLMUsageSummary.calls` saiu; use `requests` (pedidos) ou `calls_made` (prompts enviados).
- Execuções que antes saíam com 0 ou 1 podem sair com 2 quando a geração inteira foi rejeitada
  ou nenhum teste rodou: isso era sucesso falso.
- `sdqe diagnosticar` com versão não validada sai com 1 em vez de 2.
