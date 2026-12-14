usage() {
  cat >&2 <<'EOF'
Usage: playbook-rules COMMAND

  status [--tsv]       each playbook rule for this project's languages: on, off, or taken,
                       and how each taken copy compares with the locked playbook
  init LANGUAGE ...    name the languages whose baseline a new project takes, in
                       checks/playbook.yml; once that file exists it does nothing
  add [LANGUAGE ...]   take the baseline for more languages; with none, every language
                       in this project that the playbook has rules for
  off ID REASON ...    switch a playbook rule off here, saying why
  on ID                switch a playbook rule back on
  take ID              copy a playbook rule and its tests into checks/rules to change it;
                       the copy runs instead of the playbook's
  diff ID              the playbook's version of a taken rule against this project's
  keep ID              record that a taken copy is reconciled with the playbook's
  drop ID              delete a taken copy and its tests, so the playbook's runs again
  migrate              move a project that carries copies of the playbook's rules onto
                       checks/playbook.yml, keeping only the copies it changed
EOF
  exit 2
}

if ! root=$(git rev-parse --show-toplevel 2>/dev/null); then
  if [ "${1:-}" = init ]; then
    echo "playbook-rules: not in a Git repository, so no baseline was named." >&2
    exit 0
  fi
  echo "playbook-rules: run it inside the project's Git repository." >&2
  exit 2
fi
cd "$root"
exec 9>"$(git rev-parse --git-path playbook-rules.lock)"
flock 9

local_rules=checks/rules
local_tests=checks/tests
legacy_config=checks/sgconfig.yml

if [ "${1:-}" = init ] && { [ -f "$baseline_declaration" ] || [ -f "$legacy_config" ]; }; then
  exit 0
fi

declare -A upstream
declare -A upstream_languages
declare -A here
while read -r file; do
  [ -n "$file" ] || continue
  upstream[$(rule_id "$file")]=$file
  upstream_languages[$(rule_language "$file")]=1
done < <(rule_files "$PLAYBOOK_RULES")
while read -r file; do
  [ -n "$file" ] && here[$(rule_id "$file")]=$file
done < <(local_rule_files)

declare -a languages=()
declare -A off=()
declare -A off_hash=()
mapfile -t languages < <(declared_languages)
while IFS= read -r line; do
  [ -n "$line" ] || continue
  id=${line%%$'\t'*}
  rest=${line#*$'\t'}
  hash=${rest##*$'\t'}
  reason=${rest%$'\t'*}
  if [ -n "$id" ]; then
    off[$id]=$reason
    [ -n "$hash" ] && off_hash[$id]=$hash
  fi
done < <(declared_off)

need_upstream() {
  if [ -z "${upstream[$1]:-}" ]; then
    echo "playbook-rules: the locked playbook has no rule $1." >&2
    exit 1
  fi
}

need_here() {
  if [ -z "${here[$1]:-}" ]; then
    echo "playbook-rules: this project carries no copy of $1." >&2
    exit 1
  fi
}

need_taken() {
  need_here "$1"
  if [ -z "$(rule_meta "${here[$1]}" playbook)" ]; then
    echo "playbook-rules: ${here[$1]} has no metadata.playbook, so it is this project's own rule, not a copy of the playbook's." >&2
    exit 1
  fi
}

need_declaration() {
  if [ ! -f "$baseline_declaration" ] && [ -f "$legacy_config" ]; then
    echo "playbook-rules: this project still runs checks/sgconfig.yml without naming its baseline; run playbook-rules migrate first, so it names its baseline in $baseline_declaration." >&2
    exit 1
  fi
}

declared() {
  local language
  for language in "${languages[@]}"; do
    [ "$language" = "$1" ] && return 0
  done
  return 1
}

upstream_test() {
  rule_test_path "$PLAYBOOK_RULES" "$PLAYBOOK_TESTS" "${upstream[$1]}"
}

local_test() {
  local found
  found=$(rule_test_of "$local_tests" "$1")
  if [ -n "$found" ]; then
    echo "$found"
  else
    rule_test_path "$local_rules" "$local_tests" "${here[$1]}"
  fi
}

copy_in() {
  local id=$1 target=$2 test_target=$3 source_test
  source_test=$(upstream_test "$id")
  mkdir -p "$(dirname "$target")"
  cp "${upstream[$id]}" "$target"
  chmod u+w "$target"
  rule_stamp "$target" "$(rule_hash "${upstream[$id]}")" "$(file_hash "$source_test")"
  if [ -f "$source_test" ]; then
    mkdir -p "$(dirname "$test_target")"
    cp "$source_test" "$test_target"
    chmod u+w "$test_target"
  else
    rm -f "$test_target"
  fi
}

remove_copy() {
  local id=$1 test_file
  test_file=$(local_test "$id")
  rm -f "${here[$id]}" "$test_file"
  find checks -depth -type d -empty -delete 2>/dev/null || true
}

state_of() {
  local id=$1 file recorded recorded_tests changed=no local_changed=no
  file=${here[$id]:-}
  if [ -z "$file" ]; then
    echo missing
    return
  fi
  recorded=$(rule_meta "$file" playbook)
  if [ -z "$recorded" ]; then
    echo own
    return
  fi
  if [ -z "${upstream[$id]:-}" ]; then
    echo retired
    return
  fi
  if [ "$recorded" != "$(rule_hash "${upstream[$id]}")" ]; then
    changed=yes
  fi
  recorded_tests=$(rule_meta "$file" playbook-tests)
  if [ -n "$recorded_tests" ]; then
    [ "$recorded_tests" = "$(file_hash "$(upstream_test "$id")")" ] || changed=yes
    [ "$recorded_tests" = "$(file_hash "$(local_test "$id")")" ] || local_changed=yes
  elif [ "$(file_hash "$(local_test "$id")")" != "$(file_hash "$(upstream_test "$id")")" ]; then
    changed=yes
    local_changed=yes
  fi
  if [ "$(rule_hash "$file")" != "$recorded" ]; then
    local_changed=yes
  fi
  if [ -n "$(rule_meta "$file" disabled)" ]; then
    if [ "$changed" = yes ]; then echo disabled-behind; else echo disabled; fi
  elif [ "$local_changed" = yes ]; then
    if [ "$changed" = yes ]; then echo diverged; else echo modified; fi
  elif [ "$changed" = yes ]; then
    echo behind
  else
    echo same
  fi
}

describe() {
  case "$1" in
    on) echo "runs from the locked playbook" ;;
    off) echo "off here: ${off[$2]}" ;;
    off-behind) echo "off here, and the playbook changed it since; review the reason against the new rule, then playbook-rules off $2 <reason> records it against this baseline, or playbook-rules on $2 turns it on" ;;
    off-untaken) echo "off here, but this project does not take its language; playbook-rules add $(rule_language "${upstream[$2]}") takes it first, or playbook-rules on $2 removes the line" ;;
    off-with-copy) echo "off here, and this project also carries its own copy in ${here[$2]}; keep one choice: playbook-rules on $2 runs the copy, or delete the copy" ;;
    off-retired) echo "off here, and the locked playbook no longer has it; playbook-rules on $2 removes the line" ;;
    same) echo "taken, and still matches the playbook; playbook-rules drop $2 runs the playbook's again" ;;
    modified) echo "taken and changed here; offer it home if it would help every project" ;;
    behind) echo "taken, and the playbook changed it since; take it again, keep this copy, or drop it" ;;
    diverged) echo "changed here and in the playbook; merge, then keep" ;;
    disabled) echo "off here: $(rule_meta "${here[$2]}" disabled)" ;;
    disabled-behind) echo "off here, and the playbook changed it; review the reason, then keep" ;;
    retired) echo "the playbook retired it; delete it with its tests, or remove metadata.playbook to keep it as this project's own" ;;
    own) echo "this project's own rule" ;;
    missing) echo "a playbook rule for a language here that this project does not take; playbook-rules add $(rule_language "${upstream[$2]}") takes it" ;;
  esac
}

status() {
  local tsv=$1 id language project state
  project=" $(project_languages | tr '\n' ' ') "
  {
    for id in "${!here[@]}"; do
      if [ -n "${off[$id]+set}" ]; then
        if [ -z "${upstream[$id]:-}" ]; then
          state=$(state_of "$id")
          printf '%s\t%s\t%s\t%s\n' "$state" "$id" "${here[$id]}" "$(describe "$state" "$id")"
          continue
        fi
        state="off-with-copy"
        printf '%s\t%s\t%s\t%s\n' "$state" "$id" "${here[$id]}" "$(describe "$state" "$id")"
        continue
      fi
      state=$(state_of "$id")
      printf '%s\t%s\t%s\t%s\n' "$state" "$id" "${here[$id]}" "$(describe "$state" "$id")"
    done
    for id in "${!upstream[@]}"; do
      [ -z "${here[$id]:-}" ] || continue
      language=$(rule_language "${upstream[$id]}")
      if [ -f "$baseline_declaration" ] && declared "$language"; then
        if [ -n "${off[$id]+set}" ]; then
          current_hash=$(rule_hash "${upstream[$id]}")
          recorded_hash=${off_hash[$id]:-}
          if [ "$recorded_hash" = "$current_hash" ]; then state=off; else state="off-behind"; fi
        else state=on; fi
      elif [ -n "${off[$id]+set}" ]; then
        state="off-untaken"
      elif [[ "$project" == *" $language "* ]]; then
        state=missing
      else
        continue
      fi
      printf '%s\t%s\t%s\t%s\n' "$state" "$id" "-" "$(describe "$state" "$id")"
    done
    for id in "${!off[@]}"; do
      [ -z "${upstream[$id]:-}" ] || continue
      printf 'off-retired\t%s\t%s\t%s\n' "$id" "$baseline_declaration" "$(describe off-retired "$id")"
    done
  } | sort -t "$(printf '\t')" -k2,2 | if [ "$tsv" = true ]; then cat; else column -t -s "$(printf '\t')"; fi
}

show_diff() {
  local id=$1 test_here upstream_side
  need_upstream "$id"
  need_here "$id"
  diff -u --label "playbook/${upstream[$id]#"$PLAYBOOK_RULES"/}" --label "${here[$id]}" "${upstream[$id]}" "${here[$id]}" || true
  test_here=$(local_test "$id")
  upstream_side=$(upstream_test "$id")
  [ -f "$upstream_side" ] || upstream_side=/dev/null
  [ -f "$test_here" ] || test_here=/dev/null
  if [ "$upstream_side" != /dev/null ] || [ "$test_here" != /dev/null ]; then
    diff -u --label "playbook tests" --label "$test_here" "$upstream_side" "$test_here" || true
  fi
}

add_languages() {
  local language added=() unknown=0
  for language in "$@"; do
    language=$(tr '[:upper:]' '[:lower:]' <<<"$language")
    if [ -z "${upstream_languages[$language]:-}" ]; then
      echo "playbook-rules: the locked playbook has no rules for $language; write this project's own in checks/rules." >&2
      unknown=1
      continue
    fi
    declared "$language" && continue
    languages+=("$language")
    added+=("$language")
  done
  if [ "${#added[@]}" -eq 0 ]; then
    [ "$unknown" -eq 0 ] || return 1
    return 0
  fi
  write_declaration languages off off_hash
  echo "$baseline_declaration takes the playbook's rules for ${added[*]}"
  [ "$unknown" -eq 0 ]
}

switch_off() {
  local id=$1 language
  shift
  need_upstream "$id"
  if [ -n "${here[$id]:-}" ]; then
    echo "playbook-rules: this project carries its own copy of $id in ${here[$id]}; set severity: off with a metadata.disabled reason there, or delete the copy; playbook-rules drop deletes only a taken copy of the playbook's rule." >&2
    exit 1
  fi
  language=$(rule_language "${upstream[$id]}")
  if ! declared "$language"; then
    echo "playbook-rules: $id is a $language rule, but $baseline_declaration does not take $language, so switching it off changes nothing; playbook-rules add $language takes it first." >&2
    exit 1
  fi
  if [ "$#" -eq 0 ] || [ -z "${*//[[:space:]]/}" ]; then
    echo "playbook-rules: say why $id is off here, so the next agent and the playbook can read the choice." >&2
    exit 2
  fi
  if [[ "$*" == *$'\n'* || "$*" == *$'\t'* ]]; then
    echo "playbook-rules: say why $id is off here on one line without tabs, so every off entry keeps its own line in $baseline_declaration and status --tsv keeps one column per field." >&2
    exit 2
  fi
  off[$id]="$*"
  off_hash[$id]=$(rule_hash "${upstream[$id]}")
  write_declaration languages off off_hash
  echo "switched $id off in $baseline_declaration"
}

switch_on() {
  local id=$1
  if [ -z "${off[$id]+set}" ]; then
    echo "playbook-rules: $id is not switched off in $baseline_declaration." >&2
    exit 1
  fi
  unset 'off[$id]'
  unset 'off_hash[$id]'
  write_declaration languages off off_hash
  echo "switched $id back on"
}

take() {
  local id=$1 target
  need_upstream "$id"
  if [ -n "${off[$id]+set}" ]; then
    echo "playbook-rules: $id is switched off here; playbook-rules on $id first, so the copy does not contradict that choice." >&2
    exit 1
  fi
  if [ -n "${here[$id]:-}" ]; then
    need_taken "$id"
    copy_in "$id" "${here[$id]}" "$(local_test "$id")"
    echo "took the playbook's $id into ${here[$id]} again"
    return
  fi
  target="$local_rules/${upstream[$id]#"$PLAYBOOK_RULES"/}"
  copy_in "$id" "$target" "$(rule_test_path "$local_rules" "$local_tests" "$target")"
  echo "took $id into $target; it runs instead of the playbook's"
}

keep() {
  local id=$1 hash
  need_upstream "$id"
  need_taken "$id"
  hash=$(rule_hash "${upstream[$id]}")
  rule_stamp "${here[$id]}" "$hash" "$(file_hash "$(upstream_test "$id")")"
  echo "recorded ${here[$id]} as reconciled with the playbook's $id ($hash)"
}

drop() {
  local id=$1
  need_taken "$id"
  if [ -n "${off[$id]+set}" ]; then
    echo "playbook-rules: $id is switched off here; playbook-rules on $id first, so dropping the copy does not leave a silent off line." >&2
    exit 1
  fi
  remove_copy "$id"
  echo "dropped this project's copy of $id"
}

migrate() {
  local id state language removed=0 kept=0
  local -A carried=()
  if [ -f "$baseline_declaration" ]; then
    echo "playbook-rules: $baseline_declaration already names this project's baseline." >&2
    exit 0
  fi
  for id in "${!here[@]}"; do
    [ -n "$(rule_meta "${here[$id]}" playbook)" ] || continue
    carried[$id]=1
    if [ -n "${upstream[$id]:-}" ]; then
      language=$(rule_language "${upstream[$id]}")
      declared "$language" || languages+=("$language")
    fi
  done
  for id in $(printf '%s\n' "${!carried[@]}" | sort); do
    state=$(state_of "$id")
    case "$state" in
      same | behind)
        remove_copy "$id"
        removed=$((removed + 1))
        ;;
      disabled | disabled-behind)
        off[$id]=$(rule_meta "${here[$id]}" disabled)
        off_hash[$id]=$(rule_meta "${here[$id]}" playbook)
        remove_copy "$id"
        removed=$((removed + 1))
        ;;
      retired)
        echo "kept ${here[$id]}: the playbook retired it; delete it with its tests, or remove metadata.playbook to keep it as this project's own"
        kept=$((kept + 1))
        ;;
      *)
        echo "kept ${here[$id]}: it changed here, so it stays this project's copy"
        kept=$((kept + 1))
        ;;
    esac
  done
  for id in $(printf '%s\n' "${!upstream[@]}" | sort); do
    [ -z "${here[$id]:-}" ] || continue
    declared "$(rule_language "${upstream[$id]}")" || continue
    off[$id]="not carried when this project moved off copies of the playbook's rules"
    off_hash[$id]=$(rule_hash "${upstream[$id]}")
    echo "switched $id off, because this project did not carry it; playbook-rules on $id turns it on"
  done
  write_declaration languages off off_hash
  if [ -f "$legacy_config" ] && [ -z "$(local_rule_files)" ] &&
    [ "$(cat "$legacy_config")" = "$(printf 'ruleDirs:\n  - rules\ntestConfigs:\n  - testDir: tests')" ]; then
    rm "$legacy_config"
  fi
  find checks -depth -type d -empty -delete 2>/dev/null || true
  echo "removed $removed copied rule(s), kept $kept changed copy(ies); $baseline_declaration now names the baseline"
}

[ "$#" -ge 1 ] || usage
command=$1
shift
case "$command" in
  status)
    tsv=false
    if [ "${1:-}" = --tsv ]; then
      tsv=true
    fi
    status "$tsv"
    ;;
  diff)
    [ "$#" -eq 1 ] || usage
    show_diff "$1"
    ;;
  init)
    [ "$#" -ge 1 ] || usage
    add_languages "$@"
    ;;
  add)
    need_declaration
    if [ "$#" -eq 0 ]; then
      mapfile -t wanted < <(project_languages | while read -r language; do
        [ -n "${upstream_languages[$language]:-}" ] && echo "$language"
      done) || true
      set -- "${wanted[@]}"
    fi
    add_languages "$@"
    ;;
  off)
    [ "$#" -ge 2 ] || usage
    need_declaration
    switch_off "$@"
    ;;
  on)
    [ "$#" -eq 1 ] || usage
    switch_on "$1"
    ;;
  take)
    [ "$#" -eq 1 ] || usage
    take "$1"
    ;;
  keep)
    [ "$#" -eq 1 ] || usage
    keep "$1"
    ;;
  drop)
    [ "$#" -eq 1 ] || usage
    drop "$1"
    ;;
  migrate)
    [ "$#" -eq 0 ] || usage
    migrate
    ;;
  *) usage ;;
esac
