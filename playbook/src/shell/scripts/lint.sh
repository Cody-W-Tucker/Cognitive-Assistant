#!/usr/bin/env bash
set -euo pipefail

root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
cd "$root"

files=()
while IFS= read -r -d '' file; do
  if [ -f "$file" ]; then
    files+=("$file")
  fi
done < <(git ls-files -z --cached --others --exclude-standard -- '*.sh' '*.bash')

[ "${#files[@]}" -gt 0 ] || exit 0

if ! report=$(shellcheck -- "${files[@]}" 2>&1); then
  echo "shellcheck found problems. Fix the scripts; https://www.shellcheck.net/wiki/SC<number> explains a finding:"
  printf '%s\n' "$report"
  exit 1
fi
