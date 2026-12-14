usage() {
  cat <<'EOF'
Usage: playbook-roots
       playbook-roots needs [NAME]
       playbook-roots added

List the project's roots that no need explains. A root is something nothing
in the project uses, because its user is outside it: a service a phone
reaches, a package a person runs, an entry point another program calls.
The code is the map for everything else; this lists only where it ends.

In a flake with nixosConfigurations, every host and Home Manager user is
read from evaluation and compared with its playbook.needs entries, and a
need whose roots are gone is listed too. In code, the language's own
dead-code tool from the dev shell lists what nothing calls, minus the
servedBy names of needs.nix: each is dead, or a root whose need is
undeclared.

`needs` prints every host's needs as a tree instead: each need with its
experience, the roots that serve it on each host, and its parts beneath
it. NAME shows one need and its parts.

`added` compares every host with the merge base of the upstream branch,
when .nix files or flake.lock changed since it: it lists the roots the
change adds that no need explains, and the needs that now name a root the
host does not have. Only the person knows why a root is there, so the
pipeline's review asks them about each one.

This is a report: it always exits 0.
EOF
}

mode=roots
case ${1-} in
  -h | --help)
    usage
    exit 0
    ;;
  "") ;;
  added)
    mode=added
    [ "$#" -eq 1 ] || {
      usage >&2
      exit 2
    }
    ;;
  needs)
    mode=needs
    [ "$#" -le 2 ] || {
      usage >&2
      exit 2
    }
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
cd "$root"
printed=0

heading() {
  [ "$printed" -eq 0 ] || echo
  printed=1
  printf '%s\n' "$1"
}

hosts() {
  local list host result count
  list=$(flake_hosts "$root")
  [ -n "$list" ] || return 0
  while IFS= read -r host; do
    if ! result=$(host_roots "$root" "$host" 2>/dev/null); then
      heading "$host does not evaluate, so its roots are unknown. nix eval .#nixosConfigurations.$host.config.system.build.toplevel.drvPath shows why."
      continue
    fi
    count=$(jq '.roots' <<<"$result")
    heading "$host: $count roots, $(jq '.unserved | length' <<<"$result") that no need explains:"
    unserved_roots <<<"$result" | awk -F '\t' '{ printf "  %s (%s)\n", $1, $2 }'
    if [ "$(jq '.lost | length' <<<"$result")" -gt 0 ]; then
      heading "$host: needs whose roots are gone. Name what serves each one now, or delete the need:"
      lost_needs <<<"$result" | awk -F '\t' '{ printf "  `%s` names %s\n", $1, $2 }'
    fi
  done <<<"$list"
}

served() {
  [ -f needs.nix ] || return 0
  nix eval --json --file needs.nix --apply \
    'n: let v = if builtins.isFunction n then n { } else n; in builtins.concatMap (x: x.servedBy or [ ]) (builtins.attrValues v)' 2>/dev/null |
    jq -r '.[]' 2>/dev/null || true
}

unexplained() {
  local names=$1
  if [ -s "$names" ]; then
    grep -vwF -f "$names" || true
  else
    cat
  fi
}

report_code() {
  local language=$1 tool=$2 found=$3 names=$4
  found=$(unexplained "$names" <<<"$found" | sed '/^[[:space:]]*$/d')
  [ -n "$found" ] || return 0
  heading "$language code nothing in the project calls ($tool). Each is dead, so delete it, or a root something outside calls, so name it in the servedBy of a need in needs.nix:"
  printf '%s\n' "$found" | sed 's/^/  /'
}

missing_tool() {
  heading "$1: $2 is not on PATH, so its roots are not listed. $3"
}

code() {
  local names files
  names=$(mktemp)
  served >"$names"

  files=$(git ls-files '*.py' 2>/dev/null || true)
  if [ -n "$files" ]; then
    if command -v vulture >/dev/null; then
      report_code Python vulture "$(xargs vulture --min-confidence 60 <<<"$files" 2>/dev/null || true)" "$names"
    else
      missing_tool Python vulture "The playbook python template's dev shell carries it."
    fi
  fi

  if [ -n "$(git ls-files '*.go' 2>/dev/null || true)" ]; then
    if command -v deadcode >/dev/null; then
      report_code Go deadcode "$(deadcode ./... 2>/dev/null || true)" "$names"
    else
      missing_tool Go deadcode "The playbook go template's dev shell carries it, from gotools."
    fi
  fi

  if [ -f package.json ]; then
    if [ -x node_modules/.bin/knip ]; then
      report_code JavaScript knip "$(node_modules/.bin/knip --no-progress --reporter compact 2>/dev/null || true)" "$names"
    else
      missing_tool JavaScript knip "Add it to devDependencies with your package manager."
    fi
  fi

  rm -f "$names"
}

tree() {
  local top=$1 list host out tmp
  list=$(flake_hosts "$root")
  if [ -z "$list" ]; then
    echo "No NixOS hosts, so no needs to show."
    return 0
  fi
  tmp=$(mktemp)
  while IFS= read -r host; do
    if ! out=$(host_roots "$root" "$host" 2>/dev/null); then
      heading "$host does not evaluate, so its roots are unknown. nix eval .#nixosConfigurations.$host.config.system.build.toplevel.drvPath shows why."
      continue
    fi
    jq --arg host "$host" '[.needs[] | . + {host: $host}]' <<<"$out" >>"$tmp" || true
  done <<<"$list"
  jq -rs --arg top "$top" -f "$PLAYBOOK_NEEDS_TREE" "$tmp"
  rm -f "$tmp"
}

upstream_base() {
  local branch
  branch=$(git symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null || echo origin/main)
  git merge-base HEAD "$branch" 2>/dev/null || git rev-parse -q --verify HEAD 2>/dev/null
}

added() {
  local base baseref list host key base_json state work fresh lost
  [ -f flake.nix ] || return 0
  base=$(upstream_base) || return 0
  [ -n "$(git diff "$base" --name-only -- '*.nix' flake.lock)" ] || return 0
  list=$(flake_hosts "$root")
  [ -n "$list" ] || return 0

  baseref="git+file://$root?rev=$base"
  state=${XDG_STATE_HOME:-$HOME/.local/state}/playbook/roots/$(printf '%s' "$root" | sha256sum | cut -c1-16)
  mkdir -p "$state"
  work=$(mktemp -d)

  while IFS= read -r host; do
    key=$(printf '%s' "$host" | sha256sum | cut -c1-16)
    { host_roots "$root" "$host" >"$work/$key.json" 2>/dev/null || rm -f "$work/$key.json"; } &
    if [ ! -e "$state/$base-$key.json" ]; then
      {
        if host_roots "$baseref" "$host" >"$state/$base-$key.tmp" 2>/dev/null; then
          mv "$state/$base-$key.tmp" "$state/$base-$key.json"
        else
          rm -f "$state/$base-$key.tmp"
        fi
      } &
    fi
  done <<<"$list"
  wait

  printf '{"roots":0,"unserved":[],"lost":[],"names":[]}' >"$work/empty.json"
  while IFS= read -r host; do
    key=$(printf '%s' "$host" | sha256sum | cut -c1-16)
    [ -s "$work/$key.json" ] || continue
    base_json="$state/$base-$key.json"
    [ -s "$base_json" ] || base_json="$work/empty.json"
    comm -13 <(all_roots <"$base_json" | sort -u) <(all_roots <"$work/$key.json" | sort -u) >"$work/$key.added" || true
    if [ -s "$work/$key.added" ]; then
      awk -F '\t' -v host="$host" 'FILENAME == ARGV[1] { added[$1] = 1; next } ($1 in added) { printf "  %s: %s (%s)\n", host, $1, $2 }' \
        "$work/$key.added" <(unserved_roots <"$work/$key.json") >>"$work/fresh"
    fi
    awk -F '\t' -v host="$host" 'FILENAME == ARGV[1] { seen[$0] = 1; next } !($0 in seen) { printf "  %s: `%s` named %s\n", host, $1, $2 }' \
      <(lost_needs <"$base_json") <(lost_needs <"$work/$key.json") >>"$work/lost"
  done <<<"$list"
  fresh=$(cat "$work/fresh" 2>/dev/null || true)
  lost=$(cat "$work/lost" 2>/dev/null || true)
  rm -rf "$work"

  if [ -n "$fresh" ]; then
    heading "Roots this change adds that no need explains. Nothing in the project uses them, so their reason lives outside the code. Where someone relies on one and the reason is not obvious, declare the need in playbook.needs beside the code that serves it; otherwise leave it:"
    printf '%s\n' "$fresh"
  fi
  if [ -n "$lost" ]; then
    heading "Needs that now name a root the host does not have. Name what serves each one now in its servedBy, or delete the need if nobody relies on it anymore:"
    printf '%s\n' "$lost"
  fi
}

if [ "$mode" = added ]; then
  added
  exit 0
fi

if [ "$mode" = needs ]; then
  tree "${2-}"
  exit 0
fi

if [ -f flake.nix ]; then
  hosts
fi
code
[ "$printed" -eq 1 ] || echo "No roots found: no NixOS hosts, and no code a dead-code tool here can read."
exit 0
