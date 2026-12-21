records:
{
  inputs,
  pkgs,
  ...
}:
{
  config.home = {
    packages = [
      inputs.cognitive-assistant.packages.${pkgs.stdenv.hostPlatform.system}.ca-research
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
  };
}
