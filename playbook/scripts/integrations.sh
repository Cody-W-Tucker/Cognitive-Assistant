usage() {
  echo "Usage: playbook-integrations [list | json | check | run]" >&2
  exit 2
}

command=${1:-list}
[ "$#" -le 1 ] || usage

shopt -s nullglob
files=("$PLAYBOOK_INTEGRATIONS"/*.json)

all() {
  if [ "${#files[@]}" -eq 0 ]; then
    echo '[]'
  else
    for file in "${files[@]}"; do
      jq empty "$file" >/dev/null 2>&1 || { echo "integrations/$(basename "$file") is not valid JSON" >&2; return 1; }
    done
    jq -s 'sort_by(.id)' "${files[@]}"
  fi
}

case "$command" in
  json)
    all
    ;;
  list)
    all | jq -r '
      ["id", "status", "package", "reviewed"],
      (.[] | [.id, .status, .package, .reviewed])
      | @tsv' | column -t -s "$(printf '\t')"
    ;;
  check)
    status=0
    for file in "${files[@]}"; do
      name=$(basename "$file" .json)
      if ! jq empty "$file" >/dev/null 2>&1; then
        printf 'integrations/%s.json is not valid JSON\n' "$name"
        status=1
        continue
      fi
      problems=$(jq -r --arg name "$name" '
        def needStr(k): if (has(k) and ((.[k] | type) == "string") and (.[k] | length > 0)) then empty else "needs \(k) as a non-empty string" end;
        needStr("id"), needStr("status"), needStr("serves"), needStr("holds"), needStr("offer"),
        needStr("package"), needStr("program"), needStr("setup"), needStr("settle_when"), needStr("retire_when"),
        needStr("origin"), needStr("reviewed"),
        (if (has("skill") and (((.skill | type) != "string") or ((.skill | length) == 0))) then "has a skill that is not a non-empty string" else empty end),
        (if (has("ready") and (((.ready | type) != "string") or ((.ready | length) == 0))) then "has a ready that is not a non-empty string" else empty end),
        (if .id != $name then "has id \(.id) but the file is \($name).json" else empty end),
        (if (.status | IN("trial", "settled", "retired")) then empty
         else "has status \(.status); use trial, settled or retired" end),
        (if ((.applies | type) == "object" and ((.applies.file | type) == "string") and ((.applies.file | length) > 0)
            and ((.applies.jq | type) == "string") and ((.applies.jq | length) > 0))
         then empty else "needs applies.file and applies.jq, the file whose contents decide whether a project is offered it" end),
        (if (((.check // []) | type) == "array" and ((.check // []) | all(.[]?; ((type == "string") and (length > 0))))
            and (((.usage // []) | type) == "array") and ((.usage // []) | all(.[]?; ((type == "string") and (length > 0)))))
         then empty
         else "lists check and usage as arrays of arguments to its program" end),
        (if has("check") and ((.ready // "") == "") then "has a check but no ready path saying when to run it" else empty end)
      ' "$file")
      if expr=$(jq -r '.applies.jq // empty' "$file") && [ -n "$expr" ] && ! jq "$expr" <<<'{}' >/dev/null 2>&1; then
        problems+=$'\n'"has an applies.jq that jq cannot run"
      fi
      while IFS= read -r problem; do
        [ -n "$problem" ] || continue
        printf 'integrations/%s.json %s\n' "$name" "$problem"
        status=1
      done <<<"$problems"
    done
    exit "$status"
    ;;
  run)
    status=0
    while IFS= read -r file; do
      ready=$(integration_field "$file" ready)
      [ -n "$ready" ] && [ -e "$ready" ] || continue
      mapfile -t args < <(integration_args "$file" check)
      [ "${#args[@]}" -gt 0 ] || continue
      id=$(integration_field "$file" id)
      program=$(integration_field "$file" program)
      if ! command -v "$program" >/dev/null 2>&1; then
        printf "The %s integration's program %s was not found; add its package to the dev shell.\n" "$id" "$program"
        status=1
        continue
      fi
      if ! report=$("$program" "${args[@]}" 2>&1); then
        printf "The %s integration's %s %s found problems in %s; fix each one with its skill:\n%s\n" "$id" "$program" "${args[*]}" "$ready" "$report"
        status=1
      fi
    done < <(integration_files)
    exit "$status"
    ;;
  *) usage ;;
esac
