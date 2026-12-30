#!/bin/sh
set -eu

root=$(git rev-parse --show-toplevel)
cd "$root"

if ! command -v uv >/dev/null 2>&1; then
  echo "Install uv before running this script." >&2
  exit 1
fi

# Run the version of Ruff pinned in the project environment.
uv run --locked ruff check --fix .
uv run --locked ruff format .
npm --prefix frontend run format
