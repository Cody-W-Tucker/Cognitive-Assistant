if [ "$#" -ne 2 ]; then
  echo "Usage: vps-add-host <name> <user>@<address>" >&2
  echo "Run it from the project root against a fresh provider NixOS image, usually as root." >&2
  exit 2
fi

name=$1
target=$2
hostDir="hosts/$name"
secretsFile="secrets/$name.yaml"

if ! [[ $name =~ ^[a-z][a-z0-9-]*$ ]]; then
  echo "Host name '$name' must be lowercase letters, digits and hyphens, because it becomes the hostname and a flake attribute." >&2
  exit 2
fi

if [ ! -f flake.nix ] || [ ! -d modules ]; then
  echo "Run vps-add-host from the project root, where flake.nix and modules/ live." >&2
  exit 2
fi

if [ -e "$hostDir" ]; then
  echo "$hostDir already exists; edit it instead, or remove it to start over." >&2
  exit 1
fi

ageKeyFile=${SOPS_AGE_KEY_FILE:-${XDG_CONFIG_HOME:-$HOME/.config}/sops/age/keys.txt}
if [ ! -f "$ageKeyFile" ]; then
  mkdir -p "$(dirname "$ageKeyFile")"
  age-keygen -o "$ageKeyFile"
  echo "Created your age key at $ageKeyFile. Back it up outside this repository: without it, no one can edit this server's secrets."
fi
adminRecipient=$(age-keygen -y "$ageKeyFile")

echo "Reading $target's SSH host key and hardware configuration. Check the host fingerprint against your provider's console."
hostRecipient=$(ssh "$target" cat /etc/ssh/ssh_host_ed25519_key.pub | ssh-to-age)
hardware=$(ssh "$target" cat /etc/nixos/hardware-configuration.nix)
provider=$(ssh "$target" cat /etc/nixos/configuration.nix)

sshKey=""
for candidate in "$HOME/.ssh/id_ed25519.pub" "$HOME/.ssh/id_ecdsa.pub" "$HOME/.ssh/id_rsa.pub"; do
  if [ -f "$candidate" ]; then
    sshKey=$(cat "$candidate")
    break
  fi
done
if [ -z "$sshKey" ]; then
  echo "No public key found in ~/.ssh; add one to vps.admin.sshKeys in $hostDir/default.nix before deploying." >&2
fi

echo "Choose the admin password. sudo asks for it on every deploy."
hashedPassword=$(mkpasswd --method=yescrypt)

mkdir -p "$hostDir" secrets

stripComments() {
  sed -E -e '/^[[:space:]]*#/d' -e "s/[[:space:]]+#[^\"']*$//"
}

printf '%s\n' "$hardware" | stripComments >"$hostDir/hardware.nix"
printf '%s\n' "$provider" | stripComments | sed 's|\./hardware-configuration\.nix|./hardware.nix|' >"$hostDir/provider.nix"

cat >"$hostDir/default.nix" <<EOF
{
  sops.defaultSopsFile = ../../$secretsFile;

  vps.admin = {
    sshKeys = [ "$sshKey" ];
    hashedPassword = "$hashedPassword";
  };
}
EOF

[ -f .sops.yaml ] || printf 'creation_rules: []\n' >.sops.yaml
pathRegex="^secrets/$name\\.yaml\$" adminRecipient=$adminRecipient hostRecipient=$hostRecipient \
  yq -i '.creation_rules += [{"path_regex": strenv(pathRegex), "key_groups": [{"age": [strenv(adminRecipient), strenv(hostRecipient)]}]}]' .sops.yaml

printf 'created: "%s"\n' "$(date -u +%Y-%m-%d)" |
  SOPS_AGE_KEY_FILE=$ageKeyFile sops encrypt --filename-override "$secretsFile" --input-type yaml --output-type yaml --output "$secretsFile" /dev/stdin

git add "$hostDir" "$secretsFile" .sops.yaml

echo
echo "Added $hostDir and $secretsFile."
echo "Next:"
echo "  1. Read $hostDir/provider.nix. Keep the boot, network and system.stateVersion settings the provider needs; delete users, SSH and anything modules/ already sets. Every .nix file in $hostDir is part of the server."
echo "  2. nix build .#nixosConfigurations.$name.config.system.build.toplevel"
echo "  3. vps-deploy $name $target"
