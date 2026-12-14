usage() {
  cat <<'EOF'
Usage: playbook-harness turn [--hook=claude|antigravity|text] [DIR]
       playbook-harness lsp

Every coding agent harness calls this; the project decides what it checks.

turn  When an agent turn ends and the project's .nix files or flake.lock
      differ from the previous turn's recorded state, run the project's
      end-of-turn check with nix run .#turn-check and hand its report back
      to the agent. An unchanged Nix state is checked once, a turn that
      ends while a check still runs starts none, a check that takes longer than
      PLAYBOOK_TURN_TIMEOUT seconds (default 270) is stopped, and nothing
      runs inside a No Mistakes pipeline or in a project without a
      turn-check package.
      The check exits 1 with its report on stdout when the agent must act,
      and 0 otherwise; anything it prints on success reaches the person.

        --hook=claude       Answer as a Claude Code or Codex Stop hook.
        --hook=antigravity  Read an Antigravity Stop event on stdin and answer it.
        --hook=text         Print the report and exit 1 when the agent must act.

lsp   Start the ast-grep language server with the project's rules: the
      playbook baseline checks/playbook.yml names plus checks/rules when
      the project keeps checks/, its own sgconfig.yml otherwise, and no
      rules in any other project.
EOF
}

nix_manifest() {
  {
    git -C "$1" ls-files -- '*.nix' 'flake.lock'
    git -C "$1" ls-files --others --exclude-standard -- '*.nix' 'flake.lock'
  } | sort -u | while IFS= read -r file; do
      if [ -f "$1/$file" ]; then hash=$(sha256sum -- "$1/$file" | cut -d' ' -f1); else hash=missing; fi
      printf '%s\t%s\n' "$file" "$hash"
    done
}

quiet() {
  grep -vE '^(warning: Git tree .* is dirty|copying path |building |these [0-9]+ (derivations|paths) will be|this (derivation|path) will be|  /nix/store/|evaluating |unpacking |downloading )' || true
}

answer() {
  local format=$1 problem=$2 report=$3
  [[ $report == *[![:space:]]* ]] || return 0
  if [ "$problem" = 1 ]; then
    report="The project's end-of-turn check (nix run .#turn-check) found problems. Fix them, or explain why they are expected:"$'\n\n'"$report"
    case $format in
      claude) jq -n --arg reason "$report" '{decision: "block", reason: $reason}' ;;
      antigravity) jq -n --arg reason "$report" '{decision: "continue", reason: $reason}' ;;
      *)
        printf '%s\n' "$report"
        return 1
        ;;
    esac
    return 0
  fi
  case $format in
    claude) jq -n --arg message "$report" '{systemMessage: $message}' ;;
    antigravity) ;;
    *) printf '%s\n' "$report" ;;
  esac
}

turn() {
  local format=text dir=$PWD arg event root state manifest work status problem report limit lock
  [ -z "${NO_MISTAKES_GATE:-}" ] || return 0
  for arg; do
    case $arg in
      --hook=claude | --hook=antigravity | --hook=text) format=${arg#--hook=} ;;
      --hook=*)
        echo "playbook-harness: unknown hook format ${arg#--hook=}" >&2
        return 2
        ;;
      *) dir=$arg ;;
    esac
  done

  case $format in
    claude)
      event=$(cat || true)
      dir=$(jq -r --arg dir "$dir" '.cwd // $dir' <<<"$event" 2>/dev/null || printf '%s' "$dir")
      ;;
    antigravity)
      event=$(cat || true)
      [ "$(jq -r '.terminationReason // ""' <<<"$event" 2>/dev/null)" = model_stop ] || return 0
      dir=$(jq -r --arg dir "$dir" '.workspacePaths[0] // $dir' <<<"$event")
      ;;
  esac

  root=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null) || return 0
  [ -f "$root/flake.nix" ] || return 0
  state=${XDG_STATE_HOME:-$HOME/.local/state}/playbook/turn/$(printf '%s' "$root" | sha256sum | cut -c1-16)
  mkdir -p "$state"
  manifest=$(nix_manifest "$root")
  exec {lock}>"$state/lock"
  flock -n "$lock" || return 0
  if [ ! -f "$state/nix-manifest" ]; then
    printf '%s' "$manifest" >"$state/nix-manifest"
    return 0
  fi
  [ "$(cat "$state/nix-manifest")" != "$manifest" ] || return 0
  printf '%s' "$manifest" >"$state/nix-manifest"

  limit=${PLAYBOOK_TURN_TIMEOUT:-270}
  work=$(mktemp -d)
  status=0
  (cd "$root" && timeout --kill-after=10 "$limit" nix run --option warn-dirty false "$root#turn-check") >"$work/out" 2>"$work/err" </dev/null || status=$?
  exec {lock}>&-

  problem=0
  if [ "$status" -eq 124 ] || [ "$status" -eq 137 ]; then
    report="nix run .#turn-check did not finish within ${limit}s and was stopped; this state is not checked again until the project changes."
  elif [ "$status" -eq 0 ]; then
    report=$(cat "$work/out")
  elif [ ! -s "$work/out" ] && grep -q "does not provide attribute" "$work/err"; then
    report=""
  else
    problem=1
    report=$(
      cat "$work/out"
      quiet <"$work/err" | tail -n 60
    )
    [[ $report == *[![:space:]]* ]] || report="nix run .#turn-check exited with status $status and printed no report."
  fi
  rm -rf "$work"
  answer "$format" "$problem" "$report"
}

lsp() {
  local root
  root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
  cd "$root"
  if [ -f checks/playbook.yml ] || [ -f checks/sgconfig.yml ] || [ -d checks/rules ]; then
    exec playbook-lsp
  elif [ -f sgconfig.yml ]; then
    exec ast-grep lsp
  fi
  exec ast-grep lsp --config "$PLAYBOOK_EMPTY_SGCONFIG"
}

case "${1:-}" in
  turn)
    shift
    turn "$@"
    ;;
  lsp) lsp ;;
  -h | --help) usage ;;
  *)
    usage >&2
    exit 2
    ;;
esac
