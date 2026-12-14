{ pkgs, ... }:
let
  inherit (pkgs) lib;
  source = "/nix/store/00000000000000000000000000000000-source";
  host = import "${pkgs.path}/nixos/lib/eval-config.nix" {
    inherit (pkgs.stdenv.hostPlatform) system;
    modules = [
      ../needs.nix
      {
        _file = "/nix/store/11111111111111111111111111111111-source/modules/upstream.nix";
        services.timesyncd.enable = true;
        systemd.services.upstream-unit.script = "true";
      }
      {
        _file = "${source}/hosts/demo.nix";
        boot.loader.grub.enable = false;
        fileSystems."/" = {
          device = "/dev/null";
          fsType = "ext4";
        };
        system.stateVersion = "26.05";
        services.openssh.enable = true;
        services.timesyncd.enable = true;
        environment.systemPackages = [ pkgs.hello ];
        systemd.services.backup.script = "true";
        systemd.services.upstream-unit.serviceConfig.Nice = 5;
        playbook.needs.remote-shell = {
          experience = "An admin opens a shell on the host from a laptop.";
          servedBy = [
            "services.openssh"
            "services.gone"
          ];
        };
      }
      {
        _file = "nixos@backups";
        services.postgresql.enable = lib.mkIf true true;
      }
      {
        _file = "nixos@web/server/{host=demo}";
        services.nginx.enable = true;
        playbook.needs.web = {
          experience = "A browser reaches the site by name.";
          at = [ "nixos@web" ];
        };
      }
    ];
  };
  result = import ../roots.nix source host;
  servedOf = name: (lib.findFirst (n: n.name == name) { roots = null; } result.needs).roots;
  rootNames = map (r: r.root) result.unserved;
  at = name: (lib.findFirst (r: r.root == name) { at = [ ]; } result.unserved).at;
in
assert lib.assertMsg (
  rootNames == [
    "environment.systemPackages.hello"
    "services.postgresql"
    "services.timesyncd"
    "systemd.services.backup"
  ]
) "roots no need explains: ${builtins.toJSON result.unserved}";
assert lib.assertMsg (result.roots == 6) "roots counted: ${toString result.roots}";
assert lib.assertMsg
  (servedOf "web" == [ "services.nginx" ] && servedOf "remote-shell" == [ "services.openssh" ])
  "a need serves the roots declared at its locations and below them: ${builtins.toJSON result.needs}";
pkgs.runCommandLocal "playbook-roots" { nativeBuildInputs = [ pkgs.jq ]; } ''
  jq -rs --arg top "" -f ${../needs-tree.jq} ${./needs-tree.json} >tree
  diff -u ${./needs-tree.txt} tree
  jq -rs --arg top site -f ${../needs-tree.jq} ${./needs-tree.json} >part
  tail -n 4 ${./needs-tree.txt} | diff -u - part
  touch $out
''
