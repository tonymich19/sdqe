"""Gera docs/indicadores-detalhe.md a partir da tabela de detalhe.py (M4.0, ajuste 1 e 2).

Uso: python scripts/gerar_tabela_detalhe.py [--conferir]
Com --conferir, sai com 1 se o documento estiver desatualizado (o teste unitário faz o mesmo).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from sdqe.indicadores import detalhe

DOC = Path(__file__).resolve().parents[1] / "docs" / "indicadores-detalhe.md"

# type -> (indicador, papel -> (artefato, ponteiro do objeto de origem))
ORIGEM: dict[str, tuple[str, dict[str, tuple[str, str]]]] = {
    "alerta": ("specification_quality", {"alerta": ("analysis.json", "/alerts/{i}")}),
    "problema": (
        "specification_quality",
        {"problema": ("analysis.json", "/semantic_problems/{j} (ref do problema)")},
    ),
    "criterio": (
        "requirement_coverage",
        {
            "requisito": ("coverage.json", "/requirements/{r}"),
            "criterio": ("coverage.json", "/requirements/{r}/criteria/{c}"),
        },
    ),
    "criterio_conformidade": (
        "specification_compliance",
        {
            "requisito": ("coverage.json", "/requirements/{r}"),
            "criterio": ("coverage.json", "/requirements/{r}/criteria/{c}"),
        },
    ),
    "teste": (
        "test_pass_rate",
        {
            "resultado": ("execution.json", "/results/{k}"),
            "qualidade": ("test_quality.json (execução complementar)", "/tests/{q}"),
        },
    ),
    "mutante_codigo": ("code_mutation_score", {"mutante": ("mutation.json", "/mutants/{k}")}),
    "mutante_spec": (
        "specification_mutation_score",
        {"mutante": ("spec_mutation.json", "/mutants/{k}")},
    ),
    "impacto": ("change_impact", {"impacto": ("impact.json", "(raiz)")}),
    "contexto_gate": (
        "quality_gate.gate_context",
        {"manifest": ("manifest.json", "(raiz)"), "cobertura": ("coverage.json", "(raiz)")},
    ),
}
ENTRADAS = {"traceability": "registros_humanos.json", "failure_reviews": "registros_humanos.json"}


def _proj(p: Any) -> str:
    if p is None:
        return "valor integral"
    parts = []
    for k, sub in p.items():
        parts.append(k if sub is None else f"{k} ({_proj(sub)})")
    return "só " + ", ".join(parts) if len(p) <= 6 else f"só {len(p)} chaves: " + ", ".join(p)


def render() -> str:
    out = [
        "# Detalhe dos itens (indicators 1.1): campo → fonte",
        "",
        "> Gerado por `scripts/gerar_tabela_detalhe.py` a partir de "
        "`src/sdqe/indicadores/detalhe.py`. Não edite à mão: o teste "
        "`tests/unit/test_indicadores_detalhe_doc.py` falha se o documento divergir do código.",
        "",
        "Regras (M4.0, ajustes 1, 2 e 5 do Tony):",
        "",
        "- Cada campo de `detail` vem de um único papel (`role`), e cada papel tem a própria "
        "evidência em `detail.sources[].evidence`, com a lista `fields` dos campos copiados dele. "
        'O detalhe nunca usa "a primeira evidência do item".',
        "- O valor é copiado do objeto de origem, sem cálculo. Uma chave ausente na origem não é "
        "inventada: o campo vai para `detail.unavailable_fields` (ausente ≠ zero ≠ vazio). Um "
        "valor `null` ou `[]` presente na origem é copiado como está.",
        "- O `sdqe indicadores --verificar` relê cada fonte pela mesma tabela e acusa "
        "`detalhe_divergente` ou `detalhe_sem_fonte`.",
        "- Registros humanos (`traceability`, `failure_reviews`) são listas de entradas, cada uma "
        "com a própria evidência e `used_for_state`. Entrada inválida, incompatível ou "
        "desatualizada aparece só como histórico (`used_for_state: false`), nunca como "
        "confirmação.",
        "",
    ]
    for dtype, roles in detalhe.FIELDS.items():
        ind, origem = ORIGEM[dtype]
        out += [
            f"## `{dtype}` ({ind})",
            "",
            "| Campo | Papel | Artefato | Origem | Caminho | Projeção |",
            "|---|---|---|---|---|---|",
        ]
        for role, fields in roles.items():
            art, ptr = origem[role]
            for name, path, proj in fields:
                caminho = "/".join(path) if path else "(objeto inteiro)"
                out.append(f"| `{name}` | {role} | {art} | `{ptr}` | `{caminho}` | {_proj(proj)} |")
        for name, proj in detalhe.ENTRIES.get(dtype, {}).items():
            out.append(
                f"| `{name}[]` | entrada | {ENTRADAS[name]} | uma evidência por entrada | "
                f"`/{name}/{{n}}` | {_proj(proj)} + `evidence`, `used_for_state` |"
            )
        out.append("")
    out += [
        "## Trecho (`evidence[].excerpt`)",
        "",
        f"Copiado do objeto apontado pela evidência, cortado em {detalhe.EXCERPT_MAX} caracteres "
        'com "…". Outros artefatos e ponteiros ficam com `excerpt: null`.',
        "",
        "| Artefato | Ponteiro | Campo |",
        "|---|---|---|",
    ]
    for kind, pattern, path in detalhe._EXCERPTS:
        out.append(f"| {kind}.json | `{pattern.pattern}` | `{'/'.join(path)}` |")
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    text = render()
    if "--conferir" in argv:
        if DOC.read_text(encoding="utf-8") != text:
            print("docs/indicadores-detalhe.md desatualizado: rode scripts/gerar_tabela_detalhe.py")
            return 1
        return 0
    DOC.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
