{
  description = "Cognitive Assistant flake outputs and development environment";

  inputs = {
    nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1";
    playbook.url = "github:Cody-W-Tucker/dev-templates";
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
          interview = pkgs.writeShellApplication {
            name = "interview";
            runtimeInputs =
              [ pkgs.python314 ]
              ++ pkgs.lib.optional (playbookPackages pkgs != { }) (playbookPackages pkgs).langfuse;
            text = ''
              export PYTHONPATH=${self}/interview
              exec python -P ${self}/interview/cli.py "$@"
            '';
          };
          interview-opencode =
            let
              packages = self.packages.${pkgs.stdenv.hostPlatform.system};
            in
            packages.ca-workflow.overrideAttrs (_: {
              pname = "interview-opencode";
              installPhase = ''
                runHook preInstall
                dir="$out/lib/interview-opencode"
                mkdir -p "$dir" "$out/bin" "$out/share/skills"
                cp -r node_modules interview-*.mjs "$dir/"
                substituteInPlace "$dir/interview-runtime.mjs" \
                  --replace-fail 'return "interview";' 'return "${packages.interview}/bin/interview";'
                echo 'export { default } from "./interview-plugin.mjs";' > "$dir/index.mjs"
                ln -s ${packages.interview}/bin/interview "$out/bin/interview"
                for skill in interview persona-interview alignment-interview; do
                  cp -r "${self}/.agents/skills/$skill" "$out/share/skills/"
                done
                runHook postInstall
              '';
            });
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
              echo "${self.rev or "unknown"}" > "$out/lib/langfuse-opencode/CA_REVISION"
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
          interview =
            let
              bundle = self.packages.${pkgs.stdenv.hostPlatform.system}.interview-opencode;
            in
            pkgs.runCommandLocal "interview-discovery-check"
              {
                nativeBuildInputs = [
                  bundle
                  pkgs.jq
                  pkgs.nodejs_24
                ];
              }
              ''
                export CA_HOME="$TMPDIR/state"
                interview schema > schema.json
                for prefix in interview persona alignment; do
                  jq -e --arg prefix "$prefix" '
                    any(keys[]; startswith($prefix + "_"))
                  ' schema.json > /dev/null
                done
                node --input-type=module <<'JS'
                import plugin from "${bundle}/lib/interview-opencode/index.mjs";
                import { createInterviewService } from "${bundle}/lib/interview-opencode/interview-runtime.mjs";
                if (typeof plugin.setup !== "function") throw Error("Missing plugin setup");
                const service = createInterviewService({ cwd: process.cwd() });
                const { value } = await service.execute({ code: `
                  const record = await tools.interview_start({ title: "Brand", bounds: { max_questions: 1 } });
                  return (await tools.interview_close({ interview_id: record.id, outcome: "completed" })).outcome;
                ` });
                if (value !== "completed") throw Error("Interview did not close");
                JS
                touch "$out"
              '';
          langfuse =
            pkgs.runCommandLocal "langfuse-discovery-check"
              {
                HARNESS_PROMPTS = builtins.toJSON (import ./harness/context.nix ./langfuse/fixture);
                HARNESS_PROMPTS_HARNESS = builtins.toJSON (import ./harness/context.nix ./langfuse/fixture-harness);
                HARNESS_PROMPTS_DIRECT = builtins.toJSON (
                  import ./harness/context.nix ./langfuse/fixture-harness/harness
                );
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
                python -m unittest discover -s source/langfuse
                python source/langfuse/check-memory.py source/langfuse/memory.py
                python source/langfuse/check-hermes.py
                node source/langfuse/check-versions.mjs source/langfuse/versions.mjs
                node source/langfuse/check-plugin.mjs ${
                  self.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-opencode
                }/lib/langfuse-opencode
                touch "$out"
              '';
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

      formatter = forEachSupportedSystem ({ pkgs }: pkgs.nixfmt);

      lib = {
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
