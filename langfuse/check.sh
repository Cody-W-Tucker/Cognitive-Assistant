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
for name in agents/root persona/alignment/SOUL persona/prompts/workflow/interview \
  harness/context/managed-shell harness/context/minimal-shell \
  harness/context/explore-agent harness/context/opencode \
  harness/intent/delegation harness/intent/environment harness/intent/managed-shell \
  harness/intent/minimal-shell harness/intent/rtk; do
  field prompt 2 | grep -qxF "$name"
done
for layer in root persona playbook harness; do
  field skill 3 | grep -qx "$layer"
done
python3 - <<'PY'
import json
import os
import runpy
from pathlib import Path

module = runpy.run_path("langfuse/push.py")
published = {
    a.name.removeprefix("harness/context/"): next(iter(a.files.values()))
    for a in module["discover"](Path.cwd())
    if a.kind == "prompt" and a.layer == "harness" and a.name.startswith("harness/context/")
}
assert published == json.loads(os.environ["HARNESS_PROMPTS"]), "Published prompts differ from Home Manager context"
PY
if field skill 4 | tr ',' '\n' | grep '^playbook/src/'; then
  exit 1
fi
if field prompt 4 | grep '^playbook/src/.*/\.agents/'; then
  exit 1
fi

export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
export LANGFUSE_BASE_URL=http://127.0.0.1:1 LANGFUSE_PUBLIC_KEY=none LANGFUSE_SECRET_KEY=none

expect() {
  local wanted=$1 output
  shift
  if output=$(langfuse-push "$@" 2>&1) || ! grep -qF -- "$wanted" <<<"$output"; then
    printf 'Expected a failure mentioning "%s", got: %s\n' "$wanted" "$output" >&2
    exit 1
  fi
}
reaches_server='GET /api/public/v2/prompts'

git symbolic-ref HEAD refs/heads/main
git commit -qm base
expect 'there is no origin/main'
git init -q --bare ../origin.git
git remote add origin ../origin.git
git push -q origin main
expect "$reaches_server"

git commit -q --allow-empty -m unmerged
expect 'main differs from origin/main'
git reset -q --hard HEAD~1

git checkout -q -b feat/example
expect 'on feat/example, not the default branch main'
expect "$reaches_server" --label dev
git checkout -q --detach
expect 'on a detached HEAD'

git checkout -q -b trunk main
git push -q origin trunk
git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/trunk
expect "$reaches_server"
git checkout -q main
expect 'on main, not the default branch trunk'
