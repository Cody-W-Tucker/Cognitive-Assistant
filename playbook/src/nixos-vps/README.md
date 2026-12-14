# NixOS VPS

NixOS servers on a provider's NixOS image, configured here and deployed over SSH.
Enter the dev shell with `direnv allow` or `nix develop`; it carries every command below.

## Add a server

Provision a VPS with the provider's NixOS image and check that `ssh root@<ip> true` works, verifying the host fingerprint against the provider's console.

```sh
vps-add-host web1 root@203.0.113.10
```

This reads the server's SSH host key and `/etc/nixos`, then writes:

- `hosts/web1/hardware.nix` and `hosts/web1/provider.nix`, from the provider's image
- `hosts/web1/default.nix`, with your public SSH key and the admin password you choose
- `secrets/web1.yaml`, encrypted for your age key and the server's host key, with a rule in `.sops.yaml`

Read `provider.nix` and keep only what the provider needs: boot loader, networking, cloud-init and `system.stateVersion`.
Users and SSH settings come from `modules/`.

Back up your age key, `~/.config/sops/age/keys.txt` unless `SOPS_AGE_KEY_FILE` says otherwise, outside this repository.
The encrypted files are useless without it if the server is lost.

## Deploy

Keep a root session open in another terminal for the first deploy:

```sh
vps-deploy web1 root@203.0.113.10
ssh admin@203.0.113.10 'whoami; systemctl --failed --no-pager'
ssh -t admin@203.0.113.10 'sudo reboot'
```

The first deploy creates `admin` and disables root login, so every later deploy uses `admin`, and sudo asks for the admin password:

```sh
vps-deploy web1 admin@203.0.113.10
```

Reboot after a deploy that changes the kernel; switching does not replace the running one.

To build somewhere else, pass the build machine as the third argument: another Linux machine, or the server itself.

```sh
vps-deploy web1 admin@203.0.113.10 builder.lan
vps-deploy web1 admin@203.0.113.10 admin@203.0.113.10
```

## Trusted builds

`admin` is a trusted Nix user, so deploys can copy unsigned builds to the server.
A trusted Nix user is root-equivalent without a sudo password: keep the account for administration, and build only on machines you trust.
If an older server does not trust `admin` yet and root login is already off, build on the server once, as above.

## Run a service

Add a module under `modules/` with its own `vps.<name>.enable` option and import it in `modules/default.nix`, or write the service in `hosts/<name>/default.nix` when only one server runs it.
Prefer a NixOS service module when one exists; otherwise a systemd unit:

```nix
{ pkgs, ... }:
{
  systemd.services.app = {
    wantedBy = [ "multi-user.target" ];
    serviceConfig = {
      ExecStart = "${pkgs.my-app}/bin/my-app --listen 127.0.0.1:8080";
      DynamicUser = true;
      StateDirectory = "app";
      Restart = "on-failure";
    };
  };
}
```

A container uses `virtualisation.oci-containers.containers.<name>`; its unit is `docker-<name>.service` or `podman-<name>.service`.
Bind services to `127.0.0.1` and publish them through nginx or Cloudflare Tunnel.

## Secrets

Edit a server's secrets with `sops secrets/web1.yaml`.
Nix names a secret and passes its path; the value never enters the Nix store.

A systemd service reads it as a credential:

```nix
{ config, ... }:
{
  sops.secrets.api-key.restartUnits = [ "app.service" ];
  systemd.services.app.serviceConfig.LoadCredential = "api-key:${config.sops.secrets.api-key.path}";
}
```

The service reads `$CREDENTIALS_DIRECTORY/api-key`.
A container takes a secret holding `KEY=value` lines as an environment file:

```nix
{ config, ... }:
{
  sops.secrets.app-env.restartUnits = [ "docker-app.service" ];
  virtualisation.oci-containers.containers.app.environmentFiles = [ config.sops.secrets.app-env.path ];
}
```

Give every secret `restartUnits`, so a changed value restarts the service that reads it.
To rotate a value, edit it with sops and deploy.
To replace a server or your age key, change its recipients in `.sops.yaml` and run `sops updatekeys secrets/web1.yaml`.

## Publish a site

Cloudflare Tunnel is the default way to publish: the server connects out to Cloudflare, so no public port opens and Cloudflare handles HTTPS.
List each hostname and the local service behind it in the host:

```nix
vps.cloudflared.ingress."app.example.com" = "http://127.0.0.1:8080";
```

Then run:

```sh
vps-tunnel web1
vps-deploy web1 admin@203.0.113.10
```

The first run opens a browser once to log this machine into Cloudflare.
It creates a tunnel named after the server, stores its credentials in `secrets/web1.yaml`, writes its ID to `hosts/web1/cloudflared.nix`, and points each hostname's DNS at it.
For a new hostname, add the line and run both commands again; the tunnel is reused.

To serve a site straight from the server instead, nginx gets a Let's Encrypt certificate once the hostname's DNS points at the server:

```nix
vps.web.sites."app.example.com".proxyTo = "http://127.0.0.1:8080";
```

## Tailscale

```nix
vps.tailscale.enable = true;
```

After deploying, log the server in once:

```sh
vps-tailscale web1 admin@203.0.113.10
```

Open the link it prints, then disable key expiry for the server in the Tailscale admin console, or it drops off the tailnet when its key expires.
Once `ssh admin@web1` works over the tailnet, close everything public:

```nix
vps.tailscale.closePublicPorts = true;
```

The server then answers only on the tailnet, including SSH; Cloudflare Tunnel still publishes sites, since it connects outward.

## Checks

`nix flake check` lints the project and builds every host. Try a change once on the server after deploying it.
