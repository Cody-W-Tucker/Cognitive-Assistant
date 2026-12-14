{
  pkgs,
  playbook,
  script,
  ...
}:
script {
  name = "playbook-integrations";
  runtimeInputs = with pkgs; [
    coreutils
    jq
    util-linux
  ];
  env.PLAYBOOK_INTEGRATIONS = playbook.integrations;
  files = [
    ../../scripts/lib/integrations.sh
    ../../scripts/integrations.sh
  ];
}
