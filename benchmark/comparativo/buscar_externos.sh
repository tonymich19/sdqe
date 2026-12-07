#!/usr/bin/env bash
# Clona os participantes externos nos commits fixados em participantes.json, numa pasta própria
# (dado não confiável). Não instala nada, não roda nenhum script dos repositórios.
# Uso: benchmark/comparativo/buscar_externos.sh <pasta-vazia>
set -euo pipefail
dest="${1:?pasta de destino}"
mkdir -p "$dest"
python3 -I - "$(dirname "$0")/participantes.json" <<'PY' | while read -r repo commit; do
import json, sys
for p in json.load(open(sys.argv[1]))["participantes"]:
    if p["repo"] and "/" in p["repo"] and p["repo"] != "tonymich19/sdqe":
        print(p["repo"], p["commit"])
PY
  d="$dest/${repo//\//_}"
  [ -d "$d/.git" ] || git clone -q --filter=blob:none "https://github.com/$repo.git" "$d"
  git -C "$d" -c advice.detachedHead=false checkout -q "$commit"
  echo "$repo $(git -C "$d" rev-parse HEAD)"
done
