set -euo pipefail

replay=$1
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null

project="$temp/example"
other="$temp/example-other"
git init -q -b main "$project"
mkdir -p "$project/checks/rules" "$project/src"
printf 'ruleDirs:\n  - rules\n' >"$project/checks/sgconfig.yml"
cat >"$project/checks/rules/no-debug.yml" <<'EOF'
id: no-debug
language: javascript
severity: hint
message: no debug calls
files:
  - src/**
rule:
  pattern: debug($$$)
metadata:
  lesson: quiet-code
EOF

echo 'run()' >"$project/src/main.js"
git -C "$project" add src

claude_dir() {
  local dir="$HOME/.claude/projects/${1//[^A-Za-z0-9]/-}"
  mkdir -p "$dir"
  echo "$dir"
}

claude_call() {
  jq -cn --arg session "$1" --arg cwd "$2" --arg id "$3" --arg name "$4" --argjson input "$5" \
    '{type: "assistant", sessionId: $session, cwd: $cwd, timestamp: "2026-01-02T00:00:00Z",
      message: {content: [{type: "tool_use", id: $id, name: $name, input: $input}]}}'
}

write_input() {
  jq -cn --arg path "$1" --arg content "$2" '{file_path: $path, content: $content}'
}

edit_input() {
  jq -cn --arg path "$1" --arg old "$2" --arg new "$3" '{file_path: $path, old_string: $old, new_string: $new}'
}

{
  claude_call one "$project" c1 Write "$(write_input "$project/src/a.js" $'debug(1)\n')"
  claude_call one "$project" c2 Edit "$(edit_input "$project/src/a.js" 'debug(1)' 'run(1)')"
  claude_call one "$project" c3 Edit "$(edit_input "$project/src/b.js" '  debug(2)' $'  debug(2)\n  run(2)')"
  claude_call one "$project" c4 Write "$(write_input "$project/outside.js" $'debug(3)\n')"
  claude_call one "$project" c5 Write "$(write_input "$temp/scratch/src/c.js" $'debug(4)\n')"
  claude_call one "$project" c6 Write "$(write_input "$project/src/failed.js" $'debug(5)\n')"
  claude_call one "$project" p1 mcp__host__write '{"path":"src/e.js","content":"debug(8)"}'
  echo '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"c6","is_error":true}]}}'
  echo '{"truncated'
} >"$(claude_dir "$project")/one.jsonl"

claude_call two "$other" o1 Write "$(write_input "$other/src/a.js" $'debug(1)\n')" >"$(claude_dir "$other")/two.jsonl"

codex_session() {
  local file="$HOME/.codex/sessions/2026/01/03/rollout-$1.jsonl"
  mkdir -p "$(dirname "$file")"
  jq -cn --arg id "$1" --arg cwd "$2" '{type: "session_meta", payload: {id: $id, cwd: $cwd}}' >"$file"
  shift 2
  local patch call=0
  for patch in "$@"; do
    call=$((call + 1))
    jq -cn --arg id "$file-$call" --arg patch "$patch" \
      '{type: "response_item", timestamp: "2026-01-03T00:00:00Z",
        payload: {type: "custom_tool_call", name: "apply_patch", call_id: $id, input: $patch}}' >>"$file"
  done
}

codex_session three "$project.worktrees/feat/thing" \
  $'*** Begin Patch\n*** Add File: src/d.js\n+debug(6)\n*** End Patch' \
  $'*** Begin Patch\n*** Update File: src/d.js\n@@\n-debug(6)\n+run(6)\n*** End Patch'
codex_session four "$other" $'*** Begin Patch\n*** Add File: src/a.js\n+debug(7)\n*** End Patch'

mkdir -p "$HOME/.local/share/opencode"
sqlite3 "$HOME/.local/share/opencode/opencode.db" <<EOF
create table session_v2 (id text, directory text);
create table session_message (id text, session_id text, type text, seq integer, time_created integer, data text);
insert into session_v2 values ('five', '$project'), ('six', '$other');
insert into session_message values
  ('m1', 'five', 'assistant', 1, 1767484800000, '{"content":[
    {"type":"tool","id":"p1","name":"write","state":{"status":"completed","input":{"path":"src/e.js","content":"debug(8)"}}}]}'),
  ('m2', 'six', 'assistant', 1, 1767484800000, '{"content":[
    {"type":"tool","id":"p2","name":"write","state":{"status":"completed","input":{"path":"src/e.js","content":"debug(9)"}}}]}');
EOF

cd "$project"

expect() {
  local want=$1 got
  shift
  got=$("$replay" --tsv "$@" | tail -n +2 | tr '\t' ' ')
  if [ "$got" != "$want" ]; then
    echo "playbook-replay $*: want '$want', got '$got'" >&2
    exit 1
  fi
}

expect "no-debug quiet-code hint 5 2 1 1" --harness claude
expect "no-debug quiet-code hint 2 1 1 1" --harness codex
expect "no-debug quiet-code hint 1 1 1 0" --harness opencode
expect "no-debug quiet-code hint 7 3 3 2"
expect "no-debug quiet-code hint 1 1 1 0" --since 2026-01-04
