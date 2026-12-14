{
  description = "A Nix-flake-based Astro development environment";

  inputs = {
    nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1";
    playbook = {
      url = "github:Cody-W-Tucker/Cognitive-Assistant?dir=playbook";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    { self, ... }@inputs:

    let
      supportedSystems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forEachSupportedSystem =
        f:
        inputs.nixpkgs.lib.genAttrs supportedSystems (
          system:
          f {
            inherit system;
            pkgs = import inputs.nixpkgs {
              inherit system;
              overlays = [ inputs.self.overlays.default ];
            };
          }
        );

      scriptDir = ./scripts;
    in
    {
      overlays.default = final: prev: rec {
        nodejs = prev.nodejs;
        yarn = (prev.yarn.override { inherit nodejs; });
      };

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
        // inputs.playbook.lib.workaroundChecks {
          inherit pkgs;
          today = self.lastModifiedDate;
          workarounds = import ./workarounds.nix { inherit pkgs; };
          needs = import ./needs.nix;
        }
      );

      devShells = forEachSupportedSystem (
        { pkgs, system }:
        let
          mkScript =
            name: file:
            pkgs.writeShellApplication {
              inherit name;
              bashOptions = [
                "errexit"
                "pipefail"
              ];
              text = builtins.readFile file;
            };

          astro-init = mkScript "astro-init" (scriptDir + "/astro-init.sh");
        in
        {
          check = pkgs.mkShellNoCC {
            packages = [ pkgs.nodejs ];
          };

          default = pkgs.mkShellNoCC {
            packages = with pkgs; [
              nodejs
              pnpm
              yarn
              git
              astro-init
              inputs.playbook.packages.${system}.playbook-lint
              inputs.playbook.packages.${system}.playbook-lsp
              inputs.playbook.packages.${system}.playbook-roots
              inputs.playbook.packages.${system}.project
            ];

            shellHook = ''
              ${inputs.playbook.packages.${system}.playbook-skills}/bin/playbook-skills
              ${inputs.playbook.packages.${system}.playbook-agents}/bin/playbook-agents init
              ${
                inputs.playbook.packages.${system}.playbook-rules
              }/bin/playbook-rules init bash javascript nix tsx typescript

              if [ -f package.json ] && [ ! -d node_modules ]; then
                echo "Installing dependencies..."
                npm install
                echo ""
              fi

              if [ -f astro.config.mjs ] || [ -f astro.config.ts ]; then
                echo "Astro: npm run dev | build | preview"
                echo "Lint: npm run lint | typecheck | format"
              else
                echo "Run: astro-init"
              fi
            '';
          };
        }
      );
    };
}
