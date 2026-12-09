#!/usr/bin/env bash
set -euo pipefail

if root=$(git rev-parse --show-toplevel 2>/dev/null); then
  cd "$root"
  shell_files=(git ls-files -z --cached --others --exclude-standard -- '*.sh' '*.bash')
else
  shell_files=(find . -type f '(' -name '*.sh' -o -name '*.bash' ')' -print0)
fi

check_shell() {
  "${shell_files[@]}" | while IFS= read -r -d '' file; do
    if [[ -f "$file" ]]; then
      printf '%s\0' "$file"
    fi
  done | xargs -0 -r shellcheck --
}

run_check() {
  local report
  if ! report=$("$@" 2>&1); then
    printf '%s\n' "$report"
    return 1
  fi
}

status=0
run_check ruff check --no-cache . || status=1
run_check biome lint --error-on-warnings --no-errors-on-unmatched . || status=1
if ! report=$(check_shell 2>&1); then
  printf '%s\n' "$report"
  status=1
fi
exit "$status"
