{
  description = "Cognitive Assistant flake outputs and development environment";

  inputs = {
    nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1.*.tar.gz";
    llm-agents.url = "github:numtide/llm-agents.nix";
    ai-data-extractor.url = "github:Cody-W-Tucker/ai-data-extraction";
    playbook = {
      url = "github:Cody-W-Tucker/dev-templates";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      llm-agents,
      ai-data-extractor,
      playbook,
    }:
    let
      supportedSystems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forEachSupportedSystem =
        f:
        nixpkgs.lib.genAttrs supportedSystems (
          system:
          f {
            pkgs = import nixpkgs {
              inherit system;
              overlays = [ llm-agents.overlays.shared-nixpkgs ];
            };
          }
        );
      playbookPackages = pkgs: playbook.packages.${pkgs.stdenv.hostPlatform.system} or { };
      asciiCheck =
        pkgs:
        pkgs.writeShellApplication {
          name = "check-ascii";
          runtimeInputs = [ pkgs.python314 ];
          text = ''exec python ${./checks/ascii.py}'';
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
          runtimeInputs = nativeLinters pkgs ++ (with pkgs; [ git findutils ]);
          text = builtins.readFile ./checks/native-lint.sh;
        };
      mkLayerExports = workspaceDir: {
        humanProfile = workspaceDir + "/artifacts/human_profile.md";
      };

      skillsDir = ./workspaces/skills;
      skillCategories = builtins.attrNames (
        nixpkgs.lib.filterAttrs (_: fileType: fileType == "directory") (builtins.readDir skillsDir)
      );
      skillNamesByCategory = nixpkgs.lib.genAttrs skillCategories (
        category:
        builtins.attrNames (
          nixpkgs.lib.filterAttrs (_: fileType: fileType == "directory") (
            builtins.readDir (skillsDir + "/${category}")
          )
        )
      );
      skillEntries = builtins.concatLists (
        map (
          category:
          map (name: {
            inherit category name;
            path = skillsDir + "/${category}/${name}/SKILL.md";
          }) skillNamesByCategory.${category}
        ) skillCategories
      );
      skillsByName = builtins.listToAttrs (
        map (entry: {
          inherit (entry) name;
          value = builtins.readFile entry.path;
        }) skillEntries
      );

      existential = mkLayerExports ./workspaces/existential;
      operational = (mkLayerExports ./workspaces/operational) // {
        toolSpecs = {
          memory = ./workspaces/operational/artifacts/tool_specs/memory.md;
          tasks = ./workspaces/operational/artifacts/tool_specs/tasks.md;
        };
      };
    in
    {
      packages = forEachSupportedSystem (
        { pkgs }:
        let
          caPython = pkgs.python314.withPackages (python-pkgs: [ python-pkgs.python-dotenv ]);
        in
        {
          langfuse-review-queue = pkgs.writeShellApplication {
            name = "langfuse-review-queue";
            runtimeInputs = [ pkgs.python314 ];
            text = ''
              export PYTHONPATH=${self}
              exec python -P -m core review-queue "$@"
            '';
          };
          ca = pkgs.writeShellApplication {
            name = "ca";
            runtimeInputs = [
              caPython
            ];
            text = ''
              export PYTHONPATH=${self}
              exec python -P -m core "$@"
            '';
          };
          ai-data-extractor = ai-data-extractor.packages.${pkgs.stdenv.hostPlatform.system}.default;
          default = self.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-review-queue;
        }
        // nixpkgs.lib.optionalAttrs (playbookPackages pkgs != { }) {
          turn-check = (playbookPackages pkgs).playbook-turn-check;
        }
      );

      checks = nixpkgs.lib.filterAttrs (_: checks: checks != { }) (
        forEachSupportedSystem (
          { pkgs }:
          let
            tools = playbookPackages pkgs;
          in
          nixpkgs.lib.optionalAttrs (tools != { }) {
            lint = pkgs.runCommandLocal "playbook-lint-check" {
              nativeBuildInputs = [
                tools.playbook-lint
                (asciiCheck pkgs)
                (nativeLint pkgs)
              ];
            } ''
              cd ${self}
              playbook-lint
              check-ascii
              check-native-lint
              touch "$out"
            '';
          }
        )
      );

      nixosModules.langfuse-review-queue =
        {
          config,
          lib,
          pkgs,
          ...
        }:
        let
          cfg = config.services.langfuse-review-queue;
        in
        {
          options.services.langfuse-review-queue = {
            enable = lib.mkEnableOption "Langfuse review queue refill";
            package = lib.mkOption {
              type = lib.types.package;
              default = self.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-review-queue;
            };
            baseUrl = lib.mkOption {
              type = lib.types.str;
              default = "https://cloud.langfuse.com";
            };
            environmentFile = lib.mkOption {
              type = lib.types.path;
              description = "File containing Langfuse credentials.";
            };
            timerConfig = lib.mkOption {
              type = lib.types.attrs;
              default = {
                OnCalendar = "*-*-* 07:00:00 America/Chicago";
                Persistent = true;
              };
            };
          };
          config = lib.mkIf cfg.enable {
            systemd.services.langfuse-review-queue = {
              description = "Refill Langfuse CA routing review queue";
              serviceConfig = {
                ExecStart = "${cfg.package}/bin/langfuse-review-queue";
                EnvironmentFile = cfg.environmentFile;
                Type = "oneshot";
              };
              environment.LANGFUSE_BASE_URL = cfg.baseUrl;
            };
            systemd.timers.langfuse-review-queue = {
              wantedBy = [ "timers.target" ];
              inherit (cfg) timerConfig;
            };
          };
        };

      lib = {
        artifacts = {
          alignment = {
            spec = ./workspaces/alignment/artifacts/alignment_spec.md;
            translationLayer = ./workspaces/alignment/artifacts/SOUL.md;
            interactionPosture = ./workspaces/alignment/artifacts/INTERACTION_POSTURE.md;
          };
          inherit existential operational;
          skills = {
            names = builtins.attrNames skillsByName;
            files = skillsByName;
            categorized = skillsDir;
          };
        };
      };

      devShells = forEachSupportedSystem (
        { pkgs }:
        let
          tools = playbookPackages pkgs;
        in
        {
          default = pkgs.mkShell {
            packages = [
              (pkgs.python314.withPackages (
                python-pkgs: with python-pkgs; [
                  python-dotenv
                  anthropic
                  pandas
                  openai
                ]
              ))
              (pkgs.llm-agents.qmd.override {
                vulkanSupport = false;
                cudaSupport = false;
              })
              self.packages.${pkgs.stdenv.hostPlatform.system}.ai-data-extractor
            ]
            ++ nixpkgs.lib.optionals (tools != { }) [
              tools.playbook-lint
              tools.playbook-lsp
              tools.playbook-roots
              tools.project
              pkgs.python314Packages.vulture
            ]
            ++ nixpkgs.lib.optionals (tools != { }) (nativeLinters pkgs);
            shellHook = nixpkgs.lib.optionalString (tools != { }) ''
              ${tools.playbook-skills}/bin/playbook-skills
              ${tools.playbook-rules}/bin/playbook-rules init bash nix python
              ${tools.playbook-agents}/bin/playbook-agents init
            '';
          };
        }
      );
    };
}
