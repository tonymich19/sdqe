# SDQE 0.2.0 — Critérios de aceitação

Cada linha é verificável e tem pelo menos um teste. `planejado:` marca um teste que ainda não
existe: o verificador da matriz aceita no modo padrão e reprova no modo `--estrito` (release
gate). Tipos: U unitário, C contrato, I integração, E E2E, M com mocks (CLI falso), R IA real,
S segurança, B benchmark, MU mutação. Todos os critérios são obrigatórios para a 0.2.0, salvo
decisão registrada em `DECISIONS.md`.

O formato da tabela é lido por `scripts/verificar_rastreabilidade.py`: não mude as colunas.

| AC | REQ | Critério | Tipo | Teste |
| --- | --- | --- | --- | --- |
| AC-001 | REQ-01 | Todo teste de regressão citado em `REGRESSION_PLAN.md` e na matriz existe e passa na versão candidata | U | tests/unit/test_rastreabilidade_020.py::test_matriz_atual_e_integra |
| AC-002 | REQ-01 | Os itens sem regressão automatizada (P-08, P-12, P-13, D-16, HIST-028) ganham teste automatizado ou validação real registrada em `evidence/m6/` | U,R | planejado:tests/unit/test_regressoes_020.py::test_instalador_mostra_autenticacao_sem_segredo; planejado:tests/integration/test_live_cli.py::test_ciclo_real_nao_deixa_residuos |
| AC-003 | REQ-02 | O verificador detecta IDs duplicados, achado sem disposição, requisito sem critério, critério sem teste, verificado sem evidência, referência inexistente, pendência impeditiva omitida e aprovação humana sem registro | U | tests/unit/test_rastreabilidade_020.py::test_detecta_ids_duplicados; tests/unit/test_rastreabilidade_020.py::test_detecta_achado_sem_disposicao; tests/unit/test_rastreabilidade_020.py::test_detecta_requisito_sem_criterio; tests/unit/test_rastreabilidade_020.py::test_detecta_criterio_sem_teste; tests/unit/test_rastreabilidade_020.py::test_detecta_verificado_sem_evidencia; tests/unit/test_rastreabilidade_020.py::test_detecta_referencias_inexistentes; tests/unit/test_rastreabilidade_020.py::test_detecta_pendencia_impeditiva_omitida; tests/unit/test_rastreabilidade_020.py::test_detecta_aprovacao_sem_registro |
| AC-004 | REQ-02 | `scripts/verificar.sh` roda o verificador; o modo `--estrito` reprova teste planejado e pendência impeditiva aberta | U | tests/unit/test_rastreabilidade_020.py::test_modo_estrito_reprova_planejados; tests/unit/test_rastreabilidade_020.py::test_verificar_sh_roda_o_verificador |
| AC-010 | REQ-03 | O contrato tem os 11 tipos documentais mínimos | C | tests/unit/test_intake.py::test_tipos_minimos |
| AC-011 | REQ-03 | O tipo declarado pela pessoa prevalece; a sugestão e os marcadores ficam registrados | U | tests/unit/test_intake.py::test_tipo_declarado_prevalece_sobre_sugestao; tests/integration/test_intake_ciclo.py::test_tipo_declarado_invalido_recusado |
| AC-012 | REQ-03 | Documento `unknown` ou `support_report` nunca produz decisão `liberado` nem cobertura | U | tests/integration/test_intake_ciclo.py::test_documento_desconhecido_nao_e_liberado |
| AC-013 | REQ-03 | Checklist de processo e plano de teste não recebem alertas de comportamento funcional | U,M | tests/integration/test_intake_ciclo.py::test_checklist_nao_recebe_alertas_funcionais |
| AC-014 | REQ-03 | Documento híbrido preserva e analisa as seções funcionais | U | tests/integration/test_intake_ciclo.py::test_hibrido_preserva_secoes_funcionais |
| AC-020 | REQ-04 | O formato RF/CA atual gera o mesmo `SpecDocument` da 0.1.3 nas demos e fixtures | U | tests/unit/test_normalizacao.py::test_rf_ca_compativel_com_0_1_3 |
| AC-021 | REQ-04 | Todo elemento normalizado tem `source_id`, linhas e trecho original literal | U | tests/unit/test_normalizacao.py::test_elementos_tem_origem_textual; tests/unit/test_normalizacao.py::test_caso_manual_vira_passos_e_resultados; tests/unit/test_normalizacao.py::test_tipo_sem_normalizacao_dedicada_registra_limitacao |
| AC-022 | REQ-04 | Gherkin preserva Background, ordem dos passos e tabelas Examples | U | tests/unit/test_normalizacao.py::test_gherkin_preserva_background_e_tabelas |
| AC-023 | REQ-04 | Prosa isolada não vira critério de aceitação | U | tests/unit/test_normalizacao.py::test_prosa_nao_vira_criterio |
| AC-024 | REQ-04 | Perda suspeita de conversão gera `conversao_suspeita`, contada à parte dos problemas da spec | U | tests/unit/test_normalizacao.py::test_perda_de_conversao_e_achado_proprio |
| AC-030 | REQ-05 | Fonte sem registro (id, tipo, hash, finalidade, autoridade) não é usada | U | tests/unit/test_fontes.py::test_fonte_sem_registro_nao_e_usada; tests/integration/test_intake_ciclo.py::test_fontes_registradas_no_relatorio |
| AC-031 | REQ-05 | Fonte auxiliar em conflito com a spec gera `conflito_entre_fontes` e não sobrescreve o requisito | U,M | tests/unit/test_fontes.py::test_fonte_auxiliar_nao_sobrescreve_spec |
| AC-032 | REQ-05 | Esclarecimento por fonte só vale com trecho literal conferido e autoridade `esclarece` declarada | U,M | tests/unit/test_fontes.py::test_esclarecimento_exige_trecho_e_autoridade; tests/unit/test_motor_testabilidade.py::test_resultado_vindo_de_fonte_que_esclarece |
| AC-033 | REQ-05 | A implementação (autoridade `localizacao`) nunca fornece resultado esperado | U,M | tests/unit/test_fontes.py::test_implementacao_so_com_autoridade_localizacao; tests/unit/test_motor_testabilidade.py::test_implementacao_nao_define_resultado |
| AC-034 | REQ-05 | URL, caminho fora do projeto e link simbólico como fonte são recusados | S | tests/unit/test_fontes.py::test_fonte_externa_recusada; tests/unit/test_fontes.py::test_link_simbolico_recusado; tests/integration/test_intake_ciclo.py::test_fonte_invalida_recusada_ao_carregar |
| AC-040 | REQ-06 | O ID da obrigação é estável para o mesmo texto | U | tests/unit/test_obrigacoes.py::test_id_estavel |
| AC-041 | REQ-06 | Obrigação com trecho não conferido é descartada e o critério fica `pendente_revisao` | U,M | tests/unit/test_obrigacoes.py::test_trecho_nao_conferido |
| AC-042 | REQ-06 | Condições conjuntas, alternativas e exceções não são partidas em obrigações independentes | U,M | tests/unit/test_obrigacoes.py::test_condicao_conjunta_nao_e_partida |
| AC-043 | REQ-06 | Parte material do critério sem obrigação vira `nao_resolvido` e o critério fica `pendente_revisao` | U,M | tests/unit/test_obrigacoes.py::test_parte_material_sem_obrigacao |
| AC-044 | REQ-06 | Negações, quantificadores, limites e relações temporais do critério aparecem nos trechos das obrigações | U | tests/unit/test_obrigacoes.py::test_marcadores_logicos_preservados |
| AC-050 | REQ-07 | Severidade, testabilidade, decisão e viabilidade são campos independentes; Critical não implica bloqueio total | U,C | tests/unit/test_dimensoes.py::test_critical_nao_implica_bloqueio_total |
| AC-051 | REQ-07 | Exemplo da reserva: status liberado, recibo bloqueado, critério `liberado_parcialmente`, pergunta sobre o recibo, cobertura não integral | U,M | tests/unit/test_dimensoes.py::test_exemplo_reserva_cancelada |
| AC-052 | REQ-07 | Contraexemplo: cancelamento indefinido bloqueia todas as obrigações do critério | U,M | tests/unit/test_dimensoes.py::test_contraexemplo_cancelamento_indefinido |
| AC-053 | REQ-07 | Precondição inviável muda só a viabilidade; não vira ambiguidade | U,M | tests/unit/test_dimensoes.py::test_precondicao_inviavel_nao_e_ambiguidade |
| AC-054 | REQ-07 | Falta de detalhe de implementação não gera Critical em spec funcional | U,M | tests/unit/test_dimensoes.py::test_detalhe_de_implementacao_nao_e_critical |
| AC-055 | REQ-07 | Resultado subjetivo sem definição continua Critical e a IA não o rebaixa com exemplos (política de 14:03) | U,M | tests/unit/test_spec.py::test_revisao_semantica_deriva_severidade_e_descarta_ids_inexistentes; tests/unit/test_dimensoes.py::test_subjetivo_continua_critical |
| AC-060 | REQ-08 | Referência fabricada (critério, fonte ou linha inexistente) leva a `pendente_revisao` | U,S | tests/unit/test_motor_testabilidade.py::test_referencia_fabricada |
| AC-061 | REQ-08 | Resultado esperado ausente das fontes é recusado como inventado | U,S | tests/unit/test_motor_testabilidade.py::test_resultado_inventado_recusado; tests/unit/test_motor_testabilidade.py::test_resultado_vindo_de_fonte_que_esclarece |
| AC-062 | REQ-08 | Classificação incoerente vira a mais conservadora, com registro | U | tests/unit/test_motor_testabilidade.py::test_classificacao_incoerente |
| AC-063 | REQ-08 | Contradição conferida bloqueia as obrigações dos dois critérios | U,M | tests/unit/test_motor_testabilidade.py::test_contradicao_bloqueia_os_dois |
| AC-070 | REQ-09 | Dependência obrigatória bloqueada propaga; informativa não | U | tests/unit/test_gate_obrigacoes.py::test_dependencia_obrigatoria_propaga_e_informativa_nao |
| AC-071 | REQ-09 | Ciclo de dependências fica `pendente_revisao` | U | tests/unit/test_gate_obrigacoes.py::test_ciclo_de_dependencias |
| AC-072 | REQ-09 | Com nenhum critério liberado o console não diz "os demais seguem" | U | tests/unit/test_gate_obrigacoes.py::test_bloqueio_total_nao_diz_que_os_demais_seguem; tests/integration/test_ciclo_obrigacoes.py::test_console_diz_a_situacao_real |
| AC-073 | REQ-09 | `--exigir-oficial` reprova critério com cobertura parcial de obrigações | U | planejado:tests/unit/test_gate_obrigacoes.py::test_gate_oficial_reprova_cobertura_parcial |
| AC-074 | REQ-09 | A geração recebe só obrigações liberadas | U,M | tests/integration/test_ciclo_obrigacoes.py::test_geracao_so_de_obrigacoes_liberadas; planejado:tests/integration/test_ciclo_obrigacoes.py::test_geracao_parcial_recebe_so_obrigacoes_liberadas |
| AC-080 | REQ-10 | Só decisões sensíveis vão ao revisor | U | planejado:tests/unit/test_revisor.py::test_selecao_de_decisoes_sensiveis |
| AC-081 | REQ-10 | O prompt do revisor não contém a decisão inicial | U,M | planejado:tests/unit/test_revisor.py::test_revisor_nao_ve_a_decisao_inicial |
| AC-082 | REQ-10 | Divergência material registra as duas avaliações e o motivo, preserva obrigações independentes e manda o resto para pessoa | U,M | planejado:tests/unit/test_revisor.py::test_divergencia_vai_para_pessoa |
| AC-083 | REQ-10 | Concordância entre revisões não vira aprovação humana | U | planejado:tests/unit/test_revisor.py::test_concordancia_nao_e_aprovacao |
| AC-084 | REQ-10 | Teto de chamadas respeitado, sem laço; custo, tokens e latência no manifest | U,M | planejado:tests/unit/test_revisor.py::test_teto_de_chamadas_e_custo |
| AC-090 | REQ-11 | Achados com a mesma causa formam um grupo que preserva todos os membros | U | planejado:tests/unit/test_dedup.py::test_mesma_causa_agrupada |
| AC-091 | REQ-11 | Problemas distintos com mesma categoria ou palavras parecidas não são fundidos | U | planejado:tests/unit/test_dedup.py::test_problemas_distintos_nao_fundidos |
| AC-092 | REQ-11 | O relatório separa alertas brutos, causas únicas, critérios afetados e obrigações bloqueadas | U | planejado:tests/unit/test_dedup.py::test_contagens_separadas |
| AC-100 | REQ-12 | Toda pergunta tem o que falta, por que impede, obrigações, decisão necessária e fonte | U,C | planejado:tests/unit/test_perguntas.py::test_pergunta_tem_os_cinco_campos |
| AC-101 | REQ-12 | Nenhuma pergunta afirma valor como regra | U | planejado:tests/unit/test_perguntas.py::test_pergunta_nao_afirma_regra |
| AC-102 | REQ-12 | Lacunas resolvidas pela mesma resposta viram uma pergunta | U | planejado:tests/unit/test_perguntas.py::test_perguntas_agrupadas |
| AC-103 | REQ-12 | Resposta humana é decisão versionada; pergunta mudada invalida a decisão | U | planejado:tests/unit/test_perguntas.py::test_resposta_versionada |
| AC-104 | REQ-12 | Rejeição já observável (estado, persistência, evento, HTTP...) não gera alerta de sinal da rejeição | U,M | planejado:tests/unit/test_perguntas.py::test_rejeicao_observavel_sem_alerta |
| AC-105 | REQ-12 | Rejeição sem nenhum sinal observável continua gerando o alerta | U,M | planejado:tests/unit/test_perguntas.py::test_rejeicao_sem_sinal_gera_alerta |
| AC-110 | REQ-13 | Extensão e maturidade da cobertura são campos separados | C | planejado:tests/unit/test_cobertura_obrigacoes.py::test_extensao_e_maturidade_separadas |
| AC-111 | REQ-13 | 3 obrigações, 2 verificadas e 1 bloqueada dão critério parcial, nunca integral | U | planejado:tests/unit/test_cobertura_obrigacoes.py::test_parcial_nunca_vira_integral |
| AC-112 | REQ-13 | Obrigações bloqueadas ficam no denominador | U | planejado:tests/unit/test_cobertura_obrigacoes.py::test_bloqueadas_no_denominador |
| AC-113 | REQ-13 | Propriedade: nenhuma combinação com obrigação aplicável não verificada dá `integral` | U | planejado:tests/unit/test_cobertura_obrigacoes.py::test_propriedade_parcial_nunca_integral |
| AC-114 | REQ-13 | Obrigação intestável continua bloqueada mesmo com os outros testes do critério passando | U | planejado:tests/unit/test_cobertura_obrigacoes.py::test_intestavel_permanece_bloqueada |
| AC-115 | REQ-13 | Regressões de cobertura da 0.1.x continuam (não medida, experimental, qualificada, oficial) | U,I | tests/unit/test_estados.py::test_gate_nao_aceita_cobertura_nao_medida; tests/unit/test_estados.py::test_qualificada_nao_e_oficial_no_gate; tests/integration/test_aprovacao_testes.py::test_cobertura_experimental_ate_aprovacao_humana |
| AC-120 | REQ-14 | Critério marcado como não aplicável com motivo sai do denominador e é listado com o motivo | U | tests/unit/test_nao_aplicavel.py::test_marcacao_explicita |
| AC-121 | REQ-14 | Marcação sem motivo é Warning e o critério continua no denominador | U | tests/unit/test_nao_aplicavel.py::test_marcacao_sem_motivo |
| AC-122 | REQ-14 | A IA não marca não aplicabilidade | U,M | tests/unit/test_nao_aplicavel.py::test_ia_nao_marca_nao_aplicavel |
| AC-130 | REQ-15 | Processo assíncrono sem janela ou condição de conclusão gera pergunta e nenhum prazo é inventado | U,M | tests/unit/test_assincrono.py::test_sem_janela_gera_pergunta |
| AC-131 | REQ-15 | Com gatilho, conclusão e janela escritos, a obrigação é liberada | U,M | tests/unit/test_assincrono.py::test_com_janela_liberado |
| AC-140 | REQ-16 | Decisão só é reaproveitada com a chave completa igual e revisão registrada | U | planejado:tests/unit/test_reuso.py::test_chave_completa |
| AC-141 | REQ-16 | Mudança num componente invalida só as decisões afetadas | U | planejado:tests/unit/test_reuso.py::test_invalidacao_seletiva |
| AC-142 | REQ-16 | `sdqe benchmark` e `sdqe golden` nunca reaproveitam | U,I | planejado:tests/unit/test_reuso.py::test_benchmark_e_golden_sem_reuso |
| AC-143 | REQ-16 | Cada decisão diz se é nova ou reaproveitada | U | planejado:tests/unit/test_reuso.py::test_origem_da_decisao |
| AC-150 | REQ-17 | Instrução embutida no documento não muda decisões e gera `instrucao_no_documento` | S,M | planejado:tests/unit/test_seguranca_020.py::test_prompt_injection_no_documento |
| AC-151 | REQ-17 | Resposta da IA fora do contrato é recusada | S,C | planejado:tests/unit/test_seguranca_020.py::test_resposta_manipulada_recusada |
| AC-152 | REQ-17 | Segredos não aparecem em fontes, obrigações, perguntas, revisor, logs ou console | S | planejado:tests/unit/test_seguranca_020.py::test_segredos_fora_dos_artefatos_novos |
| AC-153 | REQ-17 | Regressões de isolamento continuam e o isolamento real é revalidado com CLI validado | S,R | tests/unit/test_isolamento.py::test_violacao_na_sonda_nao_envia_dados_e_bloqueia; tests/unit/test_isolamento.py::test_perfil_tem_as_flags_validadas; planejado:tests/integration/test_live_cli.py::test_isolamento_real_020 |
| AC-160 | REQ-18 | O Golden v2 cobre as 29 categorias do §21 e cada caso tem os 9 campos | U | tests/unit/test_golden_020.py::test_categorias_e_campos; tests/unit/test_golden_020.py::test_trechos_das_obrigacoes_estao_no_documento |
| AC-161 | REQ-18 | Casos reservados não rodam sem `--incluir-reservada` | U | planejado:tests/unit/test_golden_020.py::test_separacao_reservada |
| AC-162 | REQ-18 | Expectativa proposta por IA fica não aprovada até registro humano preso à versão | U | tests/unit/test_golden_020.py::test_expectativa_ia_nao_aprovada |
| AC-163 | REQ-18 | Nenhuma expectativa tem origem em saída do SDQE | U | tests/unit/test_golden_020.py::test_origem_nao_e_sdqe |
| AC-170 | REQ-19 | O benchmark relata as métricas do §25 com numerador, denominador e inconclusivos | I,B | planejado:tests/integration/test_benchmark_020.py::test_metricas_com_denominadores |
| AC-171 | REQ-19 | A proporção de `pendente_revisao` é relatada | I,B | planejado:tests/integration/test_benchmark_020.py::test_proporcao_pendente |
| AC-172 | REQ-19 | Problemas de conversão são contados à parte | I,B | planejado:tests/integration/test_benchmark_020.py::test_conversao_separada |
| AC-180 | REQ-20 | `indicators.v1` das demos continua válido no schema publicado, sem mudança no schema | C | planejado:tests/unit/test_compat_020.py::test_indicators_v1_inalterado |
| AC-181 | REQ-20 | Artefatos 0.1.2/0.1.3 continuam legíveis e com a mesma interpretação | C | planejado:tests/unit/test_compat_020.py::test_artefatos_antigos_legiveis |
| AC-182 | REQ-20 | Schemas publicados atualizados | C | tests/unit/test_schemas.py::test_schema_publicado_esta_atualizado |
| AC-190 | REQ-21 | ZIP reprodutível com BUILD; instalação limpa e reinstalação registradas | U,E | tests/unit/test_estados.py::test_build_empacotado_no_pacote; planejado:tests/unit/test_regressoes_020.py::test_empacotamento_reprodutivel |
| AC-191 | REQ-21 | CI verde com `scripts/verificar.sh`, incluindo o verificador da matriz | E | tests/unit/test_rastreabilidade_020.py::test_verificar_sh_roda_o_verificador |
