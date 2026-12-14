{
  config,
  inputs,
  pkgs,
  ...
}:
{
  programs.antigravity-cli = {
    enable = true;
    package = inputs.llm-agents.packages.${pkgs.stdenv.hostPlatform.system}.antigravity-cli;
    enableMcpIntegration = true;
    mutableSettings = true;
    inherit (config.codyos.harness) skills;
  };
}
