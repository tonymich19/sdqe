# CAPABILITY-MATRIX — capacidades por participante

Versão preliminar (07/12/2026): **declarado/implementado**, a partir da leitura do código e dos
prompts (RESEARCH.md). A coluna "medido" só será preenchida com o benchmark com IA. Nenhuma
célula aqui diz que uma ferramenta é melhor que outra.

Legenda: **D** = mecanismo determinístico; **L** = instrução ao LLM; **—** = não suportado
(fora do escopo declarado; não é penalidade); **P** = parcial.

| Capacidade | SDQE | Spec Kit | OpenSpec | Req. Clarity | Spec Auditor | Analyze Spec | PB-SRS | SDD | Claude sem skills |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ambiguidade / termo vago | L (+D conferência do trecho) | L (lista de adjetivos) | — | L (rubrica) | L + D (lista EN no lint) | L | L (STE) | L ("reframe") | L |
| Contradição interna | L | L | — | — | L (passe 1) | L | P (ZigZag) | — | L |
| Redundância / duplicação | — | L (passe A) | — | — | P | P | — | — | L |
| Informação ausente | L (faltas por obrigação) | L | D (seções/cenários) | L | L (passe 2) | L (por profundidade) | P | L (open questions) | L |
| Não testável | L + D (decisão por obrigação) | L | D (SHALL/cenário) | P | L (passe 3, EARS) | L | — | L | L |
| Dependência indefinida | L + D (propagação) | P | — | P | L (passe 5) | P | P | — | L |
| Fronteira | L | P | — | P | L | — | — | — | L |
| Decomposição em obrigações | L + D (motor) | — | — | — | P (bundled criteria) | — | P (FR atômicos) | P (capability map) | — |
| Relações lógicas (e/ou/exceção) | P | — | — | — | — | — | — | — | — |
| Evidência textual conferida | D (trecho literal) | L (Location) | D (caminho) | — | L (evidência + linha) | L (seção/linha) | — | — | — |
| Severidade calibrada | D (regras sobre a proposta da IA) | L (heurística) | D (ERROR/WARNING) | L (pontuação) | L (escala + confiança) | L | — | — | — |
| Confiança por achado | — | — | — | — | L | — | — | — | — |
| Contexto (plano/tarefas/fontes) | D+L (fontes com autoridade) | L (analyze) | P (change × spec) | — | L (repo-aware) | — | P (CP/CN) | P | — |
| Cobertura requisito↔tarefa | — | L | P | — | D (lint, IDs AC) | — | L (ZigZag) | — | — |
| Pergunta ao autor | L (perguntas/causas) | L (≤ 5) | — | L | L (socrática) | L (modo update) | L | L | — |
| Patch sugerido | — | L (opcional) | — | — | L | L | — | — | — |
| Decisão humana registrada | D (Human Override) | — | — | — | — | P (resolved/skipped) | P (journal) | P (gates) | — |
| Gate de qualidade | D | — | D (validate) | P (≥ 90) | D (código de saída do lint) | — | — | P | — |
| Defesa contra prompt injection | D (detector) + isolamento | — | — | — | — | — | — | — | — |
| Persistência / reprodutibilidade | D (runs, hashes) | P | D | — | — | P (relatório) | P | — | — |
| Idioma do prompt | PT | EN | EN | EN | EN | EN | EN (STE) | EN | — |

## Candidatos a investigar na Fase 6 (hipóteses, não conclusões)

1. Redundância/duplicação (Spec Kit `analyze`, passe A): o SDQE não tem.
2. Contrato de achado com confiança + pergunta socrática + patch (Spec Auditor).
3. Análise contextual spec × plano × tarefas com cobertura (Spec Kit `analyze`).
4. Taxonomia de cobertura do `clarify` (status Clear/Partial/Missing por área).
5. Profundidade do documento (Analyze Spec) para reduzir falso positivo em documentos curtos.

Cada hipótese só vira proposta se o benchmark com IA mostrar ganho na categoria correspondente.
