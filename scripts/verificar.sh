#!/usr/bin/env bash
# RNF05/RNF06: verificações de qualidade do próprio SDQE. Rode antes de cada commit.
set -euo pipefail
ruff check src tests scripts/verificar_rastreabilidade.py
ruff format --check src tests scripts/verificar_rastreabilidade.py
mypy src
# 0.2.0 (REQ-02): integridade da matriz de rastreabilidade da iniciativa.
python scripts/verificar_rastreabilidade.py
pytest --cov --cov-fail-under=90 "$@"
