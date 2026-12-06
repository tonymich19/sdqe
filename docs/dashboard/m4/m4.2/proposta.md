# M4.2 — Traceability Matrix: proposta, decisões e plano de testes

Spec: [requisitos.md](requisitos.md) (RF-000 a RF-008, CA-001 a CA-047). Autorização: o Tony aprovou
o M4.1 em 06/12/2026 22:37 UTC e autorizou seguir M4.2 → M6 sem novas aprovações intermediárias
para decisões técnicas reversíveis, documentando e validando cada marco antes do seguinte.

## 1. Fontes no documento (nenhuma mudança no contrato)

| Informação da matriz | Campo do documento (1.1) | No 1.0 |
|---|---|---|
| Resumo, métrica, Reviewed Coverage, contagens, motivos | `indicators.requirement_coverage` | igual |
| Requisito e título (grupo) | `items[].detail.requirement_id`, `requirement_title` | não existe |
| Texto, extensão, partes em aberto, exceção, testes, roteiro manual | `items[].detail.text`, `extent`, `open_parts`, `exception`, `tests[]`, `manual_result` | não existe |
| Estado de cobertura | `items[].state` | igual |
| Relação inferida × confirmada | `items[].origin`, `evidence_level` (REVISED do núcleo: `aprovado_humano`, `oficial`) | igual |
| Conformidade | `specification_compliance.items[id].state` | igual |
| Rastreabilidade humana | `specification_compliance.items[id].detail.traceability[]` | não existe |
| Testes sem critério | `test_pass_rate.counts.without_criterion` e itens com `detail.criterion_ids = []` | só a contagem |

O M4.0 já publica tudo; a matriz não pede campo novo ao núcleo.

## 2. Decisões tomadas sem consulta (reversíveis)

| # | Decisão | Motivo |
|---|---|---|
| D-42-01 | Blocos comuns dos relatórios saem de `qualidade.ts` para `telas/relatorio.ts` (commit 4493f75), e a matriz importa de lá | Reuso pedido pelo Tony; sem mudança de comportamento do M4.1 (276 testes iguais) |
| D-42-02 | Filtro `estado` aceita os estados reais do núcleo; `bloqueado` e `manual` (aceitos pela rota do M3, mas inexistentes) viram ignorados | Mesmo tipo de achado do M3 sobre `NaoMedido`; nenhum link do Overview usa esses valores |
| D-42-03 | "Relação inferida" = origin `experimental` ou `qualificada`; "confirmada por pessoa" = `aprovado_humano` ou `oficial` | É a regra REVISED do núcleo (`calculos.py`), a mesma que separa `evidence_level` revisada × experimental; o painel só rotula |
| D-42-04 | Agrupamento por requisito sem número no grupo | Contar critérios por requisito seria cálculo no painel |
| D-42-05 | A proposta visual é a captura da própria implementação (referências do CA-044), sem página estática à parte | Os componentes são os do M4.1, já aprovados; uma página estática repetiria o código |
| D-42-06 | Conformidade do critério vem do item de mesmo id em specification_compliance, com link para o Quality Report; sem item, "—" | Teste associado não é conformidade (roadmap); o painel não deduz estado |

## 3. Plano de testes

| Critérios | Onde |
|---|---|
| CA-001, CA-003 a CA-036, CA-039 | `frontend/testes/unit/rastreabilidade.test.ts` (jsdom), com as variantes de `frontend/testes/variantes-rastreabilidade.ts` |
| CA-002 | teste de código-fonte em `rastreabilidade.test.ts` |
| CA-037, CA-038 | unidade (hrefs do Overview) e `testes/e2e/rastreabilidade.spec.ts` |
| CA-040 a CA-044, CA-046 | `testes/e2e/rastreabilidade.spec.ts` (axe, offline, XSS/CSP, texto longo, referências visuais, volume) |
| CA-045 | `testes/e2e/compat.spec.ts` (`@compat`) |
| CA-047 | `testes/e2e/visual.spec.ts` (regiões do Overview contra as referências do M3) |

## 4. Revisões da spec

| Revisão | Versão | Critérios | Critical | Warning | Info | Pendentes |
|---|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, build `4493f75`) | v1 | 47 | 0 | 0 | 0 | 0 |

Revisão semântica com IA: pendência PV-04 do M6.
