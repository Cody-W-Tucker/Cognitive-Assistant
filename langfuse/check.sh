#!/usr/bin/env bash
set -euo pipefail

export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
cd "$1"
cp -r langfuse/fixture ../prompts
library=$PWD
test ! -e "$library/.git"
git -C ../prompts init -q
git -C ../prompts add -A
prompts_listing=$(cd ../prompts && langfuse-push --list --source prompts | cut -f 1-3 | sort)
test "$prompts_listing" = "$(printf '%s\t%s\t%s\n' prompt agents/prompts root \
  prompt bots/scout/SOUL bot \
  prompt harness/context/opencode harness prompt harness/intent/delegation harness prompt harness/intent/machine harness \
  prompt hermes/prefix/no-filler hermes prompt hermes/soul-suffix hermes \
  prompt persona/alignment/SOUL persona skill trial-lookup bot skill trial-run persona)"
git init -q
git add -A -f
list=$(langfuse-push --list)
field() { awk -F '\t' -v kind="$1" -v column="$2" '$1 == kind { print $column }' <<<"$list"; }

for kind in prompt skill; do
  test -n "$(field "$kind" 2)"
  test -z "$(field "$kind" 2 | sort | uniq -d)"
done
for name in agents/root persona/prompts/workflow/interview; do
  field prompt 2 | grep -qxF "$name"
done
for name in experiment research boundary capability; do
  field skill 2 | grep -qxF "$name"
done
for name in persona-interview playbook-coherence playbook-evaluate \
  playbook-extract playbook-prune; do
  field skill 2 | grep -qxF "$name" && exit 1
done
python3 - <<'PY'
import runpy

internal_skill = runpy.run_path("langfuse/push.py")["internal_skill"]
cases = {
    "---\nname: x\ninternal: true\n---\n": True,
    "\ufeff---\ninternal: true # workflow only\n---\n": True,
    "---\ninternal:\ttrue\t# workflow only\n---\n": True,
    "---\nmetadata:\n  internal: true\n---\n": False,
    "---\ndescription: >-\n  internal: true\n---\n": False,
    "---\ninternal: false # workflow only\n---\n": False,
    "---\ninternal: \"true\"\n---\n": False,
    "internal: true\n": False,
}
for content, expected in cases.items():
    result = internal_skill(content)
    assert result is expected, (content, expected, result)
PY
field skill 3 | grep -qx root
python3 - <<'PY'
import json
import os
import runpy
from pathlib import Path

module = runpy.run_path("langfuse/push.py")
published = {
    a.name.removeprefix("harness/context/"): next(iter(a.files.values()))
    for a in module["discover"](Path.cwd().parent / "prompts", "prompts")
    if a.kind == "prompt" and a.layer == "harness" and a.name.startswith("harness/context/")
}
assert published == json.loads(os.environ["HARNESS_PROMPTS"]), "Published prompts differ from Home Manager context"
PY
cp -r langfuse/fixture-harness ../prompts-harness
git -C ../prompts-harness init -q
git -C ../prompts-harness add -A
prompts_harness_listing=$(cd ../prompts-harness && langfuse-push --list --source prompts | cut -f 1-3 | sort)
test "$prompts_harness_listing" = "$(printf '%s\t%s\t%s\n' \
  prompt harness/context/opencode harness \
  prompt harness/intent/delegation harness \
  prompt harness/intent/machine harness \
  prompt hermes/suffix/support-personal-and-business-work hermes)"
python3 - <<'PY'
import json
import os
import runpy
from pathlib import Path

module = runpy.run_path("langfuse/push.py")
published = {
    a.name.removeprefix("harness/context/"): next(iter(a.files.values()))
    for a in module["discover"](Path.cwd().parent / "prompts-harness", "prompts")
    if a.kind == "prompt" and a.layer == "harness" and a.name.startswith("harness/context/")
}
expected = json.loads(os.environ["HARNESS_PROMPTS_HARNESS"])
assert published == expected, "Published harness prompts differ from Home Manager context"
assert json.loads(os.environ["HARNESS_PROMPTS_DIRECT"]) == expected, "Direct harness context differs from prompts repository root"
PY
cp -r langfuse/fixture-manifest ../prompts-manifest
git -C ../prompts-manifest init -q
git -C ../prompts-manifest add -A
git -C ../prompts-manifest -c user.name=Test -c user.email=test@example.org commit -qm fixture
cat > ../harness-manifest.json <<'JSON'
{
  "intents": {
    "delegation": { "scope": "universal" },
    "machine": { "scope": "personal" }
  },
  "prompts": { "opencode": ["machine", "delegation"] },
  "composed": { "opencode": "Nix composed opencode text.\n" }
}
JSON
prompts_manifest_listing=$(cd ../prompts-manifest && langfuse-push --list --source prompts --harness-manifest ../harness-manifest.json | cut -f 1-3 | sort)
test "$prompts_manifest_listing" = "$(printf '%s\t%s\t%s\n' \
  prompt harness/context/opencode harness \
  prompt harness/intent/delegation harness \
  prompt harness/intent/machine harness)"
python3 - <<'PY'
import runpy
from pathlib import Path

module = runpy.run_path("langfuse/push.py")
manifest_path = str(Path.cwd().parent / "harness-manifest.json")
artifacts = module["discover"](Path.cwd().parent / "prompts-manifest", "prompts", manifest_path)
prompts = {artifact.name: artifact for artifact in artifacts if artifact.kind == "prompt"}
composed = prompts["harness/context/opencode"]
assert next(iter(composed.files.values())) == "Nix composed opencode text.\n", composed.files
assert composed.sources == (manifest_path, "harness/context/machine.md", "harness/context/delegation.md"), composed.sources
assert composed.intents == ("harness/intent/machine", "harness/intent/delegation"), composed.intents
assert [artifact.name for artifact in artifacts if manifest_path in artifact.sources] == ["harness/context/opencode"]
inside_path = str(Path.cwd().parent / "prompts-manifest" / "harness-manifest.json")
Path(inside_path).write_text(Path(manifest_path).read_text())
inside = module["discover"](Path.cwd().parent / "prompts-manifest", "prompts", inside_path)
inside_composed = next(artifact for artifact in inside if artifact.name == "harness/context/opencode")
assert inside_composed.sources == ("harness-manifest.json", "harness/context/machine.md", "harness/context/delegation.md"), inside_composed.sources
try:
    module["require_committed"](Path.cwd().parent / "prompts-manifest", inside)
except module["Failure"] as error:
    assert "harness-manifest.json" in str(error), error
else:
    raise AssertionError("untracked in-repo manifest passed the production gate")
module["require_committed"](Path.cwd().parent / "prompts-manifest", artifacts)
Path(inside_path).unlink()
module["require_committed"](Path.cwd().parent / "prompts-manifest", inside)
repo = Path.cwd().parent / "prompts-manifest"
(repo / ".gitignore").write_text("harness-manifest.json\n")
Path(inside_path).write_text(Path(manifest_path).read_text())
try:
    module["require_committed"](repo, inside)
except module["Failure"] as error:
    assert "harness-manifest.json" in str(error), error
else:
    raise AssertionError("ignored in-repo manifest passed the production gate")
module["require_committed"](repo, artifacts)
Path(inside_path).unlink()
(repo / ".gitignore").unlink()
module["require_committed"](repo, inside)
assert all("context.json" not in source for artifact in artifacts for source in artifact.sources)
assert prompts["harness/intent/delegation"].scope == "universal"
assert prompts["harness/intent/machine"].scope == "personal"
assert next(iter(prompts["harness/intent/delegation"].files.values())) == "Fixture delegation.\n"
assert next(iter(prompts["harness/intent/machine"].files.values())) == "Fixture machine.\n"
PY
printf 'Fixture ghost.\n' > ../prompts-manifest/harness/context/ghost.md
cat > ../harness-manifest-ghost.json <<'JSON'
{
  "intents": {
    "delegation": { "scope": "universal" },
    "ghost": { "scope": "personal" }
  },
  "prompts": { "opencode": ["delegation", "ghost"] },
  "composed": { "opencode": "Ignored.\n" }
}
JSON
if output=$(cd ../prompts-manifest && langfuse-push --list --source prompts --harness-manifest ../harness-manifest-ghost.json 2>&1); then
  printf 'Expected missing tracked harness context failure, got: %s\n' "$output" >&2
  exit 1
fi
grep -qF -- 'missing tracked harness context: harness/context/ghost.md' <<<"$output"
rm ../prompts-manifest/harness/context/ghost.md
python3 - <<'PY'
import json
import os
import runpy
import tempfile
from pathlib import Path
from types import SimpleNamespace

with tempfile.TemporaryDirectory() as cache:
    os.environ["XDG_CACHE_HOME"] = cache
    write = runpy.run_path("langfuse/push.py")["write_manifest"]
    client = SimpleNamespace(base="http://127.0.0.1:1", project="fixture")
    write(client, {"skills": {}, "prompts": {"agents/root": {"version": 1}, "retired": {"version": 1}}}, "library")
    write(client, {"skills": {}, "prompts": {"agents/prompts": {"version": 2}}}, "prompts")
    write(client, {"skills": {}, "prompts": {"agents/root": {"version": 3}}}, "library")
    manifest = json.loads((Path(cache) / "cognitive-assistant/langfuse-versions.json").read_text())
versions = {name: entry["version"] for name, entry in manifest["prompts"].items()}
assert versions == {"agents/root": 3, "agents/prompts": 2}, versions
PY
if cut -f 4 <<<"$list" | tr ',' '\n' | grep '^langfuse/fixture/'; then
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
