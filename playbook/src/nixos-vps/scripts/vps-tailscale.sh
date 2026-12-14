if [ "$#" -ne 2 ]; then
  echo "Usage: vps-tailscale <name> <user>@<address>" >&2
  echo "Run it once, after a deploy with vps.tailscale.enable = true, to log the server into your tailnet." >&2
  exit 2
fi

name=$1
target=$2

echo "Open the login link below and approve $name in your tailnet."
ssh -t "$target" sudo tailscale up --hostname="$name"

echo
echo "Next, in the Tailscale admin console, open $name and choose Disable key expiry."
echo "Otherwise the server leaves the tailnet when its key expires, and with vps.tailscale.closePublicPorts that locks you out."
echo "Check SSH over the tailnet before closing public ports: ssh ${target%%@*}@$name true"
