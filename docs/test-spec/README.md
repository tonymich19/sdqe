# Test Specification e recomendações (P1)

Desenho aprovado: `ESPECIFICACAO.md` (D-TS-01 a D-TS-05). Constituição: Arts. III e IV.

## Fluxo

```text
Product Spec ──► sdqe analisar ──► sdqe especificar-testes ──► revisão humana
                                     (Test Spec)                 sdqe aprovar-test-spec
     ──► sdqe ciclo (Test Implementation + Execution) ──► qualificar / mutar (Qualification)
     ──► sdqe recomendar (manuais, exploratórios, E2E, lacunas)
```

Nada disso é obrigatório: sem `sdqe-test-spec.json`, o `ciclo` faz exatamente o que fazia antes.

## Comandos

| Comando | O que faz |
| --- | --- |
| `sdqe especificar-testes` | O Agente 2 propõe cenários por critério liberado na última análise da spec atual. Cada cenário cita um trecho literal da spec; trecho que não confere é descartado e listado. |
| `sdqe especificar-testes --sem-ia` | Esqueleto: um cenário por critério, `nao_classificado` / `nao_definida`, para a pessoa completar. |
| `sdqe especificar-testes --refazer CA-001` | Refaz a proposta de um critério. Test Spec aprovada nunca é sobrescrita. |
| `sdqe aprovar-test-spec CA-001 --por "Nome" [--motivo]` | Ato humano. Grava quem, quando, o hash do critério e o hash dos cenários. Respeita `approval.approvers`. |
| `sdqe recomendar` | Sem IA. Lacunas de cobertura, testes manuais, exploratórios e sugestões E2E/API, cada item com o artefato de origem. Sempre sai com 0 (não é gate). |

Saídas: `sdqe-test-spec.json` (fonte editável, versione), `sdqe-test-spec-aprovacoes.json`
(versione), `test-spec/TEST-SPEC.md` (leitura, refeito), `.sdqe/runs/<id>/test_spec.json`,
`.sdqe/runs/<id>/recommendations.json` e `RECOMENDACOES.md`. Schemas em `docs/schemas/`.

## Cenário

Comportamento (funcional), qualidade (não funcional) e estratégia de execução são campos
separados (Art. IV). Listas fechadas em `ESPECIFICACAO.md`. Uma pessoa pode editar os cenários no
JSON; a edição faz a aprovação anterior expirar.

## Configuração (opcional)

```json
"test_spec": {
  "file": "sdqe-test-spec.json",
  "approvals_file": "sdqe-test-spec-aprovacoes.json",
  "markdown": "test-spec/TEST-SPEC.md",
  "exigir_aprovacao": false
}
```

- Com Test Spec aprovada, os cenários aprovados entram no pedido ao gerador de testes.
- `exigir_aprovacao: true`: critério sem Test Spec aprovada por pessoa não recebe teste gerado,
  aparece em "Sem testes até a Test Spec ser aprovada" e nunca conta como coberto.

## Limites desta versão

- Os testes continuam ligados ao critério (`CA-xxx`); não há cobertura por cenário. A sugestão
  E2E/API some quando um teste que passou cita o ID do cenário no nome.
- Comportamento do Art. IV ausente aparece como "verificar se aplicável", nunca como defeito.
- Não executa testes não funcionais nem gera E2E; só recomenda.
- Não há Golden para a Test Spec; a qualidade das propostas da IA depende da revisão humana.
