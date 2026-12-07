# LICENSE-REVIEW — licenças e segurança dos participantes externos

Data: 07/12/2026. Revisão técnica, não parecer jurídico. Nenhum código ou texto externo foi
copiado para o repositório do SDQE nesta etapa: o benchmark lê os arquivos de uma pasta externa
fixada por commit (`buscar_externos.sh`).

## 1. Licenças

| Participante | Arquivo | Licença | Titular | Reuso direto de prompt/código | Obrigações |
| --- | --- | --- | --- | --- | --- |
| GitHub Spec Kit | `LICENSE` | MIT | GitHub, Inc. | Permitido | manter aviso de copyright e licença nas cópias substanciais |
| OpenSpec | `LICENSE` | MIT | Fission AI Inc. (2025) | Permitido | idem |
| agent-toolkit (Requirements Clarity) | `LICENSE` | MIT | Leonardo Flores (2026) | Permitido | idem |
| lousy-agents/skills (Spec Auditor) | `LICENSE` | BSD-2-Clause | lousy-agents (2026) | Permitido | manter aviso e as duas cláusulas em código-fonte e na documentação de binários |
| agent-alchemy (Analyze Spec) | `LICENSE` | MIT | Stephen Sequenzia (2026) | Permitido | idem MIT |
| Problem-Based SRS | `LICENSE` | MIT | Rafael Gorski Moreno Souza (2026) | Permitido | idem MIT. A metodologia (Gorski & Stadzisz) é publicação acadêmica: citar a referência ao adaptar |
| agent-skills (SDD) | `LICENSE` | MIT | Addy Osmani (2025) | Permitido | idem MIT |

Todas são permissivas e compatíveis entre si. **Pendência do lado do SDQE**: o repositório
`tonymich19/sdqe` não tem arquivo `LICENSE`. Se algum texto externo for incorporado (Fase 7),
o aviso de origem vai num `THIRD_PARTY_NOTICES.md`, e a licença do próprio SDQE precisa ser
decidida pelo Tony antes de qualquer distribuição. Uso no hackathon depende também da
autorização da organização (registrado no inventário de 07/12).

Regra para a Fase 6: "reutilização direta" só com cópia do aviso de licença; "adaptação" e
"inspiração metodológica" registram a origem no documento de decisão, mesmo sem obrigação legal.

## 2. Revisão de segurança antes de executar

| Item | O que faz | Decisão |
| --- | --- | --- |
| `spec_audit_lint.py` (Spec Auditor) | stdlib pura; lê um arquivo; imprime JSON; sem rede, sem subprocess, sem escrita | **Executado** com `python -I`, fora da pasta do repositório externo, em arquivo temporário |
| Scripts `check-prerequisites` (Spec Kit) | descobrem pastas da feature e criam branches/pastas em outros comandos | Não executados (o adaptador entrega o texto diretamente) |
| Hooks de extensão do Spec Kit (`.specify/extensions.yml`) | pedem ao agente para executar comandos registrados | Não existem no ambiente do benchmark; ferramentas desligadas no CLI |
| CLI `openspec` | telemetria PostHog ligada por padrão | Se executado no piloto: `OPENSPEC_TELEMETRY=0` e `DO_NOT_TRACK=1`, pasta isolada, só specs sintéticas |
| Hooks do Problem-Based SRS | `UserPromptSubmit`/`Stop`/`SessionEnd` gravam SQLite local e podem bloquear o fim do turno | Não instalados |
| Hooks do agent-skills (`sdd-cache-*.sh`) | cache de WebFetch com `curl -I` | Não instalados |
| Agente `spec-analyzer` (agent-alchemy) | pede `Write`/`Edit` e `AskUserQuestion` | Ferramentas desligadas no CLI: nenhuma escrita possível |

Execução com IA (quando autorizada): mesmo perfil de isolamento validado do SDQE (sem
ferramentas, sem MCP, sem settings do usuário, sonda sintética antes de cada chamada, sessão
sem persistência). Nenhuma skill é instalada no `~/.claude` do Tony. Nenhum dado real ou
confidencial da CIAL entra no benchmark: só o Golden sintético e casos novos sintéticos.
