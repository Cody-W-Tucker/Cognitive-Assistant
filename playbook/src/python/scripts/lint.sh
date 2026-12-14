#!/usr/bin/env bash
set -euo pipefail

root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
cd "$root"

if ! report=$(ruff check 2>&1); then
  echo "ruff check found problems. Fix the code; ruff rule <code> explains a finding:"
  printf '%s\n' "$report"
  exit 1
fi
