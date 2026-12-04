"""Normalização semântica dos alertas entre execuções (determinística, com justificativa).

Entrada: várias execuções da análise da mesma spec. Cada alerta é a chave
(critério, fonte, código, termo). Nada é apagado: o relatório guarda cada termo original e o
grupo em que entrou.

Regras de agrupamento (só dentro do mesmo critério, fonte e código):

* ``redacao``: os termos têm as mesmas palavras depois de ignorar maiúsculas, acentos,
  pontuação, aspas e palavras sem conteúdo (artigos, "any", "not", "is"...).
* ``duplicata_semantica``: as palavras de um termo estão todas contidas nas do outro
  (ex.: "valid line item" e "at least one valid line item").

Termos que não entram nessas regras ficam separados, mesmo que pareçam próximos: o agrupamento
não pode reduzir artificialmente a variação. Depois do agrupamento, cada grupo que aparece só em
parte das execuções é lido assim:

* ``deteccao_perdida``: o grupo aparece na maioria das execuções; nas outras, faltou.
* ``variacao_de_interpretacao``: o grupo aparece na minoria; é uma leitura que algumas
  execuções fazem e outras não.

Essa leitura é uma convenção de contagem, não um julgamento de qual execução está certa.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

STOPWORDS = {
    "a", "an", "the", "any", "not", "is", "are", "be", "in", "of", "o", "os", "as", "um",
    "uma", "de", "do", "da", "dos", "das", "e", "and", "or", "ou", "nao",
}  # fmt: skip

Kind = Literal["redacao", "duplicata_semantica"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AlertKey(_Strict):
    criterion_id: str
    source: str
    code: str
    term: str | None = None

    def label(self) -> str:
        t = f" [{self.term}]" if self.term else ""
        return f"{self.criterion_id} {self.source} {self.code}{t}"


class Merge(_Strict):
    term: str
    into: str
    kind: Kind
    justification: str


class GroupStat(_Strict):
    group: str  # rótulo do grupo (termo canônico)
    criterion_id: str
    source: str
    code: str
    members: list[str]  # termos originais
    present_in: list[int]  # índices das execuções
    duplicates_in_same_run: int
    reading: Literal["estavel", "deteccao_perdida", "variacao_de_interpretacao"]


class NormalizationReport(_Strict):
    kind: Literal["alert_normalization"] = "alert_normalization"
    runs: int
    before: dict[str, int]  # distintas, estaveis, intermitentes
    after: dict[str, int]
    merges: list[Merge]
    groups: list[GroupStat]
    by_reading: dict[str, int]
    same_term_other_code: list[str]  # mesmo termo, códigos diferentes: não agrupado


def tokens(term: str) -> frozenset[str]:
    text = unicodedata.normalize("NFKD", term.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    words = re.findall(r"[a-z0-9]+", text)
    return frozenset(w for w in words if w not in STOPWORDS)


def _counts(sets: list[set[str]]) -> dict[str, int]:
    every = set().union(*sets) if sets else set()
    stable = {k for k in every if all(k in s for s in sets)}
    return {"distintas": len(every), "estaveis": len(stable), "intermitentes": len(every - stable)}


def _relation(a: str, b: str) -> tuple[Kind, str] | None:
    ta, tb = tokens(a), tokens(b)
    if not a or not b or not ta or not tb:
        return None
    if ta == tb:
        return "redacao", "mesmas palavras de conteúdo; muda só artigo, caixa ou pontuação"
    if ta < tb or tb < ta:
        small, big = (a, b) if ta < tb else (b, a)
        return "duplicata_semantica", f"as palavras de '{small}' estão todas em '{big}'"
    return None


def _canonical(members: list[str], freq: dict[str, int]) -> str:
    return sorted(members, key=lambda t: (-freq[t], len(t), t))[0]


def normalize_runs(runs: list[list[AlertKey]]) -> NormalizationReport:
    """Agrupa termos equivalentes por critério+fonte+código e mede antes e depois."""
    n = len(runs)
    freq: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for run in runs:
        for k in {(a.criterion_id, a.source, a.code, a.term or "") for a in run}:
            freq[k[:3]][k[3]] += 1

    merges: list[Merge] = []
    group_of: dict[tuple[str, str, str, str], str] = {}
    groups_members: dict[tuple[str, str, str, str], list[str]] = {}
    for base, terms_freq in sorted(freq.items()):
        # Grupo só com termos comparáveis dois a dois (iguais ou um contido no outro): dois
        # termos disjuntos nunca se juntam por meio de um terceiro maior.
        order = sorted(terms_freq, key=lambda t: (-len(tokens(t)), t))
        clusters: list[list[str]] = []
        for t in order:
            home = next(
                (c for c in clusters if t and all(_relation(t, m) for m in c)),
                None,
            )
            if home is None:
                clusters.append([t])
            else:
                home.append(t)
        for members in clusters:
            canon = _canonical(members, terms_freq)
            groups_members[(*base, canon)] = sorted(members)
            for t in members:
                group_of[(*base, t)] = canon
                if t != canon:
                    rel = _relation(t, canon) or ("redacao", "")  # todos comparáveis
                    merges.append(Merge(term=t, into=canon, kind=rel[0], justification=rel[1]))

    before_sets = [{a.label() for a in run} for run in runs]
    after_runs: list[dict[tuple[str, str, str, str], int]] = []
    for run in runs:
        counts: dict[tuple[str, str, str, str], int] = defaultdict(int)
        for k in {(a.criterion_id, a.source, a.code, a.term or "") for a in run}:
            counts[(*k[:3], group_of[k])] += 1
        after_runs.append(counts)
    after_sets = [{"|".join(k) for k in c} for c in after_runs]

    stats: list[GroupStat] = []
    for gk, members in sorted(groups_members.items()):
        present = [i for i, c in enumerate(after_runs) if gk in c]
        dup = sum(c[gk] - 1 for c in after_runs if c.get(gk, 0) > 1)
        if len(present) == n:
            reading: Literal["estavel", "deteccao_perdida", "variacao_de_interpretacao"] = "estavel"
        elif len(present) * 2 > n:
            reading = "deteccao_perdida"
        else:
            reading = "variacao_de_interpretacao"
        stats.append(
            GroupStat(
                group=gk[3] or "(sem termo)",
                criterion_id=gk[0],
                source=gk[1],
                code=gk[2],
                members=[m or "(sem termo)" for m in members],
                present_in=present,
                duplicates_in_same_run=dup,
                reading=reading,
            )
        )
    by_reading: dict[str, int] = defaultdict(int)
    for s in stats:
        by_reading[s.reading] += 1
    cross: list[str] = []
    seen: dict[tuple[str, frozenset[str]], set[str]] = defaultdict(set)
    for s in stats:
        if s.group != "(sem termo)":
            seen[(s.criterion_id, tokens(s.group))].add(s.code)
    for (cid, toks), codes in sorted(seen.items(), key=lambda x: (x[0][0], sorted(x[0][1]))):
        if len(codes) > 1:
            cross.append(f"{cid} [{' '.join(sorted(toks))}]: {', '.join(sorted(codes))}")
    return NormalizationReport(
        runs=n,
        before=_counts(before_sets),
        after=_counts(after_sets),
        merges=merges,
        groups=stats,
        by_reading=dict(by_reading),
        same_term_other_code=cross,
    )


def summarize(rep: NormalizationReport) -> str:
    b, a = rep.before, rep.after
    lines = [
        f"Normalização de alertas em {rep.runs} execuções:",
        f"  antes: {b['distintas']} chaves, {b['estaveis']} estáveis, "
        f"{b['intermitentes']} intermitentes",
        f"  depois: {a['distintas']} grupos, {a['estaveis']} estáveis, "
        f"{a['intermitentes']} intermitentes",
        f"  agrupamentos: {sum(m.kind == 'redacao' for m in rep.merges)} por redação, "
        f"{sum(m.kind == 'duplicata_semantica' for m in rep.merges)} por duplicata semântica",
        "  leitura dos grupos: " + ", ".join(f"{k} {v}" for k, v in sorted(rep.by_reading.items())),
    ]
    lines += [
        f"  mesmo termo em códigos diferentes (não agrupado): {c}" for c in rep.same_term_other_code
    ]
    for m in rep.merges:
        lines.append(f"    '{m.term}' → '{m.into}' ({m.kind}): {m.justification}")
    for g in rep.groups:
        if g.reading != "estavel":
            lines.append(
                f"  {g.criterion_id} {g.code} [{g.group}]: {g.reading}, em "
                f"{len(g.present_in)} de {rep.runs}"
                + (f" · membros {g.members}" if len(g.members) > 1 else "")
            )
    return "\n".join(lines)


def keys_from_file(path: Path) -> list[list[AlertKey]]:
    """Lê um ``analysis.json`` (uma execução) ou um relatório de benchmark (várias).

    Só entram Warning e Critical, com critério. Relatórios de benchmark antigos, sem
    ``alerts``, guardam só os Warnings sem a fonte: a fonte fica ``desconhecida``.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("kind") == "stability_benchmark":
        out: list[list[AlertKey]] = []
        for run in data["runs"]:
            if not run["ok"]:
                continue
            if run.get("alerts"):
                out.append([AlertKey.model_validate(a) for a in run["alerts"]])
                continue
            keys = []
            for cid, items in run["warnings"].items():
                for item in items:
                    code, _, rest = item.partition(" [")
                    keys.append(
                        AlertKey(
                            criterion_id=cid,
                            source="desconhecida",
                            code=code,
                            term=rest[:-1] if rest else None,
                        )
                    )
            out.append(keys)
        return out
    return [
        [
            AlertKey(
                criterion_id=a["location"]["criterion_id"],
                source=a["source"],
                code=a["code"],
                term=a.get("term"),
            )
            for a in data["alerts"]
            if a["severity"] in ("Warning", "Critical") and a["location"].get("criterion_id")
        ]
    ]
