failures=0
gaps=0
offers=0

pass() { printf 'ok    %s\n' "$1"; }
fail() {
  printf 'fix   %s\n      %s\n' "$1" "$2"
  failures=$((failures + 1))
}
note() { printf 'note  %s\n      %s\n' "$1" "$2"; }
offer() {
  printf 'offer %s\n      %s\n' "$1" "$2"
  offers=$((offers + 1))
}
gap() {
  printf 'gap   %s\n      %s\n' "$1" "$2"
  gaps=$((gaps + 1))
}

input_drvs() {
  nix derivation show "$1" 2>/dev/null | jq -r '.derivations[].inputs.drvs | keys[]' 2>/dev/null || true
}

if ! root=$(git rev-parse --show-toplevel 2>/dev/null); then
  echo "playbook-doctor: run it inside the project's Git repository; the playbook only works on projects kept in Git." >&2
  exit 2
fi
cd "$root"

system=$(nix eval --impure --raw --expr builtins.currentSystem)

alias=""
if [ -f flake.lock ]; then
  alias=$(jq -r '.nodes as $n | $n.root.inputs | to_entries[] | select(.key != "playbook" and (.value | type) == "string" and $n[.value].original.repo == "Cognitive-Assistant" and $n[.value].original.dir == "playbook") | .key' flake.lock | head -n 1)
fi
if [ -f flake.lock ] && [ "$(jq -r '.nodes.root.inputs.playbook // empty' flake.lock)" != "" ]; then
  pass "flake input: playbook is locked in flake.lock"
elif [ -n "$alias" ]; then
  fail "flake input" "The playbook is locked as input $alias; rename it to playbook in flake.nix and flake.lock, as the bootstrap skill's wire.md shows, so every playbook#<tool> command and skill resolves it."
else
  fail "flake input" "Add the playbook as a flake input named playbook and lock it; every other piece runs the version that lock pins."
fi

check_names=$(nix eval --json ".#checks.$system" --apply builtins.attrNames 2>/dev/null | jq -r '.[]' || true)
lint_check=""
for name in $check_names; do
  if input_drvs ".#checks.$system.$name" | grep -q -- '-playbook-lint\.drv$'; then
    lint_check=$name
    break
  fi
done
if [ -n "$lint_check" ]; then
  pass "flake checks: checks.$system.$lint_check runs playbook-lint"
else
  fail "flake checks" "Add a check that runs playbook-lint over the project, so nix flake check fails on a finding and no change merges past a lesson."
fi

shell_inputs=$(input_drvs ".#devShells.$system.default")
for tool in playbook-lint playbook-lsp playbook-skills playbook-rules playbook-agents project; do
  if grep -q -- "-$tool\.drv$" <<<"$shell_inputs"; then
    pass "dev shell: $tool"
  else
    case "$tool" in
      playbook-lint) why="Put playbook-lint on the default dev shell's path, so the agent can run the checks itself before its turn ends." ;;
      playbook-lsp) why="Put playbook-lsp on the default dev shell's path, so the editor shows findings while code is written." ;;
      playbook-skills) why="Run playbook-skills from the default dev shell's hook, so the skills in the project match the locked playbook version." ;;
      playbook-rules) why="Run playbook-rules init with the project's languages from the default dev shell's hook, so a fresh checkout of this kind of project names the playbook's baseline for its languages. Once checks/playbook.yml is committed init does nothing, so an existing project takes another language with playbook-rules add instead of listing it here." ;;
      playbook-agents) why="Run playbook-agents init from the default dev shell's hook, so AGENTS.md carries the playbook's delivery route from one shared copy." ;;
      project) why="Put the playbook's project package on the default dev shell's path, so project start, ship, status and finish behave as the locked playbook's AGENTS.md says rather than as whatever version is installed system-wide." ;;
    esac
    fail "dev shell: $tool" "$why"
  fi
done

turn_name=$(nix eval --raw ".#packages.$system.turn-check.name" 2>/dev/null || true)
case "$turn_name" in
  playbook-turn-check) pass "end of turn: packages.$system.turn-check is playbook-turn-check" ;;
  "") fail "end of turn" "Expose playbook-turn-check as packages.$system.turn-check, so every harness runs it with nix run .#turn-check when an agent turn ends." ;;
  *) pass "end of turn: packages.$system.turn-check is this project's own check, $turn_name" ;;
esac

if command -v playbook-harness >/dev/null 2>&1; then
  pass "harness: playbook-harness runs .#turn-check when an agent turn ends"
else
  fail "harness" "Enable programs.playbook from this flake's homeManagerModules.default in the system configuration, so every coding agent runs .#turn-check at the end of its turn and sees the rules while it edits."
fi

if [ -f .claude/settings.json ] && jq -e '[.hooks.Stop[]?.hooks[]?.command] | any(. == "nix run .#turn-check")' .claude/settings.json >/dev/null 2>&1; then
  fail "end of turn: Claude Code" "Remove the Stop hook running nix run .#turn-check from .claude/settings.json; playbook-harness already runs it, so the check would run twice."
fi

if [ -f .no-mistakes.yaml ]; then
  if grep -q 'nix flake check' .no-mistakes.yaml; then
    pass "pipeline: .no-mistakes.yaml runs nix flake check"
  else
    fail "pipeline" "Make the pipeline's lint command run nix flake check from a clean worktree, so the playbook checks gate every change."
  fi
else
  fail "pipeline" "Add a pipeline configuration whose lint command runs nix flake check from a clean worktree without an approved .envrc."
fi

if [ -f checks/playbook.yml ]; then
  pass "rules: checks/playbook.yml names the playbook baseline this project takes"
  rules_status=$(playbook-rules status --tsv)
  while IFS=$'\t' read -r state id _ detail; do
    case "$state" in
      behind | diverged | disabled-behind | off-with-copy) fail "rule $id" "$detail; playbook-rules diff $id shows both versions." ;;
      off-untaken) fail "rule $id" "$detail." ;;
      off-behind) fail "rule $id" "$detail." ;;
      retired | off-retired) fail "rule $id" "$detail." ;;
      modified) note "rule $id" "$detail; playbook-rules diff $id shows the change, and playbook-request-feature sends it." ;;
      disabled | off) note "rule $id" "$detail" ;;
      missing) note "rule $id" "$detail, or leave it out." ;;
    esac
  done <<<"$rules_status"
elif [ -f checks/sgconfig.yml ] && grep -rqs '^[[:space:]]*playbook:' checks/rules; then
  fail "rules" "This project carries copies of the playbook's rules. Run playbook-rules migrate and commit the result: it keeps the copies changed here, switches off with their reasons the ones disabled here, and names the rest of the baseline in checks/playbook.yml so they run from the locked playbook."
elif [ -f checks/sgconfig.yml ]; then
  note "rules" "checks/sgconfig.yml runs only this project's own rules; run playbook-rules migrate to name the playbook baseline in checks/playbook.yml, keeping these rules."
else
  fail "rules" "Run playbook-rules add and commit checks/playbook.yml, which names the languages whose playbook rules this project runs."
fi

covered=$(for rule in $(active_rule_files); do rule_language "$rule"; done | sort -u)
for lang in $(project_languages); do
  if ! grep -qx "$lang" <<<"$covered"; then
    gap "lessons: $lang" "No rule covers $lang yet, here or in the playbook; run playbook-fit for the lessons and a reference rule to start from."
  fi
done

while IFS= read -r file; do
  id=$(integration_field "$file" id)
  status=$(integration_field "$file" status)
  package=$(integration_field "$file" package)
  escaped=$(printf '%s' "$package" | sed 's/[^A-Za-z0-9_-]/\\&/g')
  if grep -Eq -- "-$escaped-[0-9][^/]*\.drv$" <<<"$shell_inputs"; then
    pass "integration $id ($status): $package is on the dev shell"
    ready=$(integration_field "$file" ready)
    if [ -n "$ready" ] && [ ! -e "$ready" ]; then
      note "integration $id: not set up" "$(integration_field "$file" setup)"
    fi
  elif integration_applies "$file"; then
    offer "integration $id ($status)" "$(integration_field "$file" offer) Bootstrap's Integrate step asks the person whether to take it."
  fi
done < <(integration_files)

if [ "$failures" -gt 0 ]; then
  printf '\n%s piece(s) to fix, %s gap(s) to report, %s integration(s) to offer.\n' "$failures" "$gaps" "$offers"
  exit 1
fi
printf '\nWiring complete; %s gap(s) to report, %s integration(s) to offer.\n' "$gaps" "$offers"
