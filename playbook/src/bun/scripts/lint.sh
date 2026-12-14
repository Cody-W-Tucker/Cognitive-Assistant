#!/usr/bin/env bash
set -euo pipefail

root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
cd "$root"

if ! report=$(biome lint --error-on-warnings --no-errors-on-unmatched 2>&1); then
  echo "biome lint found problems. Fix the code; biome explain <rule> explains a finding:"
  printf '%s\n' "$report"
  exit 1
fi
