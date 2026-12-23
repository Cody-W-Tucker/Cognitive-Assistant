claudePackage:
{ inputs, pkgs, ... }:
{
  programs = {
    opencode.settings.plugins = [
      "${
        inputs.cognitive-assistant.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-opencode
      }/lib/langfuse-opencode"
    ];
    pi-coding-agent = {
      settings.packages = [
        "${
          inputs.cognitive-assistant.packages.${pkgs.stdenv.hostPlatform.system}.langfuse-pi
        }/lib/langfuse-pi"
      ];
      extraPackages = [ pkgs.nodejs ];
    };
    claude-code = {
      settings.env.CC_LANGFUSE_CAPTURE_IMAGES = "false";
      plugins.langfuse-observability = claudePackage;
    };
  };
}
