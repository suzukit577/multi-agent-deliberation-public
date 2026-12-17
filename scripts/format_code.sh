#!/bin/sh
set -eu

root=$(git rev-parse --show-toplevel)
cd "$root"

if ! command -v uv >/dev/null 2>&1; then
  echo "uvが見つかりません。先にuvをインストールしてください。" >&2
  exit 1
fi

# lock外のtoolが混入しないよう、project環境に固定したRuffを実行する
uv run --locked ruff check --fix .
uv run --locked ruff format .
npm --prefix frontend run format
