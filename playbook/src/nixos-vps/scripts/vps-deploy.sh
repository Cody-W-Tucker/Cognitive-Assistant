if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  echo "Usage: vps-deploy <name> <user>@<address> [build-host]" >&2
  echo "The first deploy uses root@<address>; it disables root login, so later deploys use the admin account." >&2
  exit 2
fi

name=$1
target=$2
buildHost=${3:-}

args=(
  switch
  --flake ".#$name"
  --target-host "$target"
  --use-substitutes
  --no-reexec
)

if [ "${target%%@*}" != root ]; then
  args+=(--elevate sudo --ask-elevate-password)
fi

if [ -n "$buildHost" ]; then
  args+=(--build-host "$buildHost")
fi

nixos-rebuild "${args[@]}"

if [ "${target%%@*}" = root ]; then
  address=${target#*@}
  echo
  echo "Root login is now disabled. Before closing your root session, check the admin account:"
  echo "  ssh admin@$address 'whoami; systemctl --failed --no-pager'"
fi
