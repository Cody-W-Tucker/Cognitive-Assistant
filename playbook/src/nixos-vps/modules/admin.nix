{ config, lib, ... }:

let
  cfg = config.vps.admin;
  filled = value: builtins.match "[[:space:]]*" value == null;
  lockMarkers = [
    "!"
    "!!"
    "*"
  ];
in
{
  options.vps.admin = {
    name = lib.mkOption {
      type = lib.types.str;
      default = "admin";
      description = "The account that logs in over SSH and deploys with sudo.";
    };

    sshKeys = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [ ];
      description = "Public SSH keys allowed to log in as the admin account.";
    };

    hashedPassword = lib.mkOption {
      type = lib.types.str;
      default = "";
      description = "The admin password hash from mkpasswd --method=yescrypt, asked for by sudo.";
    };
  };

  config = {
    assertions = [
      {
        assertion = lib.any filled cfg.sshKeys;
        message = "vps.admin.sshKeys needs at least one public key: root cannot log in over SSH, so the admin account is the only way into the server.";
      }
      {
        assertion = filled cfg.hashedPassword && !(lib.elem cfg.hashedPassword lockMarkers);
        message = "vps.admin.hashedPassword needs a hash from mkpasswd --method=yescrypt: every deploy runs sudo, and a locked or empty password locks the admin out of it.";
      }
    ];

    users.mutableUsers = false;
    users.users.${cfg.name} = {
      isNormalUser = true;
      extraGroups = [ "wheel" ];
      openssh.authorizedKeys.keys = cfg.sshKeys;
      inherit (cfg) hashedPassword;
    };

    services.openssh = {
      enable = true;
      settings = {
        PermitRootLogin = "no";
        AllowUsers = [ cfg.name ];
        AuthenticationMethods = "publickey";
        PasswordAuthentication = false;
        KbdInteractiveAuthentication = false;
        PermitEmptyPasswords = false;
        X11Forwarding = false;
      };
    };

    networking.firewall.enable = true;

    nix = {
      settings = {
        experimental-features = [
          "nix-command"
          "flakes"
        ];
        trusted-users = [
          "root"
          cfg.name
        ];
      };
      gc = {
        automatic = true;
        dates = "weekly";
        options = "--delete-older-than 14d";
      };
    };
  };
}
