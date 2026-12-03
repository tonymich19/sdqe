#!/usr/bin/env bash
# RNF05/RNF06: verificações de qualidade do próprio SDQE. Rode antes de cada commit.
set -euo pipefail
ruff check src tests
ruff format --check src tests
mypy src
pytest --cov --cov-fail-under=85 "$@"
