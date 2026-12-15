{
  pkgs,
  playbook,
  script,
  ...
}:
script {
  name = "playbook-skills";
  runtimeInputs = with pkgs; [
    coreutils
    findutils
    git
  ];
  env = {
    PLAYBOOK_SKILLS = playbook.skillDirs;
    PLAYBOOK_INTEGRATION_SKILLS = playbook.integrationSkills;
  };
  files = [ ../../scripts/skills.sh ];
}
