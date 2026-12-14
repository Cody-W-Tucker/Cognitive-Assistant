flake_hosts() {
  nix eval --option warn-dirty false --json "$1#nixosConfigurations" --apply builtins.attrNames 2>/dev/null |
    jq -r '.[]' 2>/dev/null || true
}

host_roots() {
  local ref=$1 host=$2 src
  src=$(nix flake metadata --option warn-dirty false --json "$ref" 2>/dev/null | jq -r '.path // empty') || return 1
  [ -n "$src" ] || return 1
  nix eval --option warn-dirty false --json "$ref#nixosConfigurations.\"$host\"" \
    --apply "($(cat "$PLAYBOOK_ROOTS_NIX")) \"$src\""
}

unserved_roots() {
  jq -r '.unserved[] | "\(.root)\t\(.at | join(", "))"'
}

lost_needs() {
  jq -r '.lost[] | "\(.need)\t\(.missing)"'
}

all_roots() {
  jq -r '.names[]?'
}
