# Human Override do SDQE (contestação humana de um bloqueio Critical)

## RF-001 — Contestar um bloqueio Critical

### Descrição
A contestação é feita pelo comando já existente sdqe decidir PERGUNTA --versao V --obrigacao OB=liberado --por PESSOA --justificativa TEXTO. Uma obrigação contestada é uma obrigação que, na última análise gravada, tem decision "bloqueado" ou "pendente_revisao" e recebe da pessoa o valor "liberado". Toda liberação exige --justificativa com pelo menos um caractere que não seja espaço; manter uma obrigação bloqueada (OB=bloqueado) não exige justificativa. O comando continua exigindo que a pergunta exista na última análise, que a versão informada seja a versão atual da pergunta e que a spec não tenha mudado desde essa análise. Cada decisão aceita vira uma linha nova no arquivo .sdqe/decisoes-humanas.jsonl, que só recebe linhas no fim e nunca é reescrito. A linha registra, para cada obrigação liberada, a decision e a severity que a última análise tinha para ela (original_decision e original_severity) e os IDs dos alertas que motivaram o bloqueio (alert_ids). Quando o comando recusa a decisão, ele sai com código 2 e não grava nada.

### Critérios de aceite
- CA-001: Dada uma obrigação OB-X com decision "bloqueado" e severity "Critical" na última análise, quando a pessoa roda sdqe decidir com OB-X=liberado e sem --justificativa, então o comando sai com código 2, a mensagem de erro contém "--justificativa" e o arquivo .sdqe/decisoes-humanas.jsonl não ganha nenhuma linha.
- CA-002: Dada a mesma obrigação OB-X, quando a pessoa roda sdqe decidir com OB-X=liberado e --justificativa "   " (só espaços), então o comando sai com código 2 e o arquivo .sdqe/decisoes-humanas.jsonl não ganha nenhuma linha.
- CA-003: Dada a mesma obrigação OB-X, quando a pessoa roda sdqe decidir com OB-X=liberado e --justificativa "Risco aceito pelo produto", em terminal interativo e com a confirmação correta, então o comando sai com código 0 e a última linha de .sdqe/decisoes-humanas.jsonl tem justification igual a "Risco aceito pelo produto", original_decision de OB-X igual a "bloqueado", original_severity de OB-X igual a "Critical" e alert_ids de OB-X igual aos alert_ids de OB-X na última análise.
- CA-004: Dada uma obrigação OB-Y com decision "bloqueado" na última análise, quando a pessoa roda sdqe decidir com OB-Y=bloqueado e sem --justificativa, em terminal interativo e com a confirmação correta, então o comando sai com código 0 e grava uma linha nova.
- CA-005: Dado um arquivo .sdqe/decisoes-humanas.jsonl com 2 linhas, quando a pessoa registra uma terceira decisão, então as 2 primeiras linhas do arquivo continuam idênticas, byte a byte, às que estavam gravadas.
- CA-006: Dada uma pergunta QS-1 cuja versão atual é "v2", quando a pessoa roda sdqe decidir QS-1 --versao v1 com uma justificativa, então o comando sai com código 2 e não grava nada.

## RF-002 — Origem do ato humano

### Descrição
O SDQE registra a origem de cada decisão no campo origin. A origem é "terminal_interativo" só quando a entrada e a saída padrão do processo são um terminal e a pessoa digita, quando o comando pede, o ID da pergunta como confirmação. Em qualquer outro caso a origem é "nao_interativo". Nenhuma opção do comando e nenhuma variável de ambiente muda a origem. Uma decisão "nao_interativo" fica com status "nao_confirmada": ela é gravada, mas não muda nenhuma decisão de obrigação nas execuções seguintes. A pessoa confirma uma decisão não confirmada com sdqe decidir --confirmar ID_DA_DECISAO em terminal interativo, digitando o ID da pergunta; a confirmação é uma linha nova que cita o ID confirmado, com origin "terminal_interativo", e a linha original não muda. Esse registro identifica um ato feito em terminal; ele não autentica quem digitou, e a documentação do comando diz isso.

### Critérios de aceite
- CA-007: Dada uma liberação válida de OB-X com justificativa, quando o comando roda com a entrada padrão que não é um terminal, então ele sai com código 0, a linha gravada tem origin "nao_interativo" e status "nao_confirmada", e a saída do comando contém "não confirmada".
- CA-008: Dada uma decisão "nao_confirmada" que libera OB-X, quando sdqe analisar roda de novo, então OB-X continua com decision "bloqueado" e o resumo da execução lista o ID dessa decisão como aguardando confirmação humana.
- CA-009: Dada uma liberação válida de OB-X em terminal interativo, quando a pessoa digita um texto diferente do ID da pergunta na confirmação, então o comando sai com código 2 e não grava nada.
- CA-010: Dada uma decisão "nao_confirmada" DH-1, quando a pessoa roda sdqe decidir --confirmar DH-1 em terminal interativo e digita o ID da pergunta de DH-1, então o arquivo ganha uma linha nova com confirms igual a "DH-1" e origin "terminal_interativo", a linha de DH-1 não muda e, na análise seguinte, OB-X fica com decision "liberado".
- CA-011: Dada a variável de ambiente SDQE_ORIGEM igual a "terminal_interativo" e a entrada padrão que não é um terminal, quando a pessoa registra uma liberação válida, então a linha gravada tem origin "nao_interativo".
- CA-012: Dada uma linha de .sdqe/decisoes-humanas.jsonl gravada antes desta versão, sem o campo origin, quando sdqe analisar roda, então essa decisão é tratada como "nao_confirmada" e não muda nenhuma decisão de obrigação.

## RF-003 — Efeito da contestação na análise

### Descrição
Na análise seguinte, uma decisão confirmada cuja chave de reaproveitamento ainda vale muda só a decision das obrigações que ela cita. A severity da obrigação, os alertas e a severidade de cada alerta ficam como a análise automática os produziu. A obrigação liberada por uma pessoa quando a análise não a tinha liberado leva um registro override com decision_id, by, on, justification, origin, original_decision e original_severity. O critério que tem pelo menos uma obrigação com override leva override_obligations com os IDs dessas obrigações. O critério é reagregado: ele sai de blocked_criteria quando nenhuma obrigação dele continua "bloqueado" ou "pendente_revisao". Critérios que a decisão não cita não mudam. Se a chave de reaproveitamento do critério muda (texto do critério, obrigações, fontes, configuração, versões do contrato, do prompt e das regras, modelo efetivo ou dependências obrigatórias), a decisão deixa de valer, a obrigação volta à decisão automática e o resumo da execução diz que a exceção expirou.

### Critérios de aceite
- CA-013: Dada uma decisão confirmada que libera OB-X, a única obrigação bloqueada do critério CA-X, com alerta Critical AL-1, quando sdqe analisar roda de novo, então OB-X tem decision "liberado", severity "Critical" e override.original_decision "bloqueado", o alerta AL-1 continua na lista alerts com severity "Critical" e CA-X não está em blocked_criteria.
- CA-014: Dado um critério CA-Y com as obrigações OB-Y1 e OB-Y2 bloqueadas e uma decisão confirmada que libera só OB-Y1, quando sdqe analisar roda de novo, então OB-Y2 continua "bloqueado", CA-Y tem decision "liberado_parcialmente" e CA-Y tem override_obligations igual a [OB-Y1].
- CA-015: Dados os critérios CA-X e CA-Z, ambos bloqueados por alertas Critical, e uma decisão confirmada que libera só as obrigações de CA-X, quando sdqe analisar roda de novo, então CA-Z continua em blocked_criteria e suas obrigações não têm override.
- CA-016: Dada uma decisão confirmada que libera OB-X, quando o texto do critério de OB-X muda e sdqe analisar roda de novo, então OB-X volta à decisão da análise automática, não tem override e o resumo da execução contém o ID da decisão como exceção expirada.
- CA-017: Dada uma decisão confirmada que libera OB-X seguida de outra decisão confirmada, mais recente, com OB-X=bloqueado, quando sdqe analisar roda de novo, então OB-X tem decision "bloqueado" e o arquivo .sdqe/decisoes-humanas.jsonl continua com as duas linhas.

## RF-004 — Retomar as validações parciais

### Descrição
Depois de uma contestação confirmada, sdqe ciclo gera e executa testes para as obrigações liberadas, inclusive as liberadas por override, do mesmo jeito que para as obrigações liberadas pela análise. Obrigações que continuam "bloqueado" ou "pendente_revisao" não recebem testes. Um teste de uma obrigação com override que falha é registrado como falha, igual a qualquer outro teste.

### Critérios de aceite
- CA-018: Dado o critério CA-Y com OB-Y1 liberada por override e OB-Y2 bloqueada, quando sdqe ciclo roda com geração de testes, então o pedido de geração para CA-Y lista OB-Y1 entre as obrigações a testar e não lista OB-Y2.
- CA-019: Dado um teste de CA-X, critério com override, que falha na execução, quando sdqe ciclo termina, então o execution.json tem esse teste com outcome "falhou" e o Quality Gate tem o motivo "testes_falharam" com o ID desse teste.

## RF-005 — Exceção não é comprovação de qualidade

### Descrição
Uma liberação por override é uma exceção autorizada e nunca conta como cobertura nem como conformidade. No coverage.json, o critério com override_obligations não vazio leva exception igual a true; ele continua no denominador da Requirement Coverage e nunca entra no numerador, mesmo com todos os testes "passou". No indicators.v1, o indicador Requirement Coverage tem counts.exception com o número desses critérios e, quando há pelo menos um, o motivo com code "excecao_humana", cujo items lista esses critérios, e a classification não é "adequado". No indicador Specification Compliance, um critério com exception igual a true nunca fica "conforme"; quando ele ficaria "conforme", fica "indicio_conformidade" com o motivo "excecao_humana". Os alertas Critical continuam contando na Specification Quality como antes. No Quality Gate do perfil padrão, cada critério com exception gera o motivo "excecao_humana" no bloco quality_gate do manifest, que não reprova a execução sozinho; no perfil oficial (--exigir-oficial), o mesmo motivo reprova a execução, com código 1.

### Critérios de aceite
- CA-020: Dado um coverage.json com 4 critérios elegíveis, 3 com status coberto e sem exceção e 1 com status coberto, todos os testes "passou" e exception igual a true, quando os indicadores são calculados, então a Requirement Coverage é 75.0, counts.exception é 1, reasons contém o motivo "excecao_humana" com esse critério em items e a classification não é "adequado".
- CA-021: Dado um critério com exception igual a true, coberto, com todos os testes "passou", evidência revisada e revisão das asserções registrada, quando os indicadores são calculados, então o critério fica "indicio_conformidade" com o motivo "excecao_humana".
- CA-022: Dada uma análise com 1 alerta Critical cuja obrigação foi liberada por override, quando os indicadores são calculados, então a classification da Specification Quality é "critico" e reasons contém o motivo "critical" com o ID desse alerta.
- CA-023: Dada uma execução completa sem falhas em que o único motivo de qualidade é um critério com exception igual a true, quando sdqe ciclo termina sem --exigir-oficial, então o código de saída é 0 e o quality_gate do manifest lista o motivo "excecao_humana" com esse critério.
- CA-024: Dada a mesma execução, quando sdqe ciclo termina com --exigir-oficial, então o código de saída é 1 e o quality_gate tem status "reprovado" com o motivo "excecao_humana".

## RF-006 — Histórico e riscos visíveis

### Descrição
O comando sdqe excecoes lista, a partir de .sdqe/decisoes-humanas.jsonl e da última análise, cada decisão que libera uma obrigação, com o ID da decisão, a pergunta, o critério, as obrigações, by, on, origin, a justificativa, a severidade original e o estado: "ativa" (confirmada e com a chave atual), "nao_confirmada", "expirada" (a chave mudou) ou "revogada" (há decisão confirmada mais recente com a obrigação bloqueada). O resumo de sdqe ciclo e de sdqe analisar mostra uma linha com o número de exceções ativas e os critérios afetados sempre que houver pelo menos uma. A severidade nunca é reclassificada por este fluxo: nenhum comando do Human Override grava ou muda o campo severity de uma obrigação, de um critério ou de um alerta.

### Critérios de aceite
- CA-025: Dado um arquivo com uma decisão ativa, uma não confirmada, uma expirada e uma revogada, quando a pessoa roda sdqe excecoes, então a saída lista as 4 decisões, cada uma com o estado correspondente, e o comando sai com código 0.
- CA-026: Dada uma decisão ativa que libera obrigações do critério CA-X, quando sdqe analisar termina, então o resumo contém uma linha com "exceções humanas ativas: 1" e o ID CA-X.
- CA-027: Dada qualquer sequência de comandos sdqe decidir e sdqe decidir --confirmar, quando sdqe analisar roda de novo, então a severity de cada alerta, de cada obrigação e de cada critério é igual à severity que a mesma análise produz sem nenhuma decisão humana registrada.
