{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  inherit (pkgs.stdenv.hostPlatform) system;
  browse = inputs.llm-agents.packages.${system}.opencode-browse;
in
{
  home.packages = [
    inputs.opencode-rune.packages.${system}.default
    browse
  ];
  programs.opencode.settings.mcp.servers.browse = {
    type = "local";
    command = [
      (lib.getExe browse)
      "mcp"
    ];
  };
}
