{
  pkgs,
  playbook,
  script,
  ...
}:
script {
  name = "playbook-rules";
  runtimeInputs = with pkgs; [
    coreutils
    diffutils
    findutils
    gawk
    git
    gnugrep
    gnused
    util-linux
  ];
  env = {
    PLAYBOOK_RULES = "${playbook.rules}";
    PLAYBOOK_TESTS = "${playbook.tests}";
  };
  files = [
    ../../scripts/lib/rules.sh
    ../../scripts/lib/languages.sh
    ../../scripts/rules.sh
  ];
}
