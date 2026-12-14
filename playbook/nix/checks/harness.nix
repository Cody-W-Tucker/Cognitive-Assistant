{
  pkgs,
  playbook-harness,
  ...
}:
pkgs.runCommandLocal "playbook-harness-turn"
  {
    nativeBuildInputs = [
      pkgs.git
      pkgs.jq
    ];
  }
  ''
    bash ${./harness.sh} ${pkgs.lib.getExe playbook-harness}
    touch "$out"
  ''
