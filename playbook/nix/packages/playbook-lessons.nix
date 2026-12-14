{
  pkgs,
  playbook,
  script,
  ...
}:
script {
  name = "playbook-lessons";
  runtimeInputs = with pkgs; [
    coreutils
    jq
    util-linux
  ];
  env.PLAYBOOK_LESSONS = playbook.lessons;
  files = [ ../../scripts/lessons.sh ];
}
