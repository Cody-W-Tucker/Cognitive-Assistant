{
  pkgs,
  playbook,
  script,
  ...
}:
let
  check-skills = script {
    name = "check-skills";
    runtimeInputs = with pkgs; [
      coreutils
      gnugrep
    ];
    env = {
      PLAYBOOK_SKILLS = playbook.skillDirs;
      MODEL_INVOCABLE_SKILLS = toString playbook.modelInvocableSkills;
    };
    files = [ ./skills.sh ];
  };
in
pkgs.runCommandLocal "playbook-skills" { } ''
  ${check-skills}/bin/check-skills
  touch $out
''
