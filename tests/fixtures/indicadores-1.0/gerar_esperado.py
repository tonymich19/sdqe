"""Gera ``esperado-1.0.json`` de cada cenário com o código do commit 92b7614 (indicators 1.0).

Uso (uma vez, ao congelar os cenários; os arquivos gerados são versionados):

    git worktree add /tmp/wt10 92b7614
    PYTHONPATH=/tmp/wt10/src python tests/fixtures/indicadores-1.0/gerar_esperado.py

Cada cenário é calculado como o ``sdqe indicadores`` faz: com a referência do projeto quando
os arquivos do projeto existem e, sempre, também com a referência ``execucao_base``. O teste
de equivalência (CA-113) refaz os mesmos cálculos com o núcleo atual e compara a projeção 1.0.
"""

from __future__ import annotations

import sys
from pathlib import Path

from sdqe import indicadores
from sdqe.contracts.indicators import IndicatorsDocument
from sdqe.intake.aplicacao import read_spec
from sdqe.project import ConfigError, Project, input_versions

HERE = Path(__file__).resolve().parent
VERSION = "fixture"


def contexto(root: Path) -> dict[str, object] | None:
    """Referência, IDs da spec e origem dos dados, como no CLI; None sem projeto."""
    try:
        project = Project.load(root)
        doc = read_spec(project).document
    except (ConfigError, OSError):
        return None
    inputs = input_versions(project, doc.sha256).model_dump()
    return {
        "reference": {k: v for k, v in inputs.items() if k.endswith("_sha256")},
        "spec_ids": {c.id for _, c in doc.all_criteria()} | {r.id for r in doc.requirements},
        "data_origin": project.config.data_origin,
    }


def calcular(root: Path, modo: str) -> IndicatorsDocument:
    ctx = contexto(root) if modo == "projeto" else None
    if modo == "projeto" and ctx is None:
        raise SystemExit(f"{root}: sem arquivos do projeto")
    return indicadores.calcular(
        root,
        reference=ctx["reference"] if ctx else None,  # type: ignore[arg-type]
        spec_ids=ctx["spec_ids"] if ctx else None,  # type: ignore[arg-type]
        data_origin=ctx["data_origin"] if ctx else None,  # type: ignore[arg-type]
        generator_version=VERSION,
    )


def cenarios() -> list[tuple[Path, str]]:
    out = []
    for d in sorted(p for p in HERE.iterdir() if (p / ".sdqe" / "runs").is_dir()):
        out.append((d, "execucao_base"))
        if (d / "sdqe.json").is_file():
            out.append((d, "projeto"))
    return out


def main() -> int:
    for root, modo in cenarios():
        doc = calcular(root, modo)
        if doc.schema_version != "1.0":
            print("rode com o código do commit 92b7614 (schema 1.0)", file=sys.stderr)
            return 2
        dest = root / f"esperado-1.0-{modo}.json"
        dest.write_text(indicadores.canonical_json(doc), encoding="utf-8")
        print(dest.relative_to(HERE))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
