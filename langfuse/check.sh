#!/usr/bin/env bash
set -euo pipefail

export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
cd "$1"
git init -q
git add -A -f
list=$(langfuse-push --list)
field() { awk -F '\t' -v kind="$1" -v column="$2" '$1 == kind { print $column }' <<<"$list"; }

for kind in prompt skill; do
  test -n "$(field "$kind" 2)"
  test -z "$(field "$kind" 2 | sort | uniq -d)"
done
for name in agents/root persona/alignment/SOUL persona/prompts/workflow/interview; do
  field prompt 2 | grep -qxF "$name"
done
for layer in root persona playbook; do
  field skill 3 | grep -qx "$layer"
done
if field skill 4 | tr ',' '\n' | grep '^playbook/src/'; then
  exit 1
fi
if field prompt 4 | grep '^playbook/src/.*/\.agents/'; then
  exit 1
fi
