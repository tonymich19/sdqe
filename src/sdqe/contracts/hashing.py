"""Hashes de conteúdo usados para identificar versões (RNF04; N-08 do M1).

Movido de ``sdqe.project`` para ``sdqe.contracts`` sem mudança de comportamento: o mesmo
cálculo serve ao núcleo e a quem lê os artefatos. ``sdqe.project`` reexporta os nomes.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

IGNORED_DIRS = {
    ".git",
    ".sdqe",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    ".tox",
}


def _inside_root(p: Path, root: Path) -> bool:
    """Arquivo comum dentro da raiz: nem link simbólico, nem caminho que resolve para fora."""
    if p.is_symlink():
        return False
    real, base = p.resolve(), root.resolve()
    return real == base or base in real.parents


def iter_files(base: Path, root: Path) -> list[Path]:
    """Arquivos do projeto; links simbólicos ficam de fora (não são lidos, enviados à IA nem
    alterados), para que um link não leve o SDQE a ler ou escrever fora da raiz."""
    if base.is_file():
        return [base] if _inside_root(base, root) else []
    out = []
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(root).parts
        if p.is_file() and not any(part in IGNORED_DIRS for part in rel) and _inside_root(p, root):
            out.append(p)
    return out


def file_hashes(root: Path, rels: list[str]) -> list[tuple[str, str]]:
    """(caminho relativo, sha256) de cada arquivo, na ordem usada por ``tree_hash`` (RF-009)."""
    out = []
    for rel in rels:
        base = (root / rel).resolve()
        if not base.exists():
            continue
        for f in iter_files(base, root):
            out.append((f.relative_to(root).as_posix(), hashlib.sha256(f.read_bytes()).hexdigest()))
    return out


def _tree(items: list[tuple[str, bytes]]) -> str:
    h = hashlib.sha256()
    for path, digest in items:
        h.update(path.encode())
        h.update(b"\0")
        h.update(digest)
    return h.hexdigest()


def tree_hash_pairs(pairs: list[tuple[str, str]]) -> str | None:
    """``tree_hash`` a partir de ``file_hashes``; None se um sha256 não é hexadecimal."""
    try:
        return _tree([(path, bytes.fromhex(sha)) for path, sha in pairs])
    except ValueError:
        return None


def tree_hash(root: Path, rels: list[str]) -> str:
    return _tree([(path, bytes.fromhex(sha)) for path, sha in file_hashes(root, rels)])
