{
  pkgs,
  playbook-rules,
  playbook,
  script,
  ...
}:
script {
  name = "playbook-doctor";
  runtimeInputs = with pkgs; [
    coreutils
    findutils
    gawk
    git
    gnugrep
    gnused
    jq
    nix
    playbook-rules
  ];
  env = {
    PLAYBOOK_RULES = "${playbook.rules}";
    PLAYBOOK_INTEGRATIONS = playbook.integrations;
  };
  files = [
    ../../scripts/lib/rules.sh
    ../../scripts/lib/languages.sh
    ../../scripts/lib/integrations.sh
    ../../scripts/doctor.sh
  ];
}
