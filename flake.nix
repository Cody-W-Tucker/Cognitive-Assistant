{
  description = "Cognitive Assistant flake outputs and development environment";

  inputs = {
    nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1";
    playbook.url = "github:Cody-W-Tucker/dev-templates";
    playbook.inputs.llm-agents.inputs.nixpkgs.follows = "nixpkgs";
    playbook.inputs.nixpkgs.follows = "nixpkgs";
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
        "aarch64-darwin"
      ];
      forEachSupportedSystem =
        f:
        nixpkgs.lib.genAttrs supportedSystems (
          system:
          f {
            pkgs = nixpkgs.legacyPackages.${system};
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
        {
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
          interview = pkgs.writeShellApplication {
            name = "interview";
            runtimeInputs = [
              pkgs.python314
            ]
            ++ pkgs.lib.optional (playbookPackages pkgs != { }) (playbookPackages pkgs).langfuse;
            text = ''exec python -P ${self}/interview/cli.py "$@"'';
          };
          interview-opencode =
            let
              packages = self.packages.${pkgs.stdenv.hostPlatform.system};
            in
            pkgs.buildNpmPackage {
              pname = "interview-opencode";
              version = "1.0.0";
              src = ./persona/driver;
              nodejs = pkgs.nodejs_24;
              npmDeps = pkgs.importNpmLock { npmRoot = ./persona/driver; };
              npmConfigHook = pkgs.importNpmLock.npmConfigHook;
              npmFlags = [ "--ignore-scripts" ];
              dontNpmBuild = true;
              installPhase = ''
                runHook preInstall
                dir="$out/lib/interview-opencode"
                mkdir -p "$dir" "$out/bin" "$out/share/skills"
                cp -r node_modules interview-*.mjs "$dir/"
                substituteInPlace "$dir/interview-runtime.mjs" \
                  --replace-fail 'return "interview";' 'return "${packages.interview}/bin/interview";'
                echo 'export { default } from "./interview-plugin.mjs";' > "$dir/index.mjs"
                ln -s ${packages.interview}/bin/interview "$out/bin/interview"
                cp -r ${self}/.agents/skills/interview "$out/share/skills/"
                for skill in ${self}/.agents/skills/*-interview; do
                  consumer="$(basename "$skill" -interview)"
                  mkdir -p "$out/share/consumers/$consumer"
                  cp -r "$skill" "$out/share/consumers/$consumer/"
                done
                runHook postInstall
              '';
            };
          default = self.packages.${pkgs.stdenv.hostPlatform.system}.ca;
          langfuse-opencode = pkgs.buildNpmPackage {
            pname = "langfuse-opencode";
            version = "0.7.0";
            src = ./langfuse;
            nodejs = pkgs.nodejs_24;
            npmDeps = pkgs.importNpmLock { npmRoot = ./langfuse; };
            npmConfigHook = pkgs.importNpmLock.npmConfigHook;
            npmFlags = [
              "--ignore-scripts"
              "--legacy-peer-deps"
            ];
            dontNpmBuild = true;
            installPhase = ''
              runHook preInstall
              mkdir -p "$out/lib/langfuse-opencode"
              cp -r node_modules/@langfuse/opencode-observability-plugin/dist/. "$out/lib/langfuse-opencode/"
              cp node_modules/@langfuse/opencode-observability-plugin/package.json "$out/lib/langfuse-opencode/"
              cp node_modules/@langfuse/opencode-observability-plugin/LICENSE "$out/lib/langfuse-opencode/"
              cp versions.mjs "$out/lib/langfuse-opencode/"
              echo "${self.rev or "unknown"}" > "$out/lib/langfuse-opencode/CA_REVISION"
              node patch-opencode.mjs "$out/lib/langfuse-opencode"
              cp "$out/lib/langfuse-opencode/index.js" "$out/lib/langfuse-opencode/index.mjs"
              runHook postInstall
            '';
          };
          langfuse-pi = pkgs.buildNpmPackage {
            pname = "langfuse-pi";
            version = "0.1.2";
            src = ./langfuse;
            nodejs = pkgs.nodejs_24;
            npmDeps = pkgs.importNpmLock { npmRoot = ./langfuse; };
            npmConfigHook = pkgs.importNpmLock.npmConfigHook;
            npmFlags = [
              "--ignore-scripts"
              "--legacy-peer-deps"
            ];
            dontNpmBuild = true;
            installPhase = ''
              runHook preInstall
              dir="$out/lib/langfuse-pi"
              mkdir -p "$dir"
              cp -r node_modules/@langfuse/pi-observability-plugin/. "$dir/"
              mkdir -p "$dir/node_modules/@langfuse" "$dir/node_modules/@opentelemetry"
              cp -r node_modules/@langfuse/core node_modules/@langfuse/otel node_modules/@langfuse/tracing "$dir/node_modules/@langfuse/"
              cp -r node_modules/@opentelemetry/. "$dir/node_modules/@opentelemetry/"
              cp -r node_modules/@opentelemetry/exporter-trace-otlp-http/node_modules/@opentelemetry/otlp-exporter-base "$dir/node_modules/@opentelemetry/"
              node patch-pi.mjs "$dir"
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
            text = ''PYTHONPATH=${./langfuse} exec python -P -m experiment "$@"'';
          };
          ca-research = pkgs.writeShellApplication {
            name = "ca-research";
            runtimeInputs = [ pkgs.python314 ];
            text = ''PYTHONPATH=${./langfuse} exec python -P -m research "$@"'';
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
          inherit (playbookPackages pkgs) langfuse project;
          memory-observe = pkgs.writeShellApplication {
            name = "memory-observe";
            runtimeInputs = [
              pkgs.python314
              (playbookPackages pkgs).langfuse
            ];
            text = ''exec python -P ${./langfuse/memory.py} "$@"'';
          };
          mode-radar = pkgs.writeShellApplication {
            name = "mode-radar";
            runtimeInputs = [
              pkgs.python314
              (playbookPackages pkgs).langfuse
            ];
            text = ''exec python -P ${./langfuse/mode_radar.py} "$@"'';
          };
          turn-check = (playbookPackages pkgs).playbook-turn-check;
        }
      );

      checks = forEachSupportedSystem (
        { pkgs }:
        let
          tools = playbookPackages pkgs;
        in
        {
          otel =
            let
              otelConfig = (import ./harness/otel.nix { endpoint = "https://langfuse.example.com"; }) {
                inherit pkgs;
              };
              configFile = pkgs.writeText "otel-collector.json" (
                builtins.toJSON otelConfig.services.opentelemetry-collector.settings
              );
            in
            pkgs.runCommandLocal "otel-config-check"
              {
                nativeBuildInputs = [ pkgs.opentelemetry-collector-contrib ];
              }
              ''
                LANGFUSE_OTEL_AUTH=dGVzdDp0ZXN0 otelcol-contrib validate --config=${configFile}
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

      formatter = forEachSupportedSystem ({ pkgs }: pkgs.nixfmt-tree);

      lib = {
        interviewOpenCode =
          {
            system,
            consumers ? [ ],
          }:
          let
            bundle = self.packages.${system}.interview-opencode;
          in
          {
            plugins = [ "${bundle}/lib/interview-opencode" ];
            skills = [ "${bundle}/share/skills" ] ++ map (name: "${bundle}/share/consumers/${name}") consumers;
          };
        harness = import ./harness;
        layaClassifiers = import ./langfuse/laya-classifier.nix;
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
              self.packages.${pkgs.stdenv.hostPlatform.system}.ca-research
              self.packages.${pkgs.stdenv.hostPlatform.system}.interview
            ]
            ++ nixpkgs.lib.optionals (tools != { }) [
              tools.langfuse
              tools.playbook-tools
              pkgs.python314Packages.vulture
            ]
            ++ nixpkgs.lib.optionals (tools != { }) (nativeLinters pkgs);
            shellHook = nixpkgs.lib.optionalString (tools != { }) ''
              export PYTHONPATH="$PWD/persona''${PYTHONPATH:+:$PYTHONPATH}"
              ${tools.playbook-open}/bin/playbook-open bash javascript nix python
            '';
          };
        }
      );
    };
}
