{
  pkgs,
  playbook-replay,
  ...
}:
pkgs.runCommandLocal "playbook-replay"
  {
    nativeBuildInputs = with pkgs; [
      coreutils
      diffutils
      gawk
      git
      jq
      sqlite
    ];
  }
  ''
    bash ${./replay.sh} ${pkgs.lib.getExe playbook-replay}
    touch "$out"
  ''
