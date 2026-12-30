#!/bin/sh
set -eu

root=$(git rev-parse --show-toplevel)
cd "$root"

# Use a tracked directory because Git does not distribute .git/hooks.
git config core.hooksPath .githooks
echo "Enabled Git hooks in .githooks."
