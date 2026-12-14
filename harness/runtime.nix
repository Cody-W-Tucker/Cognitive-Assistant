{
  config,
  inputs,
  lib,
  pkgs,
  ...
}:
let
  llmPkgs = inputs.llm-agents.packages.${pkgs.stdenv.hostPlatform.system};
  inherit (llmPkgs) rtk;
  inherit (config.codyos.harness) agentEnvFiles;
  withAgentEnv =
    package:
    if agentEnvFiles == [ ] then
      package
    else
      pkgs.symlinkJoin {
        name = "${lib.getName package}-${lib.getVersion package}";
        paths = [ package ];
        inherit (package) meta;
        postBuild = ''
          rm "$out/bin/${package.meta.mainProgram}"
          cat > "$out/bin/${package.meta.mainProgram}" <<'EOF'
          #!${pkgs.runtimeShell}
          set -a
          ${lib.concatMapStrings (file: ''
            if [ -r "${file}" ]; then . "${file}"; fi
          '') agentEnvFiles}
          set +a
          exec ${lib.getExe package} "$@"
          EOF
          chmod +x "$out/bin/${package.meta.mainProgram}"
        '';
      };
in
{
  options.codyos.harness.agentEnvFiles = lib.mkOption {
    type = lib.types.listOf lib.types.str;
    default = [ ];
    description = "Environment files sourced by OpenCode, Claude Code and Pi, and by nothing else.";
  };

  config = {
    home.packages = [ rtk ];
    xdg.configFile."opencode/plugins/rtk.ts".source = "${rtk}/libexec/rtk/hooks/opencode/rtk.ts";

    programs = {
      opencode.package = withAgentEnv pkgs.unstable.opencode;
      claude-code = {
        package = withAgentEnv llmPkgs.claude-code;
        settings.hooks.PreToolUse = [
          {
            matcher = "Bash";
            hooks = [
              {
                type = "command";
                command = "${rtk}/libexec/rtk/hooks/claude/rtk-rewrite.sh";
              }
            ];
          }
        ];
      };
      pi-coding-agent.package = withAgentEnv llmPkgs.pi;
    };
  };
}
