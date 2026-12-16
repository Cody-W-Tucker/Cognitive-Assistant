{
  description = "Cognitive Assistant flake outputs and development environment";

  inputs = {
    nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1";
    llm-agents.url = "github:numtide/llm-agents.nix";
    iets.url = "github:numtide/iets";
  };

  outputs =
    {
      self,
      nixpkgs,
      llm-agents,
      iets,
    }:
    let
      playbook = import ./playbook/nix/outputs.nix { inherit nixpkgs llm-agents iets; };
      supportedSystems = [
        "x86_64-linux"
        "aarch64-linux"
        "aarch64-darwin"
      ];
      forEachSupportedSystem =
        f:
        nixpkgs.lib.genAttrs supportedSystems (
          system:
          f {
            pkgs = import nixpkgs { inherit system; };
          }
        );
      playbookPackages = pkgs: playbook.packages.${pkgs.stdenv.hostPlatform.system} or { };
      asciiCheck =
        pkgs:
        pkgs.writeShellApplication {
          name = "check-ascii";
          runtimeInputs = [ pkgs.python314 ];
          text = "exec python ${./checks/ascii.py}";
        };
      nativeLinters =
        pkgs: with pkgs; [
          ruff
          shellcheck
        ];
      nativeLint =
        pkgs:
        pkgs.writeShellApplication {
          name = "check-native-lint";
          runtimeInputs =
            nativeLinters pkgs
            ++ (with pkgs; [
              git
              findutils
            ]);
          text = builtins.readFile ./checks/native-lint.sh;
        };
    in
    {
      packages = forEachSupportedSystem (
        { pkgs }:
        playbookPackages pkgs
        // {
          ca = pkgs.writeShellApplication {
            name = "ca";
            runtimeInputs = [
              pkgs.python314
            ];
            text = ''
              export PYTHONPATH=${self}/persona
              exec python -P -m core "$@"
            '';
          };
          ca-workflow = pkgs.buildNpmPackage {
            pname = "ca-workflow";
            version = "1.0.0";
            src = ./persona/driver;
            nodejs = pkgs.nodejs_24;
            npmDeps = pkgs.importNpmLock { npmRoot = ./persona/driver; };
            npmConfigHook = pkgs.importNpmLock.npmConfigHook;
            npmFlags = [ "--ignore-scripts" ];
            dontNpmBuild = true;
            makeWrapperArgs = [
              "--set CA_WORKFLOW_CORE ${self}/persona"
              "--prefix PATH : ${pkgs.python314}/bin"
            ];
          };
          default = self.packages.${pkgs.stdenv.hostPlatform.system}.ca;
          langfuse-opencode = pkgs.buildNpmPackage {
            pname = "langfuse-opencode";
            version = "0.7.0";
            src = ./langfuse;
            nodejs = pkgs.nodejs_24;
            npmDeps = pkgs.importNpmLock { npmRoot = ./langfuse; };
            npmConfigHook = pkgs.importNpmLock.npmConfigHook;
            npmFlags = [ "--ignore-scripts" ];
            dontNpmBuild = true;
            installPhase = ''
              runHook preInstall
              mkdir -p "$out/lib/langfuse-opencode"
              cp -r node_modules/@langfuse/opencode-observability-plugin/dist/. "$out/lib/langfuse-opencode/"
              cp node_modules/@langfuse/opencode-observability-plugin/package.json "$out/lib/langfuse-opencode/"
              cp node_modules/@langfuse/opencode-observability-plugin/LICENSE "$out/lib/langfuse-opencode/"
              cp versions.mjs "$out/lib/langfuse-opencode/"
              node patch-opencode.mjs "$out/lib/langfuse-opencode"
              cp "$out/lib/langfuse-opencode/index.js" "$out/lib/langfuse-opencode/index.mjs"
              runHook postInstall
            '';
          };
          langfuse-push = pkgs.writeShellApplication {
            name = "langfuse-push";
            runtimeInputs = [
              pkgs.git
              pkgs.python314
            ];
            text = ''exec python -P ${./langfuse/push.py} "$@"'';
          };
          experiment = pkgs.writeShellApplication {
            name = "experiment";
            runtimeInputs = [ pkgs.python314 ];
            text = ''exec python -P ${./langfuse/experiment.py} "$@"'';
          };
          after-merge = pkgs.writeShellApplication {
            name = "after-merge";
            runtimeInputs = [
              pkgs.git
              self.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-push
            ];
            text = builtins.readFile ./langfuse/after-merge.sh;
          };
        }
        // nixpkgs.lib.optionalAttrs (playbookPackages pkgs != { }) {
          turn-check = (playbookPackages pkgs).playbook-turn-check;
        }
      );

      checks = forEachSupportedSystem (
        { pkgs }:
        let
          tools = playbookPackages pkgs;
        in
        playbook.checks.${pkgs.stdenv.hostPlatform.system} or { }
        // {
          langfuse =
            pkgs.runCommandLocal "langfuse-discovery-check"
              {
                HARNESS_PROMPTS = builtins.toJSON (import ./harness/context.nix ./langfuse/fixture);
                nativeBuildInputs = [
                  pkgs.git
                  pkgs.nodejs_24
                  pkgs.python314
                  self.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-push
                ];
              }
              ''
                cp -r ${self} source
                chmod -R u+w source
                bash ${./langfuse/check.sh} source
                python source/langfuse/check-experiment.py source/langfuse/experiment.py
                node source/langfuse/check-versions.mjs source/langfuse/versions.mjs
                node source/langfuse/check-plugin.mjs ${
                  self.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-opencode
                }/lib/langfuse-opencode
                touch "$out"
              '';
        }
        // nixpkgs.lib.optionalAttrs (tools != { }) {
          docs = pkgs.runCommandLocal "docs-check" { nativeBuildInputs = [ tools.playbook-docs ]; } ''
            cd ${self}
            playbook-docs check
            touch "$out"
          '';
          lint =
            pkgs.runCommandLocal "playbook-lint-check"
              {
                nativeBuildInputs = [
                  tools.playbook-lint
                  (asciiCheck pkgs)
                  (nativeLint pkgs)
                ];
              }
              ''
                cd ${self}
                playbook-lint
                check-ascii
                check-native-lint
                touch "$out"
              '';
        }
      );

      inherit (playbook)
        formatter
        homeManagerModules
        nixosModules
        skills
        templates
        ;

      lib = playbook.lib // {
        harness = import ./harness;
        mkArtifacts = import ./persona/artifacts.nix { inherit (nixpkgs) lib; };
        mkContext = import ./harness/context.nix;
      };

      devShells = forEachSupportedSystem (
        { pkgs }:
        let
          tools = playbookPackages pkgs;
        in
        {
          default = pkgs.mkShell {
            packages = [
              pkgs.python314
            ]
            ++ nixpkgs.lib.optionals (tools != { }) [
              tools.langfuse
              tools.playbook-lint
              tools.playbook-lsp
              tools.playbook-roots
              tools.project
              pkgs.python314Packages.vulture
            ]
            ++ nixpkgs.lib.optionals (tools != { }) (nativeLinters pkgs);
            shellHook = nixpkgs.lib.optionalString (tools != { }) ''
              export PYTHONPATH="$PWD/persona''${PYTHONPATH:+:$PYTHONPATH}"
              ${tools.playbook-skills}/bin/playbook-skills
              ${tools.playbook-rules}/bin/playbook-rules init bash javascript nix python
              ${tools.playbook-agents}/bin/playbook-agents init
            '';
          };
        }
        // nixpkgs.lib.optionalAttrs (tools != { }) {
          playbook = playbook.devShells.${pkgs.stdenv.hostPlatform.system};
        }
      );
    };
}
