{ config, lib, ... }:

let
  cfg = config.vps.tailscale;
in
{
  options.vps.tailscale = {
    enable = lib.mkEnableOption "Tailscale; vps-tailscale logs the server in once after the first deploy";

    closePublicPorts = lib.mkOption {
      type = lib.types.bool;
      default = false;
      description = "Close every public port and answer only on the tailnet. Turn it on only after SSH over Tailscale works and the server's key expiry is disabled.";
    };
  };

  config = lib.mkMerge [
    {
      assertions = [
        {
          assertion = !cfg.closePublicPorts || cfg.enable;
          message = "vps.tailscale.closePublicPorts closes the only other way in; enable vps.tailscale first.";
        }
        {
          assertion = !cfg.closePublicPorts || config.vps.web.sites == { };
          message = "vps.web.sites needs public ports 80 and 443 for Let's Encrypt and visitors; with vps.tailscale.closePublicPorts, publish sites through vps.cloudflared.ingress instead.";
        }
      ];
    }

    (lib.mkIf cfg.enable {
      services.tailscale = {
        enable = true;
        openFirewall = true;
      };

      networking.firewall.trustedInterfaces = [ config.services.tailscale.interfaceName ];
    })

    (lib.mkIf (cfg.enable && cfg.closePublicPorts) {
      services.openssh.openFirewall = false;

      networking.firewall = {
        enable = lib.mkForce true;
        allowPing = false;
        allowedTCPPorts = lib.mkForce [ ];
        allowedTCPPortRanges = lib.mkForce [ ];
        allowedUDPPorts = lib.mkForce [ config.services.tailscale.port ];
        allowedUDPPortRanges = lib.mkForce [ ];
        interfaces = lib.mkForce { };
      };
    })
  ];
}
