# Revisão com IA da spec M4.0 v2 e tratamento na v3

Execução `20261206T205039Z-799d4a`, no Windows do Tony via Remote Control (06/12/2026 ~20:50 UTC):
pasta `C:\repository\sdqe-validacao-020\m4-0-revisao`, arquivos do commit `21933d8`, SDQE 0.1.3
(build `ec41aac`), Claude CLI 2.1.336 (`claude.exe` do prefixo `cli336`), isolamento "isolada".
1 chamada, modelo efetivo `claude-opus-5-5`, 2 min 09 s, US$ 0,4963 (estimativa a preço de tabela;
com OAuth não é cobrança). Placar: 3 Critical, 13 Warning, 2 Info; 21 critérios pendentes de
revisão; 40 `semantic_problems`. Nenhum `decidir` ou `aprovar` foi executado.

| Alerta | Severidade | Avaliação | Tratamento na v3 |
| --- | --- | --- | --- |
| AL-001, AL-002 (CA-129 cita critérios 58 e 101 da spec do M1) | Critical | Real: o cenário estava em outro documento | CA-129 descreve o cenário completo |
| AL-003 (CA-145 "referências visuais aprovadas") | Critical | Real | CA-145 diz quais documentos, navegador, janela, regiões e tolerância |
| AL-004 (CA-112: como a rejeição é sinalizada) | Warning | Falso positivo parcial: "a validação falha" é verificável com qualquer validador JSON Schema | Sem mudança |
| AL-005 (regra de counts vazio sem critério) | Warning | Real | CA-147 |
| AL-006 (uma fonte por papel; null, "" e []) | Warning | Real | CA-148 |
| AL-007 ("um cálculo das demos") | Warning | Real | Termo "cenários congelados" definido no topo; CA-115 usa-o |
| AL-008 ("em outra ordem") | Warning | Real | CA-117 fixa a inversão da lista |
| AL-009, AL-011 ("confirmada por pessoa") | Warning | Real | CA-120 usa valores concretos (by e confirmed_by) |
| AL-010 (base de comparação de CA-120) | Warning | Real | Base: mesmo analysis.json sem severity_reclassification |
| AL-012 (RF-003 e RF-009 em outro documento) | Warning | Real, mas a regra já é da spec do M1 | CA-126 cita docs/requisitos-indicadores.md |
| AL-013 (exceptions indisponível; trechos de execução e mutação) | Warning | Real | CA-149 e CA-150 |
| AL-014 (formato da linha do RF-008) | Warning | Real | Formato da linha escrito no topo; CA-139 usa-o |
| AL-015 (condições de captura) | Warning | Real | CA-145 |
| AL-016 (60 s depende da máquina) | Warning | Real | CA-146 fixa onde o limite vale e registra a CPU |
| AL-017 (gate igual ao da projeção é tautologia) | Info | Real | CA-137 compara com manifest.quality_gate |
| AL-018 (volume.md fora do critério) | Info | Real | CA-146 exige volume.md |

`semantic_problems`: 31 `obrigacao_sem_resultado` e 9 `marcador_logico_perdido` em critérios com
várias afirmações ligadas por "e"/"não"/"todos". É limitação conhecida da decomposição em
obrigações da 0.2.0 (o critério é verificável como um todo); não foi criado requisito nem critério
artificial para silenciar o motor, como pede a seção 10 da diretriz. As 2
`classificacao_incoerente` (CA-125, CA-135) seguem a mesma causa da AL-012.

A v3 não teve nova rodada com IA (custo não autorizado além da rodada feita); teve revisão
estrutural (`sdqe analisar --sem-ia`).
