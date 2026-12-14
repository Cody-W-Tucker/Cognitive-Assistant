{
  pkgs,
  playbook-agent-shell,
  ...
}:
pkgs.runCommandLocal "playbook-agent-shell"
  {
    nativeBuildInputs = [
      pkgs.coreutils
      pkgs.git
    ];
  }
  ''
    bash ${./agent-shell.sh} ${pkgs.lib.getExe playbook-agent-shell}
    touch "$out"
  ''
