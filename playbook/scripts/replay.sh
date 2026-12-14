usage() {
  echo "Usage: playbook-replay [--since YYYY-MM-DD] [--harness claude|codex|opencode] [--tsv]" >&2
  exit 2
}

since=
harness=
tsv=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --since)
      [[ "${2:-}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || usage
      since=$2
      shift
      ;;
    --harness)
      case "${2:-}" in
        claude | codex | opencode) harness=$2 ;;
        *) usage ;;
      esac
      shift
      ;;
    --tsv) tsv=1 ;;
    *) usage ;;
  esac
  shift
done

if ! top=$(git rev-parse --show-toplevel 2>/dev/null); then
  echo "playbook-replay: run it inside the project's Git repository." >&2
  exit 2
fi
cd "$top"
common=$(git rev-parse --path-format=absolute --git-common-dir)
case "$common" in
  */.git) root=${common%/.git} ;;
  *) root=$top ;;
esac

work=$(mktemp -d -t playbook-replay.XXXXXX)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR=$work

mapfile -t checkouts < <({
  echo "$root"
  git worktree list --porcelain | sed -n 's/^worktree //p'
} | sort -u)

newer=()
if [ -n "$since" ]; then
  newer=(-newermt "$since")
fi

wanted() {
  [ -z "$harness" ] || [ "$harness" = "$1" ]
}

claude_program=$(
  cat <<'JQ'
      [inputs | fromjson? | objects] as $lines
      | (reduce ($lines[] | select(.type == "user") | .message.content | arrays | .[]
          | select(.type == "tool_result" and .is_error == true)) as $result
          ({}; .[$result.tool_use_id] = true)) as $failed
      | $lines[] | select(.type == "assistant") | . as $line
      | .message.content | arrays | .[]
      | select(.type == "tool_use" and ($failed[.id] | not))
      | {harness: "claude", session: "\($line.sessionId)/\($line.agentId // "")", cwd: $line.cwd,
         ts: $line.timestamp, id: .id, name: .name, input: .input}
JQ
)

claude_calls() {
  local projects checkout dir
  projects=${CLAUDE_CONFIG_DIR:-$HOME/.claude}/projects
  [ -d "$projects" ] || return 0
  for checkout in "${checkouts[@]}" "$root.worktrees"; do
    dir=${checkout//[^A-Za-z0-9]/-}
    find "$projects" -mindepth 1 -maxdepth 1 -type d \( -name "$dir" -o -name "$dir-*" \)
  done | sort -u | while read -r dir; do
    find "$dir" -type f -name '*.jsonl' "${newer[@]}" -print0
  done >"$work/claude.files"
  { xargs -0 -r grep -lZ '"tool_use"' <"$work/claude.files" || true; } |
    xargs -0 -r -n 1 jq -cRn "$claude_program"
}

codex_program=$(
  cat <<'JQ'
      def patch_text:
        if .type == "custom_tool_call" and .name == "apply_patch" then .input
        elif .type == "function_call" then
          (.arguments | strings | fromjson? | objects | (.command, .input, .patch)
            | if type == "array" then .[] else . end
            | strings | select(contains("*** Begin Patch")))
        else empty end;
      [inputs | fromjson? | objects] as $lines
      | (first($lines[] | select(.type == "session_meta") | .payload) // {}) as $meta
      | (reduce ($lines[] | .payload | objects
          | select((.type | strings | endswith("_call_output"))
              and (.output | tostring | test("verification failed|Exit code: [1-9]|exit_code\\D{1,4}[1-9]")))) as $result
          ({}; .[$result.call_id] = true)) as $failed
      | $lines[] | select(.type == "response_item") | . as $line | .payload
      | select($failed[.call_id // ""] | not) | . as $call
      | first(patch_text) as $patch
      | {harness: "codex", session: ($meta.id // input_filename), cwd: $meta.cwd,
         ts: $line.timestamp, id: $call.call_id, name: "apply_patch", input: {patchText: $patch}}
JQ
)

codex_calls() {
  local home dir dirs=()
  home=${CODEX_HOME:-$HOME/.codex}
  for dir in "$home/sessions" "$home/archived_sessions"; do
    if [ -d "$dir" ]; then dirs+=("$dir"); fi
  done
  [ "${#dirs[@]}" -gt 0 ] || return 0
  find "${dirs[@]}" -type f -name 'rollout-*.jsonl' "${newer[@]}" -print0 >"$work/codex.files"
  { xargs -0 -r grep -lZF '*** Begin Patch' <"$work/codex.files" || true; } |
    xargs -0 -r -n 1 jq -cRn "$codex_program"
}

sql_quote() {
  printf "'%s'" "${1//\'/\'\'}"
}

opencode_calls() {
  local db tables checkout prefix where tools query
  db=${XDG_DATA_HOME:-$HOME/.local/share}/opencode/opencode.db
  [ -f "$db" ] || return 0
  if ! tables=" $(sqlite3 -readonly "$db" "select name from sqlite_master where type = 'table'" | tr '\n' ' ')"; then
    echo "playbook-replay: skipped OpenCode, its database cannot be read." >&2
    return 0
  fi
  where=0
  for checkout in "${checkouts[@]}"; do
    prefix=$(sql_quote "$checkout/")
    where+=" or s.directory = $(sql_quote "$checkout") or substr(s.directory, 1, length($prefix)) = $prefix"
  done
  prefix=$(sql_quote "$root.worktrees/")
  where+=" or substr(s.directory, 1, length($prefix)) = $prefix"
  tools="('edit', 'write', 'patch', 'apply_patch', 'multiedit')"

  row() {
    echo "json_object('harness', 'opencode', 'session', s.id, 'cwd', s.directory,
      'ts', strftime('%Y-%m-%dT%H:%M:%fZ', $1 / 1000.0, 'unixepoch'),
      'id', json_extract($2, '\$.$3'), 'name', json_extract($2, '\$.$4'),
      'input', json_extract($2, '\$.state.input'))"
  }

  if [[ "$tables" == *" session_v2 "* && "$tables" == *" session_message "* ]]; then
    query="select $(row m.time_created c.value id name) as line, m.time_created as at, m.seq as seq, c.key as part
      from session_v2 s join session_message m on m.session_id = s.id, json_each(m.data, '\$.content') c
      where ($where) and m.type = 'assistant' and json_extract(c.value, '\$.type') = 'tool'
        and json_extract(c.value, '\$.name') in $tools
        and coalesce(json_extract(c.value, '\$.state.status'), '') != 'error'"
    if [[ "$tables" == *" session_part "* ]]; then
      query+=" union all select $(row p.time_created p.data id name), p.time_created, m.seq, p.ordinal
      from session_v2 s join session_part p on p.session_id = s.id join session_message m on m.id = p.message_id
      where ($where) and p.type = 'tool' and json_extract(p.data, '\$.name') in $tools
        and coalesce(json_extract(p.data, '\$.state.status'), '') != 'error'"
    fi
  elif [[ "$tables" == *" session "* && "$tables" == *" part "* ]]; then
    query="select $(row p.time_created p.data callID tool) as line, p.time_created as at, p.id as seq, 0 as part
      from session s join part p on p.session_id = s.id
      where ($where) and json_extract(p.data, '\$.type') = 'tool' and json_extract(p.data, '\$.tool') in $tools
        and coalesce(json_extract(p.data, '\$.state.status'), '') != 'error'"
  else
    echo "playbook-replay: skipped OpenCode, its database has a schema this version does not know." >&2
    return 0
  fi
  if ! sqlite3 -readonly "$db" "select line from ($query) order by at, seq, part" >"$work/opencode.calls"; then
    echo "playbook-replay: skipped OpenCode, its database has a schema this version does not know." >&2
    return 0
  fi
  cat "$work/opencode.calls"
}

: >"$work/calls"
for name in opencode claude codex; do
  if wanted "$name"; then
    "${name}_calls" >>"$work/calls"
  fi
done

printf '%s\n' "${checkouts[@]}" >"$work/checkouts"
git ls-files | cut -d / -f 1 | sort -u >"$work/tops"

jq -cn --arg root "$root" --arg since "$since" \
  --rawfile checkouts "$work/checkouts" --rawfile tops "$work/tops" '
  ($checkouts | split("\n") | map(select(. != "")) | sort_by(-length)) as $known
  | (reduce ($tops | split("\n")[]) as $top ({}; if $top == "" then . else .[$top] = true end)) as $tracked
  | def normal:
      reduce (split("/")[]) as $part ([];
        if $part == "" or $part == "." then . elif $part == ".." then .[:-1] else . + [$part] end)
      | "/" + join("/");
    def relative:
      . as $path
      | first($known[] | . as $checkout | select($path | startswith($checkout + "/")) | $path[($checkout | length) + 1:])
        // (select(startswith($root + ".worktrees/"))
          | .[($root | length) + 11:] | split("/") as $parts
          | (first(range(1; [4, ($parts | length)] | min) | select($tracked[$parts[.]])) // 1) as $depth
          | $parts[$depth:] | join("/") | select(. != ""))
        // null;
    def inside:
      . as $path
      | any($known[]; . as $checkout | $path == $checkout or ($path | startswith($checkout + "/")))
        or ($path | startswith($root + ".worktrees/"));
    def dedent:
      split("\n") as $lines
      | ([$lines[] | select(test("\\S")) | match("^[ \t]*").length] | min // 0) as $indent
      | $lines | map(.[$indent:]) | join("\n");
    def marked($mark):
      map(select(startswith($mark)) | .[1:]) | if length == 0 then "" else join("\n") + "\n" end;
    def sections:
      reduce (split("\n")[]) as $line ([];
        if ($line | test("^\\*\\*\\* (Add|Update|Delete) File: ")) then
          . + [($line | capture("^\\*\\*\\* (?<kind>\\w+) File: (?<path>.*)$")) + {lines: []}]
        elif ($line | startswith("*** ")) or length == 0 then .
        else .[-1].lines += [$line] end)
      | .[] | select(.kind != "Delete")
      | {path, op: (if .kind == "Add" then "write" else "edit" end),
         old: (.lines | marked("-") | dedent), new: (.lines | marked("+") | dedent)};
    def replaced:
      {op: "edit", old: ((.old_string // .oldString // "") | dedent), new: ((.new_string // .newString // "") | dedent)};
    def changes:
      (.name | ascii_downcase | split("__") | last) as $tool
      | .input | objects
      | (.file_path // .filePath // .path) as $path
      | if $tool == "patch" or $tool == "apply_patch" then (.patchText // .patch // .input) | strings | sections
        elif ($path | type) != "string" then empty
        elif $tool == "write" and (.content | type) == "string" then {path: $path, op: "write", old: "", new: .content}
        elif $tool == "edit" then {path: $path} + replaced
        elif $tool == "multiedit" then .edits[]? | {path: $path} + replaced
        else empty end;
    foreach inputs as $call ({seen: {}};
      .out = []
      | if ($call.cwd | type) != "string" or ($call.cwd | inside | not) then .
        elif $since != "" and (($call.ts // "")[:10] < $since) then .
        else
          reduce ([$call | changes] | to_entries[]) as $entry (.;
            ($entry.value) as $change
            | ($change.path | if startswith("/") then . else $call.cwd + "/" + . end | normal) as $file
            | "\($call.id // "\($call.session) \($call.ts)") \($entry.key)" as $key
            | ($file | relative) as $relative
            | if .seen[$key] or $relative == null then .
              else .seen[$key] = true
              | .out += [{harness: $call.harness, session: $call.session, file: $file, relative: $relative,
                  ts: ($call.ts // ""), op: $change.op, old: $change.old, new: $change.new}]
              end)
        end;
      .out[])' "$work/calls" |
  jq -cs 'sort_by(.ts) | to_entries[] | .value + {n: .key, ext: (.value.relative | split("/") | last | split(".") | if length > 1 then last else "" end)}' \
    >"$work/events"

: >"$work/rules"
declare -A scanned_language
while read -r file; do
  [ -n "$file" ] || continue
  severity=$(rule_severity "$file")
  [ "$severity" != off ] || continue
  language=$(rule_language "$file")
  mapped=$(language_for_extension "$language")
  language=${mapped:-$language}
  scanned_language[$language]=1
  printf '%s\t%s\t%s\t%s\n' "$(rule_id "$file")" "$(lesson_of_rule "$file")" "${severity:-hint}" "$language" >>"$work/rules"
done < <(active_rule_files)

: >"$work/extensions"
while read -r ext; do
  [[ "$ext" =~ ^[A-Za-z0-9]+$ ]] || continue
  language=$(language_for_extension "$ext")
  if [ -n "$language" ] && [ -n "${scanned_language[$language]:-}" ]; then
    printf '%s\t%s\n' "$ext" "$language" >>"$work/extensions"
  fi
done < <(jq -r '.ext' "$work/events" | sort -u)

jq -c --rawfile extensions "$work/extensions" '
  ($extensions | split("\n") | map(select(. != "") | split("\t") | {(.[0]): .[1]}) | add // {}) as $languages
  | select($languages[.ext]) | . + {language: $languages[.ext]}' "$work/events" >"$work/snippets"

mkdir "$work/tree"
sides=$(
  cat <<'JQ'
  (.relative | split("/")) as $parts
  | . as $event
  | ("old", "new") as $side
  | select($event[$side] != "")
  | ($parts[:-1] + ["@\($event.n)-\($side)"] | join("/")) as $dir
JQ
)
(
  cd "$work/tree"
  jq -j "$sides"' | $dir, "\u0000"' "$work/snippets" | xargs -0 -r mkdir -p --
  jq -j "$sides"' | "\($dir)/\($parts[-1])", "\u0000", ($event[$side] | gsub("\u0000"; "")), "\u0000"' "$work/snippets" |
    gawk 'BEGIN {RS = "\0"; ORS = ""} NR % 2 {path = $0; next} {print > path; close(path)}'
)

: >"$work/matches"
if [ -s "$work/snippets" ] && [ -s "$work/rules" ]; then
  config=$(playbook_sgconfig)
  status=0
  (cd "$work/tree" && ast-grep scan --config "$config" --json=stream \
    --no-ignore hidden --no-ignore dot --no-ignore exclude --no-ignore global --no-ignore parent --no-ignore vcs .) \
    >"$work/matches" 2>"$work/errors" || status=$?
  if [ "$status" -gt 1 ]; then
    cat "$work/errors" >&2
    echo "playbook-replay: ast-grep could not scan with $config." >&2
    exit "$status"
  fi
fi

jq -c '
  (.file | capture("(^|/)@(?<n>[0-9]+)-(?<side>old|new)/[^/]*$")) as $at
  | {key: "\($at.n) \($at.side)", rule: .ruleId, start: .range.byteOffset.start, end: .range.byteOffset.end}' \
  "$work/matches" >"$work/found"

jq -rn --rawfile rules "$work/rules" --slurpfile found "$work/found" --slurpfile snippets "$work/snippets" '
  (reduce ($found | unique[]) as $match ({}; .[$match.key][$match.rule] += 1)) as $count
  | ($snippets | group_by([.harness, .session, .file])) as $files
  | [ $files[]
      | sort_by(.n) as $events
      | ([$events[] | ($count["\(.n) old"], $count["\(.n) new"]) // {} | keys[]] | unique[]) as $rule
      | foreach $events[] as $event ({level: 0, open: 0};
          ($count["\($event.n) new"][$rule] // 0) as $new
          | (if $event.op == "edit" then $new - ($count["\($event.n) old"][$rule] // 0) else $new - .level end) as $delta
          | .wrote = ($delta > 0)
          | .corrected = ($delta < 0 and .open > 0)
          | .open = ([0, .open + $delta] | max)
          | .level = (if $event.op == "edit" then [0, .level + $delta] | max else $new end);
          select(.wrote or .corrected)
          | {rule: $rule, session: "\($event.harness) \($event.session)", wrote, corrected})
    ] as $results
  | ($results | group_by(.rule) | map({(.[0].rule): {
      snippets: map(select(.wrote)) | length,
      sessions: map(select(.wrote) | .session) | unique | length,
      corrections: map(select(.corrected)) | length}}) | add // {}) as $totals
  | (reduce ($snippets[] | select(.new != "")) as $event ({}; .[$event.language] += 1)) as $writes
  | $rules | split("\n") | map(select(. != "") | split("\t"))
  | INDEX(.[0]) | [.[]]
  | map(. as [$id, $lesson, $severity, $language]
      | ($totals[$id] // {snippets: 0, sessions: 0, corrections: 0}) as $total
      | [$id, $lesson, $severity, ($writes[$language] // 0), $total.snippets, $total.sessions, $total.corrections])
  | sort_by([-.[6], -.[4], .[0]])
  | (["rule", "lesson", "severity", "writes", "matched", "sessions", "corrected"], .[])
  | @tsv' >"$work/table"

jq -rs '
  "playbook-replay: \(map(select(.new != "")) | length) writes in \(map([.harness, .session]) | unique | length) sessions of this project"
  + (group_by(.harness) | map(", \(.[0].harness) \(map(select(.new != "")) | length)") | join(""))' \
  "$work/events" >&2

if [ "$tsv" -eq 1 ]; then
  cat "$work/table"
else
  column -t -s "$(printf '\t')" "$work/table"
fi
