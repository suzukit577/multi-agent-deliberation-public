#!/bin/sh
set -eu

root=$(git rev-parse --show-toplevel)
cd "$root"

# .git/hooksを直接配布できないGitの仕様を避け、追跡可能なhook directoryへ切り替える
git config core.hooksPath .githooks
echo "Git hooksを有効化しました: .githooks"
