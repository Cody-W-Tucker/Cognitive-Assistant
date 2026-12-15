{ lib, pkgs, ... }:
{
  programs = {
    zsh.shellAliases.op = "opencode";
    opencode = {
      enable = true;
      enableMcpIntegration = true;
      mutableSettings = true;
      tui = lib.mkForce { };
      cli.theme = {
        name = "stylix";
        mode = "system";
      };
      settings = {
        autoupdate = false;
        small_model = "opencode-go/deepseek-v4.1-flash";
        agents = {
          explore.model = "openai/gpt-6-luna";
          general.model = "opencode-go/deepseek-v4.1-flash";
        };
        formatter = true;
        default_agent = "build";
        permission.external_directory = {
          "/nix/store" = "allow";
          "/nix/store/**" = "allow";
        };
        lsp.nix = {
          command = [
            "${lib.getExe pkgs.nixd}"
            "--config=${builtins.toJSON { formatting.command = [ (lib.getExe pkgs.nixfmt) ]; }}"
          ];
          extensions = [ ".nix" ];
        };
      };
    };
  };
}
