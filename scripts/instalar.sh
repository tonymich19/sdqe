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
# Build (P-14): o ZIP distribuível já traz src/sdqe/BUILD, copiado para o pacote na
# instalação. Num checkout git sem esse arquivo, grava o commit ao lado do pacote instalado.
PKG="$(.venv/bin/python -c 'import sdqe, pathlib; print(pathlib.Path(sdqe.__file__).parent)')"
if [ ! -s src/sdqe/BUILD ] && git rev-parse --git-dir >/dev/null 2>&1; then
  case "$PKG" in
    "$PWD/src/"*) ;;                     # modo --dev (editável): o commit vem do git
    *) echo "git $(git describe --always --dirty --abbrev=12)" > "$PKG/BUILD" ;;
  esac
fi
.venv/bin/sdqe --version
if ! command -v claude >/dev/null 2>&1; then
  echo "Aviso: Claude CLI não encontrado no PATH; use --sem-ia ou instale e autentique o CLI."
  exit 0
fi
echo "Claude CLI encontrado: $(command -v claude)"
# Só a versão, se está autenticado e o método (nunca tokens, e-mail ou organização).
VERSAO="$(claude --version 2>/dev/null | head -n1 || true)"
echo "Versão do Claude CLI: ${VERSAO:-não lida}"
claude auth status --json 2>/dev/null | .venv/bin/python -c '
import json, sys
try:
    d = json.load(sys.stdin)
except Exception:
    print("Autenticação: não foi possível ler `claude auth status`")
    sys.exit(0)
ok = "sim" if d.get("loggedIn") else "não"
method = d.get("authMethod") or "não informado"
print(f"Autenticado: {ok} (método: {method})")
if not d.get("loggedIn"):
    print("Rode `claude auth login` (OAuth da sua conta) antes das etapas com IA.")
' || true
.venv/bin/python - "$VERSAO" <<'PY'
import sys
from sdqe.llm.isolamento import VALIDATED_CLI_VERSIONS, parse_version
v = parse_version(sys.argv[1])
if v is None or v not in VALIDATED_CLI_VERSIONS:
    ok = ", ".join(sorted(VALIDATED_CLI_VERSIONS))
    print(f"Aviso: Claude CLI {v or '?'} não está entre as versões validadas para isolamento "
          f"({ok}). As etapas com IA ficam bloqueadas até validar. Veja docs/validacao-isolamento-cli.md")
PY
echo "Para verificar o isolamento sem enviar dados do projeto: sdqe diagnosticar"
