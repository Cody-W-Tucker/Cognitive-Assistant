{ inputs, pkgs, ... }:
let
  prompts = import ./context.nix;
  llmPkgs = inputs.llm-agents.packages.${pkgs.stdenv.hostPlatform.system};
in
{
  home.packages = with llmPkgs; [
    grok
    tuicr
    gnhf
  ];

  codyos.harness.skills = {
    gnhf = "${llmPkgs.gnhf}/lib/node_modules/gnhf/skills/gnhf";
  };

  xdg.configFile."tuicr/config.toml".source = ./tuicr.toml;

  programs = {
    opencode.context = prompts.opencode;
    pi-coding-agent.context = prompts.managed-shell;
    claude-code = {
      enable = true;
      enableMcpIntegration = true;
      mutableSettings = true;
      context = prompts.opencode;
      settings = {
        syncClaudeAiSkills = false;
      };
    };
    codex = {
      enable = true;
      enableMcpIntegration = true;
      mutableSettings = true;
      context = prompts.minimal-shell;
    };
    antigravity-cli.context.AGENTS = prompts.minimal-shell;
  };
}
