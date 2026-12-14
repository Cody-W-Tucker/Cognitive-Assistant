{ config, lib, ... }:

let
  cfg = config.vps.web;
in
{
  options.vps.web = {
    acmeEmail = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      description = "Optional contact address for the Let's Encrypt account.";
    };

    sites = lib.mkOption {
      type = lib.types.attrsOf (
        lib.types.submodule {
          options.proxyTo = lib.mkOption {
            type = lib.types.str;
            example = "http://127.0.0.1:8080";
            description = "The local service nginx forwards this domain to.";
          };
        }
      );
      default = { };
      description = "Domains served over HTTPS by nginx with a Let's Encrypt certificate.";
    };
  };

  config = lib.mkIf (cfg.sites != { }) {
    security.acme = {
      acceptTerms = true;
      defaults.email = cfg.acmeEmail;
    };

    services.nginx = {
      enable = true;
      recommendedGzipSettings = true;
      recommendedOptimisation = true;
      recommendedProxySettings = true;
      recommendedTlsSettings = true;
      virtualHosts = lib.mapAttrs (_: site: {
        forceSSL = true;
        enableACME = true;
        locations."/" = {
          proxyPass = site.proxyTo;
          proxyWebsockets = true;
        };
      }) cfg.sites;
    };

    networking.firewall.allowedTCPPorts = [
      80
      443
    ];
  };
}
