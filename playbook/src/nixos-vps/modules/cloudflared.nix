{ config, lib, ... }:

let
  cfg = config.vps.cloudflared;
  enabled = cfg.ingress != { };
in
{
  options.vps.cloudflared = {
    ingress = lib.mkOption {
      type = lib.types.attrsOf lib.types.str;
      default = { };
      example = {
        "app.example.com" = "http://127.0.0.1:8080";
      };
      description = "Public hostname to local service, published through a Cloudflare Tunnel. vps-tunnel creates the tunnel and its DNS records.";
    };

    tunnelId = lib.mkOption {
      type = lib.types.str;
      default = "";
      description = "The tunnel UUID, written by vps-tunnel into hosts/<name>/cloudflared.nix.";
    };
  };

  config = lib.mkIf enabled {
    assertions = [
      {
        assertion = builtins.match "[0-9a-f-]{36}" cfg.tunnelId != null;
        message = "vps.cloudflared.ingress needs a tunnel: run vps-tunnel ${config.networking.hostName} to create it, store its credentials and route DNS.";
      }
    ];

    sops.secrets.cloudflared-credentials.restartUnits = [
      "cloudflared-tunnel-${cfg.tunnelId}.service"
    ];

    services.cloudflared = {
      enable = true;
      tunnels.${cfg.tunnelId} = {
        credentialsFile = config.sops.secrets.cloudflared-credentials.path;
        default = "http_status:404";
        inherit (cfg) ingress;
      };
    };
  };
}
