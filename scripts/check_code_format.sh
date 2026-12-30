#!/bin/sh
set -eu

root=$(git rev-parse --show-toplevel)
cd "$root"

if ! command -v uv >/dev/null 2>&1; then
  echo "Install uv before running this script." >&2
  exit 1
fi

if [ ! -x frontend/node_modules/.bin/prettier ]; then
  echo "Prettier is missing. Run npm install in frontend first." >&2
  exit 1
fi

# Use locked tools so global installations cannot change commit checks.
uv run --locked ruff check .
uv run --locked ruff format --check .
npm --prefix frontend run format:check
npm --prefix frontend run lint
# Check staged Markdown and configuration files for whitespace issues too.
git diff --cached --check
git diff --check
