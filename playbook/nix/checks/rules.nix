{
  pkgs,
  playbook-comments,
  playbook-fit,
  playbook-lint,
  playbook-rules,
  script,
  ...
}:
let
  check-rules = script {
    name = "check-rules";
    runtimeInputs = with pkgs; [
      ast-grep
      coreutils
      findutils
      gawk
      git
      gnused
      jq
      playbook-comments
      playbook-fit
      playbook-lint
      playbook-rules
    ];
    env.PLAYBOOK_CHECKS = "${../../checks}";
    files = [
      ../../scripts/lib/rules.sh
      ./rules.sh
    ];
  };
in
pkgs.runCommandLocal "playbook-rules" { } ''
  ${check-rules}/bin/check-rules
  touch $out
''
