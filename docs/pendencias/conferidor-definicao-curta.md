# Pendência do núcleo: conferidor da revisão semântica e definições curtas

Achada no hardening do M3 do dashboard (05/12/2026), ao investigar os Critical das rodadas 4 e 5
da revisão da spec `docs/dashboard/m3/requisitos.md` com IA. **Não corrigida**: mudar o núcleo
pede autorização específica do Tony.

## O que acontece

Em `src/sdqe/agents/spec_analyzer.py`, `_checks_to_findings` aceita a definição que a IA cita
para um termo só quando as duas condições valem:

1. o trecho normalizado está na spec (`excerpt in spec_text`);
2. o trecho tem pelo menos `MIN_DEFINITION_WORDS = 3` palavras.

Se qualquer uma falha, o motor grava o erro `avaliacao_nao_conferida` com a mensagem
"a definição citada para X **não está literalmente na spec**" e cria um Critical
`termo_sem_definicao`. A mensagem é a mesma para os dois motivos.

## Evidência

| Rodada | Critério | Trecho citado pela IA | Está na spec? | Palavras | Motivo real |
|---|---|---|---|---|---|
| 4 (v4) | CA-078 | `cobertura: criterio_sem_teste` | sim | 2 | mínimo de 3 palavras |
| 5 (v5) | CA-022 | `quality_gate.source.run_id` | sim (descrição do RF-004) | 1 | mínimo de 3 palavras |
| 1 (v1) | CA-027, CA-053 | trechos com "..." | não | — | trecho não literal (alerta correto) |

Reprodução (sem IA, com a spec v5 do commit `84aa494`):

```python
from sdqe.agents.spec_analyzer import normalize, MIN_DEFINITION_WORDS
spec = normalize(open("docs/dashboard/m3/requisitos.md", encoding="utf-8").read())
for e in ["quality_gate.source.run_id", "cobertura: criterio_sem_teste"]:
    n = normalize(e)
    print(n in spec, len(n.split()), MIN_DEFINITION_WORDS)
# True 1 3
# True 2 3
```

## Impacto

* **Diagnóstico enganoso:** quem lê a saída procura um texto que falta, mas o texto está lá.
  Nas rodadas 4 e 5, um dos Critical de cada rodada teve essa causa.
* **Bloqueio de critério:** o critério fica bloqueado (CA-022 na rodada 5) mesmo quando o termo é
  um nome de campo exato, que é a definição mais precisa possível.
* A regra das 3 palavras em si é intencional ("uma definição de uma ou duas palavras casa em
  qualquer lugar da spec e não prova nada") e protege contra definições vazias.

## Correção proposta (para decisão)

1. Separar as mensagens: "trecho não encontrado na spec" e "trecho curto demais para valer como
   definição (N palavras; mínimo 3)". Correção pequena, sem mudar o resultado.
2. Decidir se um identificador técnico citado literalmente (caminho de campo com `.` ou `_`, ou
   `code` entre crases) conta como definição mesmo com menos de 3 palavras. Isso muda o
   resultado e é decisão humana.

Na spec do M3, o CA-022 (v6) passou a escrever o valor esperado no próprio critério, o que
contorna o caso sem mexer no motor.
