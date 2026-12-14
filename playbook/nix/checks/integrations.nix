{
  pkgs,
  ghost,
  langfuse,
  tear,
  playbook-integrations,
  playbook-skills,
  ...
}:
pkgs.runCommandLocal "playbook-integrations"
  {
    nativeBuildInputs = [
      pkgs.coreutils
      pkgs.git
      pkgs.gnugrep
    ];
  }
  ''
    ${pkgs.lib.getExe playbook-integrations} check
    bash ${./integrations.sh} ${pkgs.lib.getExe playbook-skills} ${pkgs.lib.getExe playbook-integrations} ${ghost} ${langfuse} ${tear}
    touch "$out"
  ''
