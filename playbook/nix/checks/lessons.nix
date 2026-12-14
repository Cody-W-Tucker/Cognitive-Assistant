{
  pkgs,
  playbook-lessons,
  ...
}:
pkgs.runCommandLocal "playbook-lessons" { } ''
  ${pkgs.lib.getExe playbook-lessons} check
  touch $out
''
