#!/usr/bin/env bash
set -euo pipefail

root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
cd "$root"

[ -f go.mod ] || exit 0
[ -n "$(git ls-files --cached --others --exclude-standard -- '*.go')" ] || exit 0

if ! report=$(golangci-lint run 2>&1); then
  echo "golangci-lint run found problems. Fix the code; golangci-lint help linters describes each linter:"
  printf '%s\n' "$report"
  exit 1
fi
