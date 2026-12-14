rule_files() {
  if [ -d "$1" ]; then
    find "$1" -type f \( -name '*.yml' -o -name '*.yaml' \) | sort
  fi
}

sgconfig_rule_dirs() {
  awk '
    function emit(dir) {
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", dir)
      gsub(/^["'\'']|["'\'']$/, "", dir)
      if (dir != "") print dir
    }
    /^ruleDirs:[[:space:]]*\[/ {
      line = $0
      sub(/^ruleDirs:[[:space:]]*\[/, "", line)
      sub(/\].*$/, "", line)
      count = split(line, dirs, ",")
      for (i = 1; i <= count; i++) emit(dirs[i])
      exit
    }
    /^ruleDirs:/ {inside = 1; next}
    inside && /^[^[:space:]-]/ {exit}
    inside && /^[[:space:]]*-/ {sub(/^[[:space:]]*-/, ""); emit($0)}' "$1"
}

baseline_declaration=checks/playbook.yml

declared_languages() {
  [ -f "$baseline_declaration" ] || return 0
  awk '
    function emit(item) {
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", item)
      gsub(/^["'\'']|["'\'']$/, "", item)
      if (item != "") print tolower(item)
    }
    /^languages:[[:space:]]*\[/ {
      line = $0
      sub(/^languages:[[:space:]]*\[/, "", line)
      sub(/\].*$/, "", line)
      count = split(line, items, ",")
      for (i = 1; i <= count; i++) emit(items[i])
      exit
    }
    /^languages:/ {inside = 1; next}
    inside && /^[^[:space:]-]/ {exit}
    inside && /^[[:space:]]*-/ {sub(/^[[:space:]]*-/, ""); emit($0)}' "$baseline_declaration" | sort -u
}

declared_off() {
  [ -f "$baseline_declaration" ] || return 0
  awk '
    function unquote(value) {
      if (value ~ /^".*"$/) {
        value = substr(value, 2, length(value) - 2)
        gsub(/\\"/, "\"", value)
        gsub(/\\\\/, "\\", value)
      } else if (value ~ /^'\''.*'\''$/) {
        value = substr(value, 2, length(value) - 2)
      }
      return value
    }
    function flush() {
      if (pending != "") {
        print pending "\t" reason "\t" hash
        pending = ""
      }
    }
    /^off:/ {inside = 1; next}
    inside && /^[^[:space:]]/ {flush(); exit}
    inside && /^[[:space:]]/ {
      match($0, /^ */)
      indent = RLENGTH
      line = substr($0, indent + 1)
      if (pending == "" || indent <= pending_indent) {
        flush()
        id = line
        sub(/[[:space:]]*:.*$/, "", id)
        value = line
        if (value ~ /:/) sub(/^[^:]*:[[:space:]]*/, "", value); else value = ""
        sub(/[[:space:]]+$/, "", value)
        if (value == "") {
          pending = id
          pending_indent = indent
          reason = ""
          hash = ""
        } else {
          print id "\t" unquote(value) "\t"
        }
      } else {
        key = line
        sub(/:.*$/, "", key)
        value = line
        sub(/^[^:]*:[[:space:]]*/, "", value)
        sub(/[[:space:]]+$/, "", value)
        if (key == "reason") reason = unquote(value)
        else if (key == "playbook") hash = value
      }
      next
    }
    END {flush()}' "$baseline_declaration"
}

write_declaration() {
  local -n languages_ref=$1 off_ref=$2 off_hash_ref=$3
  local language id reason hash
  mkdir -p "$(dirname "$baseline_declaration")"
  {
    echo 'languages:'
    for language in $(printf '%s\n' "${languages_ref[@]}" | sort -u); do
      echo "  - $language"
    done
    if [ "${#off_ref[@]}" -gt 0 ]; then
      echo 'off:'
      for id in $(printf '%s\n' "${!off_ref[@]}" | sort); do
        reason=${off_ref[$id]//\\/\\\\}
        reason=${reason//\"/\\\"}
        hash=${off_hash_ref[$id]:-}
        if [ -n "$hash" ]; then
          printf '  %s:\n    reason: "%s"\n    playbook: %s\n' "$id" "$reason" "$hash"
        else
          printf '  %s: "%s"\n' "$id" "$reason"
        fi
      done
    fi
  } >"$baseline_declaration"
}

local_rule_dirs() {
  local dir
  if [ -f checks/sgconfig.yml ]; then
    sgconfig_rule_dirs checks/sgconfig.yml | while read -r dir; do
      case "$dir" in
        /*) echo "$dir" ;;
        *) echo "checks/$dir" ;;
      esac
    done
  elif [ -d checks/rules ]; then
    echo checks/rules
  fi
}

local_rule_files() {
  local dir
  local_rule_dirs | while read -r dir; do
    rule_files "$dir"
  done
}

baseline_rule_files() {
  local languages skipped file id
  [ -f "$baseline_declaration" ] || return 0
  languages=" $(declared_languages | tr '\n' ' ') "
  skipped=" $(
    declared_off | cut -f1
    local_rule_files | while read -r file; do rule_id "$file"; done
  ) "
  skipped=$(tr '\n' ' ' <<<"$skipped")
  rule_files "$PLAYBOOK_RULES" | while read -r file; do
    [[ "$languages" == *" $(rule_language "$file") "* ]] || continue
    id=$(rule_id "$file")
    [[ "$skipped" == *" $id "* ]] && continue
    echo "$file"
  done
}

active_rule_files() {
  if [ -f "$baseline_declaration" ]; then
    baseline_rule_files
    local_rule_files
  elif [ -f checks/sgconfig.yml ]; then
    local_rule_files
  else
    rule_files "$PLAYBOOK_RULES"
    rule_files checks/rules
  fi
}

rule_language() {
  awk '/^language:/ {print tolower($2); exit}' "$1"
}

rule_id() {
  awk '/^id:/ {print $2; exit}' "$1"
}

rule_severity() {
  awk '/^severity:/ {print $2; exit}' "$1"
}

rule_meta() {
  awk -v key="$2" '
    /^metadata:/ {inside = 1; next}
    inside && /^[^[:space:]]/ {inside = 0}
    inside && $1 == key ":" {
      sub(/^[[:space:]]*[^:]+:[[:space:]]*/, "")
      gsub(/^["'\'']|["'\'']$/, "")
      print
      exit
    }' "$1"
}

rule_body() {
  awk '
    /^metadata:/ {inside = 1; next}
    inside && /^[^[:space:]]/ {inside = 0}
    !inside' "$1"
}

rule_hash() {
  rule_body "$1" | sha256sum | cut -c1-16
}

file_hash() {
  if [ -f "$1" ]; then sha256sum "$1" | cut -c1-16; else echo absent; fi
}

lesson_of_rule() {
  local lesson id language
  lesson=$(rule_meta "$1" lesson)
  if [ -n "$lesson" ]; then
    echo "$lesson"
    return
  fi
  id=$(rule_id "$1")
  language=$(rule_language "$1")
  echo "${id%-"$language"}"
}

rule_test_path() {
  local rules=$1 tests=$2 file=$3 relative
  relative=${file#"$rules"/}
  echo "$tests/${relative%.*}-test.yml"
}

rule_test_of() {
  local tests=$1 id=$2
  if [ -d "$tests" ]; then
    grep -rlx --include='*.yml' --include='*.yaml' "id: $id" "$tests" | sort | head -n 1
  fi
}

rule_stamp() {
  local file=$1 hash=$2 test_hash=${3:-absent}
  awk -v hash="$hash" -v test_hash="$test_hash" '
    /^metadata:/ {inside = 1; print; print "  playbook: " hash; print "  playbook-tests: " test_hash; next}
    inside && /^[^[:space:]]/ {inside = 0}
    inside && ($1 == "playbook:" || $1 == "playbook-tests:") {next}
    {print}' "$file" >"$file.tmp"
  if ! grep -q '^metadata:' "$file"; then
    printf 'metadata:\n  playbook: %s\n  playbook-tests: %s\n' "$hash" "$test_hash" >>"$file.tmp"
  fi
  mv "$file.tmp" "$file"
}
