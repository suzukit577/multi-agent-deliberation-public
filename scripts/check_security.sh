#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"

# Run the same dependency and source checks locally and in CI.
uv run --locked pip-audit --progress-spinner off
uv run --locked bandit -r backend agents deliberation evaluation llm services utils cli.py settings.py -q
npm --prefix frontend audit --audit-level=high
