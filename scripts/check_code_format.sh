#!/bin/sh
set -eu

root=$(git rev-parse --show-toplevel)
cd "$root"

if ! command -v uv >/dev/null 2>&1; then
  echo "uvが見つかりません。先にuvをインストールしてください。" >&2
  exit 1
fi

if [ ! -x frontend/node_modules/.bin/prettier ]; then
  echo "Prettierが見つかりません。先にfrontendでnpm installを実行してください。" >&2
  exit 1
fi

# lock済み環境で検査し、開発者ごとのglobal tool差をcommit判定へ持ち込まない
uv run --locked ruff check .
uv run --locked ruff format --check .
npm --prefix frontend run format:check
npm --prefix frontend run lint
# staged側も明示し、commit対象のMarkdownや設定ファイルの空白不備を見逃さない
git diff --cached --check
git diff --check
