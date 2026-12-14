{
  description = "A Nix-flake-based NixOS VPS development environment";

  inputs = {
    nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1";
    sops-nix = {
      url = "github:Mic92/sops-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    playbook = {
      url = "github:Cody-W-Tucker/Cognitive-Assistant?dir=playbook";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    { self, ... }@inputs:

    let
      lib = inputs.nixpkgs.lib;

      supportedSystems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forEachSupportedSystem =
        f:
        lib.genAttrs supportedSystems (
          system:
          f {
            inherit system;
            pkgs = import inputs.nixpkgs { inherit system; };
          }
        );

      serverModules = [
        inputs.sops-nix.nixosModules.sops
        inputs.playbook.nixosModules.workarounds
        { playbook.today = self.lastModifiedDate; }
        ./modules
      ];

      hostNames = lib.attrNames (
        lib.filterAttrs (_: type: type == "directory") (
          if builtins.pathExists ./hosts then builtins.readDir ./hosts else { }
        )
      );

      hostFiles =
        name:
        let
          dir = ./hosts + "/${name}";
        in
        map (file: dir + "/${file}") (
          lib.filter (lib.hasSuffix ".nix") (lib.attrNames (builtins.readDir dir))
        );

      scriptDir = ./scripts;
    in
    {
      nixosModules.default.imports = serverModules;

      nixosConfigurations = lib.genAttrs hostNames (
        name:
        lib.nixosSystem {
          modules =
            serverModules
            ++ hostFiles name
            ++ [
              { networking.hostName = lib.mkDefault name; }
            ];
        }
      );

      packages = forEachSupportedSystem (
        { system, ... }:
        {
          turn-check = inputs.playbook.packages.${system}.playbook-turn-check;
          skills = inputs.playbook.packages.${system}.playbook-skills;
        }
      );

      checks = forEachSupportedSystem (
        { pkgs, system }:
        {
          playbook = pkgs.runCommandLocal "playbook-lint" { } ''
            cd ${self}
            ${inputs.playbook.packages.${system}.playbook-lint}/bin/playbook-lint
            touch $out
          '';
        }
        // inputs.playbook.lib.workaroundProbes self.nixosConfigurations
        // lib.mapAttrs' (name: host: lib.nameValuePair "host-${name}" host.config.system.build.toplevel) (
          lib.filterAttrs (_: host: host.pkgs.stdenv.hostPlatform.system == system) self.nixosConfigurations
        )
      );

      devShells = forEachSupportedSystem (
        { pkgs, system }:
        let
          mkScript =
            name: runtimeInputs: file:
            pkgs.writeShellApplication {
              inherit name runtimeInputs;
              bashOptions = [
                "errexit"
                "nounset"
                "pipefail"
              ];
              text = builtins.readFile file;
            };

          vps-add-host = mkScript "vps-add-host" (with pkgs; [
            age
            git
            gnused
            mkpasswd
            openssh
            sops
            ssh-to-age
            yq-go
          ]) (scriptDir + "/vps-add-host.sh");

          vps-deploy = mkScript "vps-deploy" (with pkgs; [
            nixos-rebuild
            openssh
          ]) (scriptDir + "/vps-deploy.sh");

          vps-tailscale = mkScript "vps-tailscale" [ pkgs.openssh ] (scriptDir + "/vps-tailscale.sh");

          vps-tunnel = mkScript "vps-tunnel" (with pkgs; [
            cloudflared
            coreutils
            git
            jq
            sops
          ]) (scriptDir + "/vps-tunnel.sh");
        in
        {
          default = pkgs.mkShellNoCC {
            packages = with pkgs; [
              age
              git
              mkpasswd
              nixos-rebuild
              sops
              ssh-to-age
              vps-add-host
              vps-deploy
              vps-tailscale
              vps-tunnel
              inputs.playbook.packages.${system}.playbook-lint
              inputs.playbook.packages.${system}.playbook-lsp
              inputs.playbook.packages.${system}.playbook-roots
              inputs.playbook.packages.${system}.project
              deadnix
              nix-tree
            ];

            shellHook = ''
              ${inputs.playbook.packages.${system}.playbook-skills}/bin/playbook-skills
              ${inputs.playbook.packages.${system}.playbook-agents}/bin/playbook-agents init
              ${inputs.playbook.packages.${system}.playbook-rules}/bin/playbook-rules init bash nix
              echo "Add a server: vps-add-host <name> root@<ip>"
              echo "Deploy: vps-deploy <name> <user>@<address> [build-host]"
              echo "Join the tailnet once: vps-tailscale <name> <user>@<address>"
              echo "Publish vps.cloudflared.ingress: vps-tunnel <name>"
              echo "Edit secrets: sops secrets/<name>.yaml"
            '';
          };
        }
      );
    };
}
