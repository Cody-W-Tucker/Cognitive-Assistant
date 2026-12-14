usage() {
  echo "Usage: playbook-lessons [list | json | window | check] [--dir LESSONS_DIR]" >&2
  exit 2
}

command=list
dir=$PLAYBOOK_LESSONS
while [ "$#" -gt 0 ]; do
  case "$1" in
    list | json | window | check) command=$1 ;;
    --dir)
      [ "$#" -ge 2 ] || usage
      dir=$2
      shift
      ;;
    *) usage ;;
  esac
  shift
done

shopt -s nullglob
files=("$dir"/*.json)

all() {
  if [ "${#files[@]}" -eq 0 ]; then
    echo '[]'
  else
    jq -s 'sort_by(.id)' "${files[@]}"
  fi
}

case "$command" in
  json)
    all
    ;;
  list)
    all | jq -r '
      ["id", "status", "form", "signals", "reviewed"],
      (.[] | [.id, .status, .form, (.signals | tostring), .reviewed])
      | @tsv' | column -t -s "$(printf '\t')"
    ;;
  window)
    all | jq -r 'map(.reviewed) | max // "never"'
    ;;
  check)
    status=0
    for file in "${files[@]}"; do
      name=$(basename "$file" .json)
      problems=$(jq -r --arg name "$name" '
        def need(k): if (has(k) and (.[k] | tostring | length > 0)) then empty else "is missing \(k)" end;
        need("id"), need("status"), need("form"), need("when"), need("notice"), need("do"),
        need("origin"), need("retire_when"), need("signals"), need("reviewed"),
        (if .id != $name then "has id \(.id) but the file is \($name).json" else empty end),
        (if (.status | IN("new", "prose", "proven", "extracted", "retired")) then empty
         else "has status \(.status); use new, prose, proven, extracted or retired" end),
        (if (.form | IN("agent-instruction", "skill", "check")) then empty
         else "has form \(.form); a lesson is prose in an agent-instruction file or a skill until it becomes a check" end),
        (if (.status == "extracted" and ((.mechanism // []) | length == 0))
         then "is extracted but lists no mechanism, so nobody can find what carries it" else empty end)
      ' "$file")
      if [ -n "$problems" ]; then
        while read -r problem; do
          echo "lessons/$name.json $problem" >&2
        done <<<"$problems"
        status=1
      fi
      while read -r path; do
        if [ -n "$path" ] && [ ! -e "$dir/../$path" ]; then
          echo "lessons/$name.json lists mechanism $path, which does not exist" >&2
          status=1
        fi
      done < <(jq -r '.mechanism // [] | .[]' "$file")
    done
    exit "$status"
    ;;
esac
