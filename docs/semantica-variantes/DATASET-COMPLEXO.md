# DATASET-COMPLEXO — especificações independentes para as variantes

Data: 07/12/2026. Estado: **desenho**; nenhum documento foi escrito ou baixado ainda.

## 1. Requisitos do dataset

- Documentos longos e realistas, não frases isoladas: PRDs completos, feature specs extensas,
  regras de negócio interdependentes, várias fontes, critérios compostos, fluxos com exceção,
  processos assíncronos, regras condicionais, contradição entre documentos e specs corretas sem
  defeito material.
- **Independência**: nenhum documento usado para ajustar o SDQE (o Golden v2 dev fica só como
  regressão) nem para escrever o prompt de nenhuma variante.
- Sem dado real ou confidencial da CIAL.
- Divisão por documento: **desenvolvimento** (pode orientar ajuste) × **reservada** (só a
  rodada final, depois do congelamento).
- Idioma: maioria em português (uso real do SDQE); uma parte em inglês, porque as sete
  soluções foram escritas em inglês e o efeito de idioma precisa ficar separado.

## 2. Fontes candidatas

| Fonte | O que traz | Uso | Situação |
| --- | --- | --- | --- |
| PricePulse-backend (specs S4, S5, S6, S7, S11 com AC numerados; já analisadas pelo SDQE em 03–07/12) | feature specs reais, regras interdependentes, Kotlin | dev (já vistas pelo SDQE em ensaios, então **não** reservada) | precisa da sua autorização para entrar no repositório do SDQE |
| PricePulse app (BR-001…030, UF-xxx) | regras de negócio interdependentes | reservada (nunca usada no ajuste) | idem |
| `specdd/benchmark` (público) | specs de exemplo, avaliadas pelo SDQE em 04/12 | dev | licença a conferir |
| `okidijimmy200/-invoice-application` (público, com PRD) | PRD + spec, várias fontes | dev | licença a conferir |
| PURE (Ferrari, Spagnolo e Gnesi, RE 2017): 79 documentos públicos de requisitos, em inglês ([Zenodo](https://zenodo.org/records/1414117)) | SRS reais, longos | reservada em inglês (trechos selecionados) | licença a conferir antes de usar |
| Exemplos dos próprios repositórios externos (fixtures do Problem-Based SRS, `openspec/specs`) | — | **rejeitado** como evidência: as ferramentas podem ter sido ajustadas neles (viés a favor delas) | — |
| Documentos novos escritos para o benchmark | cobrem as categorias que faltam (conjunção/disjunção, contradição entre documentos, PRD × spec, assíncrono) | dev e reservada | escritos por pessoa, ou rascunhados e revisados por pessoa (ver seção 4) |

## 3. Composição proposta

| Tipo | Dev | Reservada |
| --- | --- | --- |
| PRD + feature spec (várias fontes) | 2 | 2 |
| Feature spec extensa (15–40 critérios) | 3 | 3 |
| Regras de negócio interdependentes | 2 | 2 |
| Critérios compostos, condicionais e com exceção | 1 | 1 |
| Processo assíncrono | 1 | 1 |
| Contradição entre documentos | 1 | 1 |
| Spec correta, sem defeito material | 2 | 2 |
| **Total** | **12 documentos** | **12 documentos** |

Meta: ≥ 40 achados esperados adjudicados e ≥ 150 obrigações esperadas na reservada (limite de
inconclusivo do PROTOCOLO-V2, seção 8).

## 4. Esperados e adjudicação

- Para cada documento: obrigações esperadas (trecho e significado), decisão por critério,
  testabilidade, achados esperados com severidade, e "sem defeito material" quando for o caso.
- Quem escreve os esperados não pode ver saída de nenhuma variante. Se eu rascunhar documentos
  novos, os defeitos plantados ficam registrados à parte e **você** (ou outra pessoa) confirma
  os esperados antes da rodada; documento rascunhado por IA fica marcado, e o resultado é
  relatado com e sem eles.
- Esforço humano estimado: ~25 critérios por documento × 24 documentos ≈ 600 critérios para
  os esperados, mais a adjudicação às cegas dos achados extras depois da triagem (estimativa:
  10–20 por documento e variante, agrupados por duplicidade). Isso é o gargalo real do
  experimento, mais que o custo de IA.

## 5. Ainda falta decidir

1. Autorização para usar as specs do PricePulse (backend e app) no repositório do SDQE.
2. Quem adjudica (só você, ou você e uma segunda pessoa para medir concordância).
3. Se documentos rascunhados por IA podem entrar (marcados) ou se o dataset é só de fontes reais.
