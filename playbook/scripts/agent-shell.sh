case "${1-}" in
  --version | --help) exec "$PLAYBOOK_BASH" "$@" ;;
esac

if [ -n "${DIRENV_DIFF-}" ] && [ -z "${PLAYBOOK_SHELL_UNLOADED-}" ]; then
  PLAYBOOK_SHELL_UNLOADED=1 exec "$PLAYBOOK_DIRENV" exec "$PLAYBOOK_STORE_DIR" "$0" "$@"
fi
unset PLAYBOOK_SHELL_UNLOADED

agent_path=$PLAYBOOK_RUNTIME${PATH:+:$PATH}
PATH=$PLAYBOOK_TOOLS${agent_path:+:$agent_path}

hand_over() {
  PATH=$agent_path
  exec "$@"
}

run() {
  hand_over "$PLAYBOOK_BASH" --noprofile --norc "$@"
}

root=$(git rev-parse --show-toplevel 2>/dev/null) || run "$@"
[ -f "$root/flake.nix" ] || run "$@"

cache=$(git -C "$root" rev-parse --path-format=absolute --git-common-dir)/playbook/dev-env
key=$(
  {
    printf '%s\n' "$root"
    git -C "$root" ls-files --stage -- '*.nix' flake.lock
    git -C "$root" diff -- '*.nix' flake.lock
  } | sha256sum | cut -c1-32
)
env_file=$cache/$key.sh

if [ ! -e "$env_file" ]; then
  mkdir -p "$cache"
  tmp_file=$(mktemp "$env_file.XXXXXX")
  trap 'rm -f -- "$tmp_file"' EXIT
  if PATH=$agent_path nix print-dev-env --option warn-dirty false "$root" >"$tmp_file" 2>/dev/null; then
    mv -f -- "$tmp_file" "$env_file"
  else
    : >"$tmp_file"
    ln "$tmp_file" "$env_file" 2>/dev/null || [ -e "$env_file" ]
  fi
  rm -f -- "$tmp_file"
  trap - EXIT
  find "$cache" -maxdepth 1 -name '*.sh' -mmin +1440 -delete 2>/dev/null || true
fi

[ -s "$env_file" ] || run "$@"

args=("$@")
set --
set +o errexit +o pipefail
for name in TMP TMPDIR TEMP TEMPDIR; do
  if [ -n "${!name+set}" ]; then
    printf -v "saved_$name" '%s' "${!name}"
  fi
done
PATH=$agent_path
# shellcheck source=/dev/null
. "$env_file" >&2
[ -z "${NIX_BUILD_TOP-}" ] || rm -rf -- "$NIX_BUILD_TOP"
unset NIX_BUILD_TOP
for name in TMP TMPDIR TEMP TEMPDIR; do
  saved=saved_$name
  if [ -n "${!saved+set}" ]; then
    export "$name=${!saved}"
  else
    unset "$name"
  fi
done
exec "$PLAYBOOK_BASH" --noprofile --norc "${args[@]}"
