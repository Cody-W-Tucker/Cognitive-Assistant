{
  pkgs,
  playbook,
  script,
  ...
}:
script {
  name = "playbook-fit";
  runtimeInputs = with pkgs; [
    coreutils
    findutils
    gawk
    git
    gnugrep
    gnused
  ];
  env = {
    PLAYBOOK_RULES = "${playbook.rules}";
    PLAYBOOK_TESTS = "${playbook.tests}";
  };
  files = [
    ../../scripts/lib/rules.sh
    ../../scripts/lib/languages.sh
    ../../scripts/fit.sh
  ];
}
