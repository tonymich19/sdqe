#!/usr/bin/env python3
"""Verificador da matriz de rastreabilidade da iniciativa SDQE 0.2.0 (REQ-02).

Lê ``docs/releases/0.2.0/TRACEABILITY.csv`` e confere a integridade dela com
``SPECIFICATION.md``, ``ACCEPTANCE_CRITERIA.md``, ``DECISIONS.md``, ``RELEASE_GATE.md`` e os
testes do repositório. Só usa a biblioteca padrão; não faz parte do pacote distribuído.

Problemas detectados (cada um com um código estável):

* ``id_duplicado``: dois achados com o mesmo ``finding_id``.
* ``sem_disposicao``: achado sem ``disposition``.
* ``estado_invalido``: ``verification_status`` fora dos estados permitidos.
* ``requisito_sem_criterio``: requisito da especificação sem critério de aceitação.
* ``criterio_sem_teste``: critério de aceitação sem teste associado.
* ``verificado_sem_evidencia``: item ``verified`` sem ``verification_evidence``.
* ``referencia_inexistente``: requisito, critério, teste, arquivo de evidência, achado
  relacionado ou decisão citados que não existem.
* ``pendencia_impeditiva_omitida``: achado P0 ainda aberto que não aparece no
  ``RELEASE_GATE.md``.
* ``aprovacao_sem_registro``: ``approved:HUM-xxx`` sem o registro correspondente (com a linha
  ``Registro:``) em ``DECISIONS.md``; ou limitação aceita sem aprovação humana registrada.

No modo ``--estrito`` (release gate), também reprovam: teste ``planejado:``, achado em estado
não final e pendência humana (``pending:``).

Saída: 0 sem problemas, 1 com problemas, 2 erro de uso.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

COLUMNS = [
    "finding_id",
    "historical_reference",
    "source",
    "evidence_status",
    "description",
    "root_cause",
    "responsible_component",
    "priority",
    "disposition",
    "requirement_id",
    "acceptance_criterion_id",
    "regression_test_id",
    "implementation_reference",
    "verification_evidence",
    "verification_status",
    "human_review_status",
    "remaining_risk",
]
STATES = {
    "identified",
    "investigating",
    "specified",
    "regression_created",
    "implementing",
    "implemented",
    "verified",
    "accepted_limitation",
    "external_issue",
    "inconclusive",
    "blocked",
}
FINAL_STATES = {"verified", "accepted_limitation", "external_issue"}
PLANNED = "planejado:"
RELATED = "relacionado:"

_REQ_HEADING = re.compile(r"^##\s+(REQ-\d+)\b", re.M)
_AC_ROW = re.compile(r"^\|\s*(AC-\d+)\s*\|\s*(REQ-\d+)\s*\|(.*)\|\s*$", re.M)
_HUM_HEADING = re.compile(r"^###\s+(HUM-\d+)\b.*$", re.M)
_HD_HEADING = re.compile(r"^###\s+(HD-\d+)\b", re.M)
_PATHLIKE = re.compile(r"^[\w./-]+\.(txt|md|json|csv|jsonl|log|png|py)$")


@dataclass(frozen=True)
class Problem:
    code: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.where}: {self.message}"


@dataclass
class Result:
    problems: list[Problem] = field(default_factory=list)
    planned_tests: list[str] = field(default_factory=list)
    open_items: list[str] = field(default_factory=list)

    def add(self, code: str, where: str, message: str) -> None:
        self.problems.append(Problem(code, where, message))


def _split(value: str) -> list[str]:
    return [p.strip() for p in value.split(";") if p.strip()]


def _test_exists(root: Path, ref: str) -> bool:
    """``caminho::nome`` existe se o arquivo define ``def nome(``."""
    if "::" not in ref:
        return False
    path, name = ref.split("::", 1)
    file = root / path
    if not file.is_file():
        return False
    return (
        re.search(rf"^\s*(async\s+)?def {re.escape(name)}\(", file.read_text("utf-8"), re.M)
        is not None
    )


def _decisions(text: str) -> tuple[set[str], set[str], set[str]]:
    """HUM com registro, HUM sem registro e HD declarados em DECISIONS.md."""
    with_record: set[str] = set()
    without: set[str] = set()
    blocks = list(_HUM_HEADING.finditer(text))
    for i, m in enumerate(blocks):
        end = blocks[i + 1].start() if i + 1 < len(blocks) else len(text)
        nxt = re.search(r"^#{2,3}\s", text[m.end() : end], re.M)
        body = text[m.end() : m.end() + nxt.start()] if nxt else text[m.end() : end]
        rec = re.search(r"^Registro:\s*(\S.*)$", body, re.M)
        (with_record if rec else without).add(m.group(1))
    return with_record, without, set(_HD_HEADING.findall(text))


@dataclass(frozen=True)
class _Context:
    root: Path
    strict: bool
    spec_reqs: set[str]
    acs: dict[str, tuple[str, list[str]]]
    hum_ok: set[str]
    hum_bad: set[str]
    hds: set[str]
    gate_text: str
    ids: set[str]


def _check_tests(res: Result, ctx: _Context, where: str, tests: list[str]) -> None:
    for t in tests:
        if t.startswith(PLANNED):
            name = t[len(PLANNED) :]
            res.planned_tests.append(f"{where}: {name}")
            if ctx.strict:
                res.add("criterio_sem_teste", where, f"teste ainda planejado: {name}")
        elif not _test_exists(ctx.root, t):
            res.add("referencia_inexistente", where, f"teste não encontrado: {t}")


def _check_acs(res: Result, ctx: _Context) -> None:
    for req in sorted(ctx.spec_reqs):
        if not any(r == req for r, _ in ctx.acs.values()):
            res.add("requisito_sem_criterio", req, "nenhum critério de aceitação aponta para ele")
    for ac, (req, tests) in sorted(ctx.acs.items()):
        if req not in ctx.spec_reqs:
            res.add("referencia_inexistente", ac, f"requisito {req} não existe na especificação")
        if not tests:
            res.add("criterio_sem_teste", ac, "nenhum teste associado")
        _check_tests(res, ctx, ac, tests)


def _check_references(res: Result, ctx: _Context, fid: str, row: dict[str, str]) -> None:
    for req in _split(row["requirement_id"]):
        if req not in ctx.spec_reqs:
            res.add("referencia_inexistente", fid, f"requisito {req} não existe")
    for ac in _split(row["acceptance_criterion_id"]):
        if ac not in ctx.acs:
            res.add("referencia_inexistente", fid, f"critério {ac} não existe")
    _check_tests(res, ctx, fid, _split(row["regression_test_id"]))
    for ref in _split(row["historical_reference"]):
        if ref.startswith(RELATED) and ref[len(RELATED) :] not in ctx.ids:
            res.add("referencia_inexistente", fid, f"achado relacionado {ref} não existe")
    for ev in _split(row["verification_evidence"]):
        if _PATHLIKE.match(ev) and not (ctx.root / ev).exists():
            res.add("referencia_inexistente", fid, f"evidência não encontrada: {ev}")


def _check_human(res: Result, ctx: _Context, fid: str, row: dict[str, str]) -> None:
    human = row["human_review_status"].strip()
    if human.startswith("approved:"):
        for hum in _split(human[len("approved:") :]):
            if hum not in ctx.hum_ok:
                why = "sem a linha 'Registro:'" if hum in ctx.hum_bad else "inexistente"
                res.add("aprovacao_sem_registro", fid, f"{hum}: registro {why} em DECISIONS.md")
    elif human.startswith("pending:"):
        for hd in _split(human[len("pending:") :]):
            if hd not in ctx.hds:
                res.add("referencia_inexistente", fid, f"decisão pendente {hd} não existe")
        if ctx.strict:
            res.add("pendencia_impeditiva_omitida", fid, f"revisão humana pendente ({human})")
    elif human not in {"not_required", ""}:
        res.add("estado_invalido", fid, f"human_review_status '{human}' não reconhecido")
    if row["verification_status"].strip() == "accepted_limitation":
        if not human.startswith("approved:"):
            msg = "limitação aceita sem aprovação humana registrada"
            res.add("aprovacao_sem_registro", fid, msg)
        if not row["remaining_risk"].strip():
            res.add("sem_disposicao", fid, "limitação aceita sem o risco restante descrito")


def _check_row(res: Result, ctx: _Context, row: dict[str, str]) -> None:
    fid = row["finding_id"].strip() or "?"
    status = row["verification_status"].strip()
    disposition = row["disposition"].strip()
    if not disposition:
        res.add("sem_disposicao", fid, "achado sem disposição")
    if status not in STATES:
        res.add("estado_invalido", fid, f"estado '{status}' não permitido")
    _check_references(res, ctx, fid, row)
    if status == "verified" and not _split(row["verification_evidence"]):
        res.add("verificado_sem_evidencia", fid, "item verificado sem evidência registrada")
    _check_human(res, ctx, fid, row)
    if status == "external_issue" and not disposition.startswith("encaminhado"):
        msg = "problema externo sem encaminhamento ('encaminhado:...')"
        res.add("sem_disposicao", fid, msg)
    if status in FINAL_STATES:
        return
    res.open_items.append(fid)
    in_gate = re.search(rf"\b{re.escape(fid)}\b", ctx.gate_text)
    if row["priority"].strip() == "P0" and not in_gate:
        msg = "achado P0 aberto não aparece no RELEASE_GATE.md"
        res.add("pendencia_impeditiva_omitida", fid, msg)
    if ctx.strict:
        res.add("pendencia_impeditiva_omitida", fid, f"achado em estado não final ({status})")


def _read_acs(res: Result, text: str) -> dict[str, tuple[str, list[str]]]:
    acs: dict[str, tuple[str, list[str]]] = {}
    for m in _AC_ROW.finditer(text):
        cells = [c.strip() for c in m.group(3).split("|")]
        if m.group(1) in acs:
            res.add("id_duplicado", m.group(1), "critério de aceitação repetido")
        acs[m.group(1)] = (m.group(2), _split(cells[-1]) if cells else [])
    return acs


def verify(base: Path, root: Path, strict: bool = False) -> Result:
    res = Result()
    names = (
        "TRACEABILITY.csv",
        "SPECIFICATION.md",
        "ACCEPTANCE_CRITERIA.md",
        "DECISIONS.md",
        "RELEASE_GATE.md",
    )
    for name in names:
        if not (base / name).is_file():
            res.add("referencia_inexistente", name, "arquivo obrigatório ausente")
    if res.problems:
        return res
    with (base / "TRACEABILITY.csv").open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            res.add("referencia_inexistente", "TRACEABILITY.csv", f"colunas ausentes: {missing}")
            return res
        rows = list(reader)
    seen: set[str] = set()
    for row in rows:
        fid = row["finding_id"].strip()
        if not fid:
            res.add("id_duplicado", "TRACEABILITY.csv", "linha sem finding_id")
        elif fid in seen:
            res.add("id_duplicado", fid, "finding_id repetido")
        seen.add(fid)
    hum_ok, hum_bad, hds = _decisions((base / "DECISIONS.md").read_text("utf-8"))
    ctx = _Context(
        root=root,
        strict=strict,
        spec_reqs=set(_REQ_HEADING.findall((base / "SPECIFICATION.md").read_text("utf-8"))),
        acs=_read_acs(res, (base / "ACCEPTANCE_CRITERIA.md").read_text("utf-8")),
        hum_ok=hum_ok,
        hum_bad=hum_bad,
        hds=hds,
        gate_text=(base / "RELEASE_GATE.md").read_text("utf-8"),
        ids=seen,
    )
    _check_acs(res, ctx)
    for row in rows:
        _check_row(res, ctx, row)
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="docs/releases/0.2.0", help="pasta da iniciativa")
    ap.add_argument("--raiz", default=".", help="raiz do repositório")
    ap.add_argument("--estrito", action="store_true", help="modo do release gate")
    args = ap.parse_args(argv)
    root = Path(args.raiz).resolve()
    base = (root / args.base).resolve()
    if not base.is_dir():
        print(f"pasta não encontrada: {base}", file=sys.stderr)
        return 2
    res = verify(base, root, strict=args.estrito)
    modo = "estrito" if args.estrito else "padrão"
    for p in res.problems:
        print(p)
    print(
        f"Rastreabilidade ({modo}): {len(res.problems)} problema(s); "
        f"{len(res.open_items)} achado(s) abertos; {len(res.planned_tests)} teste(s) planejados."
    )
    return 1 if res.problems else 0


if __name__ == "__main__":
    sys.exit(main())
