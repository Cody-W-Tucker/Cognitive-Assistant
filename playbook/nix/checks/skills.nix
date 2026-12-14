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
      gawk
      jq
      yq-go
    ];
    env = {
      PLAYBOOK_SKILLS = playbook.skillDirs;
      MODEL_INVOCABLE_SKILLS = toString playbook.modelInvocableSkills;
    };
    files = [
      ../../scripts/lib/frontmatter.sh
      ./skills.sh
    ];
  };
in
pkgs.runCommandLocal "playbook-skills" { } ''
  ${check-skills}/bin/check-skills
  touch $out
''
