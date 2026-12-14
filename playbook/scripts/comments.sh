usage() {
  echo "Usage: playbook-comments inventory [PATH ...] | show LEDGER | verify LEDGER" >&2
  exit 2
}

outcomes='["deleted", "code", "mechanism", "decision", "fixed", "recorded"]'

[ "$#" -ge 1 ] || usage
command=$1
shift

case "$command" in
  inventory)
    if [ "$#" -eq 0 ]; then
      set -- .
    fi
    { ast-grep scan --config "$(playbook_sgconfig)" --json=stream "$@" 2>/dev/null || true; } |
      jq -s '
        sort_by(.file, .range.start.line)
        | to_entries
        | map({
            id: "c\(.key + 1)",
            file: .value.file,
            line: (.value.range.start.line + 1),
            text: .value.text,
            outcome: null,
            where: null,
            kept: null
          })'
    ;;
  show)
    [ "$#" -eq 1 ] || usage
    jq -r '
      ["id", "where in code", "outcome", "where it went", "comment"],
      (.[] | [.id, "\(.file):\(.line)", (.outcome // "-"), (.where // "-"), (.text | split("\n")[0])])
      | @tsv' "$1" | column -t -s "$(printf '\t')"
    jq -r '
      [.[] | select((.kept // "") != "")]
      | if length == 0 then empty else
          "\nWhat was kept:",
          (.[] | "\n\(.id) \(.outcome) -> \(.where)",
            (.text | split("\n") | map("  comment | \(.)") | join("\n")),
            (.kept | split("\n") | map("  kept    | \(.)") | join("\n")))
        end' "$1"
    ;;
  verify)
    [ "$#" -eq 1 ] || usage
    root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
    problems=$(jq -r --argjson outcomes "$outcomes" '
      .[]
      | if .outcome == null then "\(.id) \(.file):\(.line) has no outcome; every comment is accounted for"
        elif (.outcome | IN($outcomes[])) | not then "\(.id) has outcome \(.outcome); use one of \($outcomes | join(", "))"
        elif (.outcome | IN("mechanism", "decision", "recorded")) and ((.where // "") == "") then "\(.id) is \(.outcome) but says nowhere where it went, so a reviewer cannot follow it"
        elif (.outcome | IN("mechanism", "decision", "recorded")) and ((.kept // "") == "") then "\(.id) is \(.outcome) but kept is empty; put the words as they now read at \(.where), so a reviewer sees what was kept without opening it"
        else empty end' "$1")
    while IFS=$'\t' read -r id where; do
      [ -n "$id" ] || continue
      if [[ "$where" =~ ^[a-z][a-z0-9+.-]*:// ]] || [[ "$where" =~ ^[a-z][a-z0-9-]*:\ [^[:space:]] ]]; then
        continue
      fi
      path=${where%%#*}
      path=${path%:[0-9]*}
      if [ -z "$path" ] || [ ! -e "$root/$path" ]; then
        problems+="${problems:+$'\n'}$id says it went to $where, which is no file in the project; use a path from the project root (with :LINE or #heading if needed), a URL, or STORE: REFERENCE for a place outside the files, such as memory: <entry id> or issue: <owner/repo#number>"
      fi
    done < <(jq -r '.[] | select((.outcome | IN("mechanism", "decision", "recorded")) and ((.where // "") != "")) | [.id, .where] | @tsv' "$1")
    if [ -n "$problems" ]; then
      printf '%s\n' "$problems" >&2
      exit 1
    fi
    jq -r 'group_by(.outcome) | map("\(.[0].outcome): \(length)") | join(", ")' "$1"
    ;;
  *) usage ;;
esac
