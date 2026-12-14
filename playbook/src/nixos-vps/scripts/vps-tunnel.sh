if [ "$#" -ne 1 ]; then
  echo "Usage: vps-tunnel <name>" >&2
  echo "Creates the server's Cloudflare Tunnel if it has none and routes DNS for every hostname in vps.cloudflared.ingress." >&2
  exit 2
fi

name=$1
hostDir="hosts/$name"
secretsFile="secrets/$name.yaml"
tunnelFile="$hostDir/cloudflared.nix"

if [ ! -d "$hostDir" ] || [ ! -f "$secretsFile" ]; then
  echo "$hostDir or $secretsFile is missing; run vps-add-host first, from the project root." >&2
  exit 2
fi

hostnames=$(nix eval --json ".#nixosConfigurations.$name.config.vps.cloudflared.ingress" --apply builtins.attrNames | jq -r '.[]')
if [ -z "$hostnames" ]; then
  echo "vps.cloudflared.ingress is empty for $name; add a hostname, such as ingress.\"app.example.com\" = \"http://127.0.0.1:8080\";, then run vps-tunnel again." >&2
  exit 2
fi

if [ ! -f "$HOME/.cloudflared/cert.pem" ]; then
  echo "Log in to Cloudflare once on this machine and pick the zone your hostnames belong to."
  cloudflared tunnel login
fi

if [ -f "$tunnelFile" ]; then
  tunnelId=$(nix eval --raw ".#nixosConfigurations.$name.config.vps.cloudflared.tunnelId")
  echo "Using $name's tunnel $tunnelId."
else
  workDir=$(mktemp -d)
  trap 'rm -rf "$workDir"' EXIT
  credentials="$workDir/credentials.json"

  if ! cloudflared tunnel create --credentials-file "$credentials" "$name"; then
    echo "Cloudflare refused to create a tunnel named $name. If one already exists from an earlier attempt, delete it with cloudflared tunnel delete $name and run vps-tunnel again." >&2
    exit 1
  fi

  tunnelId=$(jq -r .TunnelID "$credentials")
  jq -Rs . <"$credentials" | sops set --value-stdin "$secretsFile" '["cloudflared-credentials"]'

  printf '{\n  vps.cloudflared.tunnelId = "%s";\n}\n' "$tunnelId" >"$tunnelFile"
  git add "$tunnelFile" "$secretsFile"
  echo "Created tunnel $tunnelId; its credentials are in $secretsFile and its ID in $tunnelFile."
fi

failed=""
for hostname in $hostnames; do
  if cloudflared tunnel route dns "$tunnelId" "$hostname"; then
    echo "Routed $hostname."
  else
    failed="$failed $hostname"
  fi
done

if [ -n "$failed" ]; then
  echo >&2
  echo "Could not route:$failed." >&2
  echo "A record that already points at this tunnel is fine. One that points elsewhere must be removed in Cloudflare DNS, or replaced with cloudflared tunnel route dns --overwrite-dns $tunnelId <hostname>." >&2
  exit 1
fi

echo
echo "Deploy to start the tunnel: vps-deploy $name <user>@<address>"
