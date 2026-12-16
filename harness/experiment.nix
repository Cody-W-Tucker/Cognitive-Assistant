records:
{
  inputs,
  lib,
  options,
  pkgs,
  ...
}:
{
  config.home = {
    packages = [
      (pkgs.writeShellApplication {
        name = "experiment";
        text = ''
          export CA_REPO="''${CA_REPO:-${records}}"
          exec ${
            inputs.cognitive-assistant.packages.${pkgs.stdenv.hostPlatform.system}.experiment
          }/bin/experiment "$@"
        '';
      })
    ];
    file.".agents/skills/experiment".source = ./skills/experiment;
    file.".agents/skills/research".source = ./skills/research;
  };

  config.programs = lib.optionalAttrs (options ? programs.claude-code.skills) {
    claude-code.skills.experiment = ./skills/experiment/SKILL.md;
    claude-code.skills.research = ./skills/research;
  };
}
