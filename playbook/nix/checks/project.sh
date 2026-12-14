set -euo pipefail

temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
export PROJECT_TEST_LOG="$temp/api.log"
export PROJECT_TEST_RUN="$temp/run.log" PROJECT_TEST_SYNC="$temp/sync.log"
export PROJECT_TEST_RULE="$temp/rule.json"
export PROJECT_TEST_SETTINGS="$temp/settings.json"
export PROJECT_TEST_NIX="$temp/nix.log"
printf '{"allow_squash_merge":true,"delete_branch_on_merge":false}\n' >"$PROJECT_TEST_SETTINGS"

cli=$1
mkdir "$temp/bin"
{
  printf '#!%s\n' "$BASH"
  printf '%s\n' 'if [ "$2" = sync ]; then echo sync >>"$PROJECT_TEST_SYNC"; exit 1; fi'
  printf '%s\n' 'printf "%s\n" "$@" >"$PROJECT_TEST_RUN"'
} >"$temp/bin/no-mistakes"
chmod +x "$temp/bin/no-mistakes"
{
  printf '#!%s\n' "$BASH"
  printf '%s\n' 'case "${!#}" in' \
    '  git-upload-pack*) exec git-upload-pack "$PROJECT_TEST_ORIGIN" ;;' \
    '  git-receive-pack*) exec git-receive-pack "$PROJECT_TEST_ORIGIN" ;;' \
    'esac' 'exit 1'
} >"$temp/bin/ssh"
chmod +x "$temp/bin/ssh"
export PROJECT_TEST_ORIGIN="$temp/origin.git" GIT_SSH_COMMAND="$temp/bin/ssh"
export PATH="$temp/bin:$PATH"

project() { "$cli" "$@"; }
refuse() {
  if "$@"; then
    printf 'Expected refusal: %s\n' "$*" >&2
    exit 1
  fi
}

git init -q --bare -b trunk "$temp/origin.git"
git clone -q "$temp/origin.git" "$temp/repo"
cd "$temp/repo"
git commit -q --allow-empty -m base
git push -q origin HEAD
base=$(git rev-parse HEAD)
git commit -q --allow-empty -m local-only

refuse project start trunk
refuse project start --bad
project start feat/test
worktree="$temp/repo.worktrees/feat/test"
test "$(git -C "$worktree" rev-parse HEAD)" = "$base"
test "$(git symbolic-ref --short HEAD)" = trunk
refuse git -C "$worktree" config --get branch.feat/test.merge
refuse project ship "intent"
cd "$worktree"
touch untracked
refuse project ship "intent"
test ! -e "$PROJECT_TEST_RUN"
git add untracked
git commit -qm feature
git remote set-url origin git@github.com:owner/demo.git
export PROJECT_TEST_HEAD
printf 'pipeline\n' >doc.txt
git add doc.txt
git commit -qm "no-mistakes(document): pushed by the pipeline"
PROJECT_TEST_HEAD=$(git rev-parse HEAD)
git reset -q --hard HEAD~1
for command in start ship status finish pr-workflow update-workflow docs-workflow protect; do
  for flag in --help -h; do
    project "$command" "$flag" | grep -q "^Usage: project $command"
  done
done
refuse project update-workflow main
project update-workflow "$PROJECT_TEST_HEAD" |
  grep -qx "    uses: Cody-W-Tucker/Cognitive-Assistant/.github/workflows/update-inputs.yml@$PROJECT_TEST_HEAD"
refuse project docs-workflow main
project docs-workflow "$PROJECT_TEST_HEAD" |
  grep -qx "    uses: Cody-W-Tucker/Cognitive-Assistant/.github/workflows/docs.yml@$PROJECT_TEST_HEAD"
project docs-workflow "$PROJECT_TEST_HEAD" |
  grep -qxF "      publish: \${{ github.event_name != 'pull_request' }}"
refuse project ship -x
refuse project ship --intent "Ship the thing"
test ! -e "$PROJECT_TEST_RUN"
project ship "Ship the thing"
printf 'axi\nrun\n--intent\nShip the thing\n' >"$temp/expected"
cmp "$temp/expected" "$PROJECT_TEST_RUN"
project ship -- "-x marks the spot"
printf 'axi\nrun\n--intent\n-x marks the spot\n' >"$temp/expected"
cmp "$temp/expected" "$PROJECT_TEST_RUN"
rm "$PROJECT_TEST_RUN"
mkdir "$temp/intent"
printf '   \n' >"$temp/intent/blank.txt"
printf 'Ship the thing.\nThe user chose squash merges.\n' >"$temp/intent/intent.txt"
refuse project ship --intent-file
refuse project ship --intent-file "$temp/intent/missing.txt"
refuse project ship --intent-file "$temp/intent/blank.txt"
refuse project ship --intent-file "$temp/intent/intent.txt" extra
test ! -e "$PROJECT_TEST_RUN"
mkdir sub
(cd sub && project ship --intent-file ../../../../intent/intent.txt)
rmdir sub
printf 'axi\nrun\n--intent-file\n%s\n' "$temp/intent/intent.txt" >"$temp/expected"
cmp "$temp/expected" "$PROJECT_TEST_RUN"
rm "$PROJECT_TEST_RUN"
touch unsaved
project ship
rm unsaved
printf 'axi\nrun\n' >"$temp/expected"
cmp "$temp/expected" "$PROJECT_TEST_RUN"
rm "$PROJECT_TEST_RUN"
(cd "$temp/repo" && refuse project ship)
git push -q origin "$PROJECT_TEST_HEAD:refs/heads/feat/test" "$PROJECT_TEST_HEAD:refs/pull/9/head"
feature=$(git rev-parse HEAD)
project ship "Ship the thing"
test "$(git rev-parse HEAD)" = "$PROJECT_TEST_HEAD"
grep -q '^run$' "$PROJECT_TEST_RUN"
grep -q sync "$PROJECT_TEST_SYNC"
rm "$PROJECT_TEST_RUN"
git reset -q --hard "$feature"
touch follow-up
git add follow-up
git commit -qm follow-up
project ship "Ship the thing" 2>"$temp/ship.err"
grep -q "put yours on top" "$temp/ship.err"
test "$(git rev-parse HEAD~1)" = "$PROJECT_TEST_HEAD"
test "$(git log -1 --format=%s)" = follow-up
rm "$PROJECT_TEST_RUN"
git reset -q --hard "$feature"
printf 'local\n' >doc.txt
git add doc.txt
git commit -qm conflicting
conflicting=$(git rev-parse HEAD)
refuse project ship "Ship the thing" 2>"$temp/ship.err"
grep -q "conflict with ones on origin's feat/test" "$temp/ship.err"
test "$(git rev-parse HEAD)" = "$conflicting"
test -z "$(git status --porcelain)"
test ! -e "$PROJECT_TEST_RUN"
git reset -q --hard "$feature"

gh() {
  local payload
  printf '%s\n' "$*" >>"$PROJECT_TEST_LOG"
  case "$*" in
    *'--method PUT repos/owner/demo/pulls/9/merge'*)
      [[ "$*" == *"merge_method=squash -f sha=$PROJECT_TEST_HEAD" ]] || return 1
      payload=$(git --git-dir="$PROJECT_TEST_ORIGIN" commit-tree "$PROJECT_TEST_HEAD^{tree}" -p trunk -m squash)
      git --git-dir="$PROJECT_TEST_ORIGIN" update-ref refs/heads/trunk "$payload"
      printf '{"merged":true}\n'
      ;;
    *'repos/owner/demo/pulls?state=open&head=owner:feat/test'*) printf '9\n' ;;
    *'repos/owner/demo/pulls/9')
      jq -n --arg sha "$PROJECT_TEST_HEAD" '{
        state: "open", draft: false, base: {ref: "trunk", repo: {default_branch: "trunk"}},
        head: {sha: $sha, ref: "feat/test", repo: {full_name: "owner/demo"}}
      }'
      ;;
    *'--method POST repos/owner/demo/rulesets --input -')
      test ! -e "$PROJECT_TEST_RULE" || return 1
      payload=$(cat)
      jq -e '.bypass_actors == [] and .conditions.ref_name.include == ["~DEFAULT_BRANCH"]
        and any(.rules[]; .type == "pull_request" and .parameters.allowed_merge_methods == ["squash"])
        and any(.rules[]; .type == "required_status_checks" and
          .parameters.required_status_checks == [{context: "Playbook PR gate / No Mistakes", integration_id: 15368}])' \
        <<<"$payload" >/dev/null || return 1
      printf '%s\n' "$payload" >"$PROJECT_TEST_RULE"
      ;;
    *'--method PATCH repos/owner/demo -F delete_branch_on_merge=true')
      printf '{"allow_squash_merge":true,"delete_branch_on_merge":true}\n' >"$PROJECT_TEST_SETTINGS"
      ;;
    *'repos/owner/demo/rulesets?includes_parents=false')
      if [ -f "$PROJECT_TEST_RULE" ]; then
        printf '[[{"id":1,"name":"Playbook PR protection"}]]\n'
      else
        printf '[[]]\n'
      fi
      ;;
    *'repos/owner/demo/rulesets/1') cat "$PROJECT_TEST_RULE" ;;
    *'repos/owner/demo') cat "$PROJECT_TEST_SETTINGS" ;;
    *) return 99 ;;
  esac
}
export -f gh

nix() {
  printf '%s %s\n' "$PWD" "$1 ${!#}" >>"$PROJECT_TEST_NIX"
  case "$1" in
    eval)
      [ "$PROJECT_TEST_AFTER_MERGE" != broken ] || return 1
      if [ "$PROJECT_TEST_AFTER_MERGE" = absent ]; then echo false; else echo true; fi
      ;;
    run) [ "$PROJECT_TEST_AFTER_MERGE" = passes ] ;;
    *) return 99 ;;
  esac
}
export -f nix
export PROJECT_TEST_AFTER_MERGE=passes

project protect | jq -e '.enforcement == "active"' >/dev/null
test ! -e "$PROJECT_TEST_LOG"
refuse project protect --status
project protect --apply
project protect --status
project protect --apply
jq '.enforcement = "disabled"' "$PROJECT_TEST_RULE" >"$temp/drift.json"
mv "$temp/drift.json" "$PROJECT_TEST_RULE"
refuse project protect --apply
refuse project status x
project status >"$temp/status.out"
grep -qx "Once the person approves this head: project finish 9 $PROJECT_TEST_HEAD" "$temp/status.out"
grep -q "no-mistakes(document): pushed by the pipeline" "$temp/status.out"
project status 9 | cmp - "$temp/status.out"
refuse project finish 9 "$base"
refuse grep -q 'method PUT' "$PROJECT_TEST_LOG"
project finish 9 "$PROJECT_TEST_HEAD" >"$temp/finish.out" 2>"$temp/finish.err"
grep -q "Git could not fast-forward it" "$temp/finish.err"
test ! -e "$PROJECT_TEST_NIX"
test -d "$worktree"
grep -q "^The work for this PR is still in $worktree on feat/test\. Remove both with git -C .* worktree remove .* once it holds nothing the PR lacks; if it does, ask the person\.$" "$temp/finish.out"
git -C "$temp/repo" fetch -q origin
git -C "$temp/repo" reset -q --hard origin/trunk
cd "$temp/repo"
project finish 9 "$PROJECT_TEST_HEAD" >"$temp/finish.out"
grep -q "^Updated trunk in $temp/repo" "$temp/finish.out"
grep -q "^The work for this PR is still in $worktree on feat/test\." "$temp/finish.out"
eval "$(sed -n 's/.*Remove both with \(git .*\) and \(git .*\) once it holds.*/\1 \&\& \2/p' "$temp/finish.out")"
test ! -e "$worktree"
refuse git -C "$temp/repo" show-ref --verify --quiet refs/heads/feat/test
project finish 9 "$PROJECT_TEST_HEAD" >"$temp/finish.out"
refuse grep -q "still in" "$temp/finish.out"
test ! -e "$PROJECT_TEST_NIX"
touch "$temp/repo/flake.nix"
for PROJECT_TEST_AFTER_MERGE in passes absent fails broken; do
  : >"$PROJECT_TEST_NIX"
  project finish 9 "$PROJECT_TEST_HEAD" >"$temp/finish.out" 2>"$temp/finish.err"
  case "$PROJECT_TEST_AFTER_MERGE" in
    passes | fails) grep -qxF "$temp/repo run .#after-merge" "$PROJECT_TEST_NIX" ;;
    *) refuse grep -q ' run ' "$PROJECT_TEST_NIX" ;;
  esac
  case "$PROJECT_TEST_AFTER_MERGE" in
    fails | broken) grep -q "after-merge step failed.*Retry with cd .* && nix run \.#after-merge" "$temp/finish.err" ;;
    *) refuse grep -q "after-merge" "$temp/finish.err" ;;
  esac
done
cd "$temp/repo"
test "$(git rev-parse HEAD)" = "$(git --git-dir="$temp/origin.git" rev-parse trunk)"
