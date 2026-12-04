#!/usr/bin/env bash
# Instala o SDQE numa .venv dentro deste repositório. Uso: bash scripts/instalar.sh [--dev]
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "Python 3.11+ é necessário")'
"$PY" -m venv .venv
if [ "${1:-}" = "--dev" ]; then
  .venv/bin/pip install -q -e ".[dev]"
else
  .venv/bin/pip install -q .
fi
.venv/bin/sdqe --version
if command -v claude >/dev/null 2>&1; then
  echo "Claude CLI encontrado: $(command -v claude)"
else
  echo "Aviso: Claude CLI não encontrado no PATH; use --sem-ia ou instale e autentique o CLI."
fi
