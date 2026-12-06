# M6 — Cenários de projeto (evidência gerada por scripts/m6_cenarios.py)

Ambiente: Python 3.13.18, Linux-6.18.44-fc-v1252-x86_64-with-glibc2.39, commit `a4e0ff7`. Sem CI/CD: todos os cenários rodaram localmente, sem rede e sem repositório git nas cópias.

| Cenário | Tipo | Comandos (código de saída) | Gate no documento | Observação |
|---|---|---|---|---|
| Especificação sem código executado | sintético (demo Python só com `analisar`) | `sdqe analisar --sem-ia` (1)<br>`sdqe painel` (0) | não disponível no documento | só a análise da spec foi executada |
| Código sem testes | sintético (demo Python sem arquivos de teste) | `sdqe ciclo --sem-ia --painel` (2) | incompleto | arquivos tests/**/test_*.py removidos da cópia |
| Execução completa (Python) | real (demo do repositório) | `sdqe ciclo --sem-ia` (1)<br>`sdqe mutar` (0)<br>`sdqe qualificar` (0)<br>`sdqe painel` (0) | reprovado | ciclo sem IA, mutação de código e qualidade dos testes; o gate reprova pelo estado da demo |
| Execução completa (TypeScript) | real (demo do repositório) | `sdqe ciclo --sem-ia --painel` (1) | reprovado | ciclo sem IA com --painel |
| Execução incompleta | sintético (timeout de 0,01 s na execução dos testes) | `sdqe ciclo --sem-ia --painel` (2) | incompleto | o código de saída do ciclo continua 2 com --painel |
| Dados adulterados | sintético (um byte acrescentado a um artefato citado) | `sdqe painel` (2) | dashboard não gerado | artefato alterado: .sdqe/runs/20261206T235208Z-184dda/coverage.json |
| Dados desatualizados | sintético (spec alterada depois do ciclo) | `sdqe painel` (0) | reprovado | o documento é calculado com a referência atual do projeto |

## Detalhe por cenário

### Especificação sem código executado

- `sdqe analisar --sem-ia` → 1
- `sdqe painel` → 0
  - Dashboard gerado
  - Quality Gate: não disponível no documento
- disponibilidade: {'specification_quality': 'disponivel', 'requirement_coverage': 'ausente', 'specification_compliance': 'ausente', 'test_pass_rate': 'ausente', 'code_mutation_score': 'ausente', 'specification_mutation_score': 'ausente', 'quality_gate': 'ausente'}
- atualidade: {'specification_quality': 'atual', 'requirement_coverage': None, 'specification_compliance': None, 'test_pass_rate': None, 'code_mutation_score': None, 'specification_mutation_score': None, 'quality_gate': None}
- change_impact: ausente

### Código sem testes

- `sdqe ciclo --sem-ia --painel` → 2
  - Dashboard gerado
  - Quality Gate: incompleto
- disponibilidade: {'specification_quality': 'incompleto', 'requirement_coverage': 'ausente', 'specification_compliance': 'ausente', 'test_pass_rate': 'incompleto', 'code_mutation_score': 'ausente', 'specification_mutation_score': 'ausente', 'quality_gate': 'incompleto'}
- atualidade: {'specification_quality': 'atual', 'requirement_coverage': None, 'specification_compliance': None, 'test_pass_rate': 'atual', 'code_mutation_score': None, 'specification_mutation_score': None, 'quality_gate': 'atual'}
- change_impact: ausente

### Execução completa (Python)

- `sdqe ciclo --sem-ia` → 1
- `sdqe mutar` → 0
- `sdqe qualificar` → 0
- `sdqe painel` → 0
  - Dashboard gerado
  - Quality Gate: reprovado
- disponibilidade: {'specification_quality': 'disponivel', 'requirement_coverage': 'disponivel', 'specification_compliance': 'disponivel', 'test_pass_rate': 'disponivel', 'code_mutation_score': 'disponivel', 'specification_mutation_score': 'ausente', 'quality_gate': 'disponivel'}
- atualidade: {'specification_quality': 'atual', 'requirement_coverage': 'atual', 'specification_compliance': 'atual', 'test_pass_rate': 'atual', 'code_mutation_score': 'atual', 'specification_mutation_score': None, 'quality_gate': 'atual'}
- change_impact: ausente

### Execução completa (TypeScript)

- `sdqe ciclo --sem-ia --painel` → 1
  - Dashboard gerado
  - Quality Gate: reprovado
- disponibilidade: {'specification_quality': 'disponivel', 'requirement_coverage': 'disponivel', 'specification_compliance': 'disponivel', 'test_pass_rate': 'disponivel', 'code_mutation_score': 'ausente', 'specification_mutation_score': 'ausente', 'quality_gate': 'disponivel'}
- atualidade: {'specification_quality': 'atual', 'requirement_coverage': 'atual', 'specification_compliance': 'atual', 'test_pass_rate': 'atual', 'code_mutation_score': None, 'specification_mutation_score': None, 'quality_gate': 'atual'}
- change_impact: ausente

### Execução incompleta

- `sdqe ciclo --sem-ia --painel` → 2
  - Dashboard gerado
  - Quality Gate: incompleto
- disponibilidade: {'specification_quality': 'incompleto', 'requirement_coverage': 'ausente', 'specification_compliance': 'ausente', 'test_pass_rate': 'incompleto', 'code_mutation_score': 'ausente', 'specification_mutation_score': 'ausente', 'quality_gate': 'incompleto'}
- atualidade: {'specification_quality': 'atual', 'requirement_coverage': None, 'specification_compliance': None, 'test_pass_rate': 'atual', 'code_mutation_score': None, 'specification_mutation_score': None, 'quality_gate': 'atual'}
- change_impact: ausente

### Dados adulterados

- `sdqe painel` → 2
  - hash_divergente evidence=ev-11736febe7e1 artifact=20261206T235208Z-184dda/coverage pointer=/requirements/0/criteria/1
  - Dashboard não gerado: documento de indicadores inválido ou com violação de integridade

### Dados desatualizados

- `sdqe painel` → 0
  - Dashboard gerado
  - Quality Gate: reprovado
- disponibilidade: {'specification_quality': 'disponivel', 'requirement_coverage': 'disponivel', 'specification_compliance': 'disponivel', 'test_pass_rate': 'disponivel', 'code_mutation_score': 'ausente', 'specification_mutation_score': 'ausente', 'quality_gate': 'disponivel'}
- atualidade: {'specification_quality': 'desatualizado', 'requirement_coverage': 'desatualizado', 'specification_compliance': 'desatualizado', 'test_pass_rate': 'atual', 'code_mutation_score': None, 'specification_mutation_score': None, 'quality_gate': 'desatualizado'}
- change_impact: ausente

Outras tecnologias (Salesforce, Kotlin/Android, JavaScript web): não validadas; sem projeto real autorizado não há evidência, e o suporte não é declarado.
