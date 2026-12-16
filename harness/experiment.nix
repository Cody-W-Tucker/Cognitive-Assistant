records:
{ inputs, pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellApplication {
      name = "experiment";
      text = ''
        export CA_REPO="''${CA_REPO:-${records}}"
        exec ${inputs.cognitive-assistant.packages.${pkgs.stdenv.hostPlatform.system}.experiment}/bin/experiment "$@"
      '';
    })
  ];
  codyos.harness.skills.experiment = ./skills/experiment/SKILL.md;
}
