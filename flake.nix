{
  description = "Cognitive Assistant flake outputs and development environment";

  inputs = {
    nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1.*.tar.gz";
    playbook = {
      url = "github:Cody-W-Tucker/dev-templates";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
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
            pkgs = import nixpkgs { inherit system; };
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
          memory = ./workspaces/skills/tools/memory/SKILL.md;
          tasks = ./workspaces/skills/tools/tasks/SKILL.md;
        };
      };
    in
    {
      packages = forEachSupportedSystem (
        { pkgs }:
        let
        in
        {
          ca = pkgs.writeShellApplication {
            name = "ca";
            runtimeInputs = [
              pkgs.python314
            ];
            text = ''
              export PYTHONPATH=${self}
              exec python -P -m core "$@"
            '';
          };
          ca-workflow = pkgs.buildNpmPackage {
            pname = "ca-workflow";
            version = "1.0.0";
            src = ./workflow;
            nodejs = pkgs.nodejs_24;
            npmDeps = pkgs.importNpmLock { npmRoot = ./workflow; };
            npmConfigHook = pkgs.importNpmLock.npmConfigHook;
            npmFlags = [ "--ignore-scripts" ];
            dontNpmBuild = true;
            makeWrapperArgs = [
              "--set CA_WORKFLOW_CORE ${self}"
              "--prefix PATH : ${pkgs.python314}/bin"
            ];
          };
          default = self.packages.${pkgs.stdenv.hostPlatform.system}.ca;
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
              pkgs.python314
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
