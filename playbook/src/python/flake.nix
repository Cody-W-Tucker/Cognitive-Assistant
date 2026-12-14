{
  description = "A Nix-flake-based Python development environment";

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
            pkgs = import inputs.nixpkgs { inherit system; };
          }
        );

      version = "3.13";

      scriptDir = ./scripts;
    in
    {
      packages = forEachSupportedSystem (
        { pkgs, system }:
        let
          lint = pkgs.writeShellApplication {
            name = "lint";
            runtimeInputs = [
              pkgs.git
              pkgs.ruff
            ];
            bashOptions = [
              "errexit"
              "pipefail"
            ];
            text = builtins.readFile (scriptDir + "/lint.sh");
          };
        in
        {
          inherit lint;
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
          concatMajorMinor =
            v:
            pkgs.lib.pipe v [
              pkgs.lib.versions.splitVersion
              (pkgs.lib.sublist 0 2)
              pkgs.lib.concatStrings
            ];

          python = pkgs."python${concatMajorMinor version}";
        in
        {
          default = pkgs.mkShellNoCC {
            venvDir = ".venv";

            postShellHook = ''
              ${inputs.playbook.packages.${system}.playbook-skills}/bin/playbook-skills
              ${inputs.playbook.packages.${system}.playbook-agents}/bin/playbook-agents init
              ${inputs.playbook.packages.${system}.playbook-rules}/bin/playbook-rules init bash nix python
              venvVersionWarn() {
              	local venvVersion
              	venvVersion="$("$venvDir/bin/python" -c 'import platform; print(platform.python_version())')"

              	[[ "$venvVersion" == "${python.version}" ]] && return

              	cat <<EOF
              Warning: Python version mismatch: [$venvVersion (venv)] != [${python.version}]
                       Delete '$venvDir' and reload to rebuild for version ${python.version}
              EOF
              }

              venvVersionWarn
            '';

            packages = with python.pkgs; [
              inputs.playbook.packages.${system}.playbook-lint
              inputs.playbook.packages.${system}.playbook-lsp
              inputs.playbook.packages.${system}.playbook-roots
              inputs.playbook.packages.${system}.project
              vulture
              pkgs.pydeps
              pkgs.ruff

              venvShellHook
              pip

            ];
          };
        }
      );
    };
}
