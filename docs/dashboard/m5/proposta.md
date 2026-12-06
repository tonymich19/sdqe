# M5 — Geração local e integrada do dashboard: proposta, decisões e plano de testes

Spec: [requisitos.md](requisitos.md) v2 (RF-001 a RF-009, CA-001 a CA-029). Autorização: a do
Tony de 06/12/2026 22:37 UTC para seguir até o M6 sem aprovações intermediárias para decisões
técnicas reversíveis; diretriz de 20:52 UTC (seção 7: geração local, sem CI/CD). Decisões de
contexto em [../DECISOES.md](../DECISOES.md) (D-DASH-03 a D-DASH-08).

## 1. Desenho

| Parte | Onde |
|---|---|
| Geração (função única usada por `sdqe painel` e por `--painel`) | `src/sdqe/painel/__init__.py`: `gerar(root, dados, saida, estatico)` → `Resultado` |
| Cálculo do documento quando não há arquivo | a mesma rotina de `sdqe indicadores`, extraída de `cli._indicators` para `indicadores.calcular_documento(root)` (sem mudar a saída do comando) |
| Validação | `IndicatorsDocument.model_validate`, `rule_violations` e `indicadores.verificar` (as mesmas de `--verificar`) |
| dados.js | `json_seguro` em Python, com os escapes de `frontend/scripts/dados.mjs` |
| Gravação atômica | pasta temporária ao lado da saída; troca por rename no fim; a anterior só é apagada depois da troca |
| Arquivos estáticos | `src/sdqe/painel/estatico/` + `MANIFESTO.json`; `frontend/scripts/empacotar.mjs` (`npm run empacotar`, `--conferir`) |
| CLI | `sdqe painel [--dados] [--saida] [--json]`; `--painel` em ciclo, analisar, mutar e mutar-spec |
| Configuração | bloco opcional `"painel": {"gerar_ao_final": bool, "saida": str}` em `ProjectConfig`; schema republicado em docs/schemas |

## 2. Decisões tomadas sem consulta (reversíveis)

| # | Decisão | Motivo |
|---|---|---|
| D-M5-01 | Os estáticos do painel são versionados em `src/sdqe/painel/estatico/` (saída do build, ~1,8 MB) com manifesto de sha256, e o CI confere que batem com um build novo | `pip install` a partir do código-fonte funciona sem Node (D-DASH-08); a conferência impede que a cópia fique para trás |
| D-M5-02 | `sdqe painel` confere o manifesto antes de copiar | Integridade do que vai para o disco; um arquivo trocado não vira dashboard silenciosamente |
| D-M5-03 | Sem `--dados` e com documento padrão, o comando usa o documento existente e não recalcula | Spec RF-001; a pessoa que quer o documento novo roda `sdqe indicadores` antes |
| D-M5-04 | O documento calculado pelo `sdqe painel` é gravado no caminho padrão só depois de validado | Mesma regra de `sdqe indicadores` ("Documento não gravado" quando há violação) |
| D-M5-05 | `--painel` calcula o documento novo ao fim do comando (não reaproveita o arquivo padrão) | O dashboard tem de refletir a execução que acabou de terminar |
| D-M5-06 | Gate ausente no documento: "Quality Gate: não disponível no documento" | Ausente não é aprovado nem reprovado (CA-026) |
| D-M5-07 | O bloco `painel` do sdqe.json entra no `config_sha256`, como qualquer mudança no arquivo | Regra existente das entradas; ligar `gerar_ao_final` deixa execuções anteriores desatualizadas, e isso fica documentado no guia |

## 3. Plano de testes

| Critérios | Onde |
|---|---|
| CA-001 a CA-019, CA-021 a CA-024, CA-026 a CA-028 | `tests/integration/test_painel_cli.py` e `tests/unit/test_painel.py` (pytest) |
| CA-020 | `frontend/testes/e2e/painel-gerado.spec.ts`, sobre um dashboard gerado pelo Python no CI (pulado sem ele) |
| CA-025 | `tests/unit/test_painel.py` (lê docs/guia.md) |
| CA-029 | `frontend/scripts/empacotar.mjs --conferir` no job do frontend no CI; teste do comando em `tests/unit/test_painel.py` não cabe (precisa de Node) |

## 4. Revisões da spec

| Revisão | Versão | Critérios | Critical | Warning | Info | Pendentes |
|---|---|---|---|---|---|---|
| estrutural (`sdqe analisar --sem-ia`, build `5ff5191`) | v2 | 29 | 0 | 0 | 0 | 0 |

Revisão semântica com IA: pendência PV-04 do M6.
