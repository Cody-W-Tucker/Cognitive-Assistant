{ packages }:
{
  pkgs,
  steps ? [ ],
}:
let
  playbook = packages.${pkgs.stdenv.hostPlatform.system};
in
pkgs.writeShellApplication {
  name = "turn-check";
  bashOptions = [
    "errexit"
    "pipefail"
  ];
  runtimeEnv = {
    PLAYBOOK_TURN_CHECK = pkgs.lib.getExe playbook.playbook-turn-check;
    TURN_CHECK_STEPS = toString (map pkgs.lib.getExe steps);
  };
  text = builtins.readFile ../scripts/turn-steps.sh;
}
