{
  packages,
  llmAgents,
  playbook,
}:
{
  config,
  lib,
  options,
  pkgs,
  ...
}:
let
  cfg = config.programs.playbook;
  system = pkgs.stdenv.hostPlatform.system;
  agents = llmAgents.${system};
  harness = packages.${system}.playbook-harness;
  bin = lib.getExe harness;
  agentShell = lib.getExe packages.${system}.playbook-agent-shell;
  languages = {
    nix = "nix";
    sh = "shellscript";
    bash = "shellscript";
    ts = "typescript";
    mts = "typescript";
    cts = "typescript";
    tsx = "typescriptreact";
    js = "javascript";
    mjs = "javascript";
    cjs = "javascript";
    jsx = "javascriptreact";
    py = "python";
    go = "go";
    rs = "rust";
    ex = "elixir";
    exs = "elixir";
    rb = "ruby";
    java = "java";
    kt = "kotlin";
    c = "c";
    h = "c";
    cc = "cpp";
    cpp = "cpp";
    hpp = "cpp";
    lua = "lua";
  };
  extensionToLanguage = lib.mapAttrs' (ext: lib.nameValuePair ".${ext}") languages;
  server = {
    command = bin;
    args = [ "lsp" ];
  };
  stopHook = format: {
    Stop = [
      {
        hooks = [
          {
            type = "command";
            command = "${bin} turn --hook=${format}";
            timeout = 300;
          }
        ];
      }
    ];
  };
  plugin = file: pkgs.replaceVars file { harness = bin; };
  has = name: options.programs ? ${name};
  enabled = name: has name && config.programs.${name}.enable;
  claudePlugin = pkgs.linkFarm "playbook-claude-plugin" {
    ".claude-plugin/plugin.json" = pkgs.writers.writeJSON "plugin.json" {
      name = "playbook";
      version = "1.0.0";
      description = "Reports the project's ast-grep rules as diagnostics while the agent edits.";
      author.name = "playbook";
    };
    ".lsp.json" = pkgs.writers.writeJSON "lsp.json" {
      playbook = server // {
        inherit extensionToLanguage;
      };
    };
  };
in
{
  options.programs.playbook = {
    enable = lib.mkEnableOption "the playbook in every coding agent harness: the project's end-of-turn check and its ast-grep rules as language server diagnostics";
    grok = lib.mkEnableOption "the language server in Grok, which Home Manager has no module to detect";
    skills = lib.mkOption {
      type = lib.types.attrsOf lib.types.path;
      readOnly = true;
      description = "Every skill the playbook loop runs on, by skill directory name: the playbook's own, `no-mistakes` for the pipeline `project ship` submits to, and `vision` for the Vision section of `STRATEGY.md`. The harness configuration installs them.";
      default = playbook.skills // {
        no-mistakes = "${agents.no-mistakes.src}/skills/no-mistakes";
        vision = "${
          pkgs.fetchFromGitHub {
            owner = "kunchenguid";
            repo = "vision";
            rev = "acf4d656188e55ce9633774e4d0c848e9ae49a02";
            hash = "sha256-nHweNF9lUhwbeC58XBSlgGfbVGZvJTfRoNAO/vLdkoQ=";
          }
        }/skills/vision";
      };
    };
    shell = lib.mkEnableOption "the agent shell in Claude Code, OpenCode and Pi: each command runs in the playbook's baseline runtime with the project flake's default dev shell, never its .envrc, loaded on top, so the dev shell carries only what the project adds";
  };

  config = lib.mkIf cfg.enable (
    lib.mkMerge [
      {
        home.packages = [
          harness
          agents.no-mistakes
          packages.${system}.backpass
        ];
      }
      (lib.mkIf (config.nix.package != null) {
        nix.settings = {
          extra-substituters = [ "https://cache.numtide.com" ];
          extra-trusted-public-keys = [
            "niks3.numtide.com-1:DTx8wZduET09hRmMtKdQDxNNthLQETkc/yaX7M4qK0g="
          ];
        };
      })
      (lib.optionalAttrs (has "claude-code") {
        programs.claude-code = lib.mkIf (enabled "claude-code") {
          settings = {
            hooks = stopHook "claude";
            env = lib.mkIf cfg.shell { CLAUDE_CODE_SHELL = agentShell; };
          };
          plugins.playbook = claudePlugin;
        };
      })
      (lib.optionalAttrs (has "codex") {
        programs.codex = lib.mkIf (enabled "codex") {
          hooks = stopHook "claude";
        };
      })
      (lib.optionalAttrs (has "opencode") (
        lib.mkIf (enabled "opencode") {
          programs.opencode.settings = {
            lsp.playbook = {
              command = [ server.command ] ++ server.args;
              extensions = lib.attrNames extensionToLanguage;
            };
            shell = lib.mkIf cfg.shell agentShell;
          };
          xdg.configFile."opencode/plugins/playbook.js".source = plugin ./opencode.js;
        }
      ))
      (lib.optionalAttrs (has "pi-coding-agent") (
        lib.mkIf (enabled "pi-coding-agent") {
          programs.pi-coding-agent.settings = {
            packages = [ "npm:pi-lsp@0.1.8" ];
            shellPath = lib.mkIf cfg.shell agentShell;
          };
          home.file = {
            "${config.programs.pi-coding-agent.configDir}/extensions/playbook.js".source = plugin ./pi.js;
            "${config.programs.pi-coding-agent.configDir}/lsp.json".text = builtins.toJSON {
              version = 1;
              servers = [
                {
                  id = "playbook";
                  enabled = true;
                  include = map (ext: "**/*.${ext}") (lib.attrNames languages);
                  rootMarkers = [ ".git" ];
                  bin = server.command;
                  inherit (server) args;
                  cwd = "{root}";
                  languageIdByExtension = extensionToLanguage;
                }
              ];
            };
          };
        }
      ))
      (lib.optionalAttrs (has "antigravity-cli") (
        lib.mkIf (enabled "antigravity-cli") {
          home.file.".gemini/config/hooks.json".text = builtins.toJSON {
            playbook = stopHook "antigravity";
          };
        }
      ))
      (lib.mkIf cfg.grok {
        home.file.".grok/lsp.json".text = builtins.toJSON {
          playbook = server // {
            inherit extensionToLanguage;
          };
        };
      })
    ]
  );
}
