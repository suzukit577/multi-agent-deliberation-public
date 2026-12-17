#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"

# CIとlocalで同じ監査条件を使い、依存とsource scanの実行漏れを防ぐ
uv run --locked pip-audit --progress-spinner off
uv run --locked bandit -r backend agents deliberation evaluation llm services utils cli.py settings.py -q
npm --prefix frontend audit --audit-level=high
