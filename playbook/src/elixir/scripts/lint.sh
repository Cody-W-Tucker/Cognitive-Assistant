#!/usr/bin/env bash
set -euo pipefail

root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
cd "$root"

[ -f mix.exs ] || exit 0

if ! grep -Eq '^[^#]*\{:credo,' mix.exs; then
  echo 'Credo is not a dependency, so the code was not linted. Add {:credo, "~> 1.7", only: [:dev, :test], runtime: false} to deps in mix.exs and run mix deps.get.'
  exit 1
fi

if ! report=$(mix credo --strict 2>&1 </dev/null); then
  echo "mix credo --strict found problems. Fix the code, or run mix deps.get if credo could not start; mix credo explain <file:line> explains a finding:"
  printf '%s\n' "$report"
  exit 1
fi
