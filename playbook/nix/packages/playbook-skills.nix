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
    gnugrep
    jq
  ];
  env = {
    PLAYBOOK_SKILLS = playbook.skillDirs;
    PLAYBOOK_INTEGRATIONS = playbook.integrations;
  };
  files = [
    ../../scripts/lib/integrations.sh
    ../../scripts/skills.sh
  ];
}
