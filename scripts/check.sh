#!/bin/bash
# Runs every project check and stops at the first failure.
# Usage: scripts/check.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== format"
uv run ruff format --check .
echo "== lint"
uv run ruff check .
echo "== types"
pyright  # installed with Homebrew, not in .venv; reads [tool.pyright] in pyproject.toml
echo "== unused code"
uv run vulture
echo "== tests"
uv run pytest -q
echo "All checks passed."
