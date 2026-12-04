#!/usr/bin/env bash
# Gera o pacote ZIP distribuível a partir do commit atual: bash scripts/empacotar.sh [pasta]
# O ZIP leva src/sdqe/BUILD (versão, commit, data do commit): `sdqe --version` identifica o
# build mesmo sem .git (P-14). Ao lado do ZIP fica o arquivo .sha256.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "Há mudanças não commitadas: faça commit antes de empacotar." >&2
  exit 2
fi
VER="$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')"
COMMIT="$(git rev-parse --short=12 HEAD)"
STAMP="$(git log -1 --format=%ct)"
DATA="$(git log -1 --format=%cd --date=format:%Y-%m-%d)"
NOME="sdqe-$VER"
OUT="$(mkdir -p "${1:-dist}" && cd "${1:-dist}" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
git archive --format=tar --prefix="$NOME/" HEAD | tar -x -C "$TMP"
echo "v$VER $COMMIT $DATA" > "$TMP/$NOME/src/sdqe/BUILD"
# Datas fixas (do commit) e ordem estável: o mesmo commit gera o mesmo ZIP.
find "$TMP/$NOME" -exec touch -h -d "@$STAMP" {} +
rm -f "$OUT/$NOME.zip" "$OUT/$NOME.zip.sha256"
(cd "$TMP" && find "$NOME" -print | LC_ALL=C sort | TZ=UTC zip -qX -@ "$OUT/$NOME.zip")
(cd "$OUT" && sha256sum "$NOME.zip" > "$NOME.zip.sha256")
echo "Pacote: $OUT/$NOME.zip"
echo "Build: v$VER $COMMIT $DATA"
cat "$OUT/$NOME.zip.sha256"
