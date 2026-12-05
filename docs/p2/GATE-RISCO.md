# Guia — calibração, reclassificação de severidade e gate por risco (P2)

Decisões: `README.md` (D-P2-01..10, aprovadas em P2-001). Requisitos: `requisitos.md`.

## 1. Reclassificar a severidade (só informa)

```
sdqe reclassificar OB-CA-001-1a2b3c4d --para Warning --por "Nome" --justificativa "por quê"
sdqe reclassificar --confirmar RS-xxxxxxxx      # só num terminal, digitando o ID do alvo
```

- Alvo: obrigação (`OB-…`) ou alerta (`A-…`) ligado a um critério, da última análise.
- A severidade original continua em `severity`; o bloco `severity_reclassification` mostra o
  novo valor, quem, quando, a justificativa e a origem. **Nada é liberado**: bloqueio, testes,
  cobertura e gate ficam iguais. Para liberar, use `sdqe decidir` (Human Override).
- Fora de terminal fica "não confirmada" e sem efeito. Reclassificar de volta para a original
  revoga. Se o critério mudar, a reclassificação expira.
- **Limitação:** o registro identifica um ato feito em terminal; não autentica quem digitou
  (como no Human Override, D-HO-03). O pré-requisito de identidade mais forte do ROADMAP
  continua aberto para qualquer uso futuro em que a reclassificação tenha efeito.
- Log: `.sdqe/reclassificacoes.jsonl` (só recebe linhas no fim).

## 2. Medir a calibração

```
sdqe calibrar [--golden golden/semantica-v2.json] [--golden-relatorio golden-saida.json]
```

Grava `.sdqe/calibracao/calibration-<id>.json` e mostra: severidade × testabilidade × decisão;
consistência entre execuções com a mesma spec, regras e modelo; Critical contestados por pessoa
(reclassificados para baixo ou liberados por exceção); estado do Golden (aprovados por pessoa e
pendentes) e o placar oficial. Não chama IA, não tem meta e não aprova nada.

## 3. Declarar o risco no `sdqe.json`

Os nomes dos níveis, a classificação dos requisitos e as exigências são escolha de quem
responde pelo produto. O exemplo abaixo usa nomes e valores **fictícios**:

```json
"risk": {
  "levels": ["NIVEL_1", "NIVEL_2"],
  "requirements": {"RF-001": "NIVEL_1", "RF-002": "NIVEL_2"},
  "policy": {
    "NIVEL_1": {"testes_passaram": true, "testes_oficiais": true, "sem_excecao_humana": true,
                "execucao_manual": true},
    "NIVEL_2": {"testes_passaram": true, "autonomia": true}
  }
}
```

| Evidência | Presente quando (por requisito; critérios não aplicáveis ficam fora) |
|---|---|
| `testes_passaram` | há ao menos um teste, todos passaram e nenhum critério está sem teste, não medido ou bloqueado por Critical |
| `testes_oficiais` | há ao menos um teste e todo critério com teste é da suíte oficial (`sdqe aprovar-suite`) |
| `sem_excecao_humana` | nenhum critério tem exceção humana (Human Override) |
| `execucao_manual` | todo critério tem roteiro manual com status `passou` |
| `assercoes_revisadas` | todo critério com teste tem revisão de asserções válida (`sdqe rastrear`) |
| `mutation_score_min: N` | a referência da mutação passou e o score da execução é ≥ N (rode com `--mutacao`) |
| `autonomia: true` | permissão, não evidência: com tudo presente, a validação manual vira "dispensável" |

Nada vem ligado por padrão. Nível sem política não exige nada e nunca dá autonomia.

## 4. Rodar o gate por risco

```
sdqe ciclo --sem-ia --gate-risco
```

- Sem o bloco `risk`: erro de configuração (código 2).
- Evidência faltando: motivo `evidencia_risco_insuficiente` (código 1).
- Requisito sem nível: motivo `risco_nao_classificado` (código 1).
- O risco **nunca remove** um motivo do gate: um requisito de nível sem exigências com teste
  falhando continua reprovando.
- O manifest ganha `risk_gate` (por requisito: nível, exigido, presente, faltante e
  `manual_validation`). `quality_gate` e seus valores não mudam.
- Sem `--gate-risco`, o bloco `risk` é ignorado.

## 5. CI/CD

`exemplos/ci/sdqe-gate-risco.yml` bloqueia o job com código 1 ou 2 e põe a tabela por requisito
no resumo. O modelo consultivo (`exemplos/ci/sdqe-consultivo.yml`) continua igual e não bloqueia.
Fixe o commit do SDQE validado no AJUSTE 2.
