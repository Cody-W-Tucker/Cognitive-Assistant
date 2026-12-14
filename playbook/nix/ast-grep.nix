{ pkgs, playbook }:
{
  env = {
    PLAYBOOK_RULES = "${playbook.rules}";
    PLAYBOOK_EMPTY_SGCONFIG = "${pkgs.writeText "playbook-empty-sgconfig.yml" "ruleDirs: []\n"}";
    PLAYBOOK_SGCONFIG = "${pkgs.writeText "playbook-sgconfig.yml" ''
      ruleDirs:
        - ${playbook.rules}
    ''}";
  };
  runtimeInputs = with pkgs; [
    ast-grep
    coreutils
    diffutils
    findutils
    gawk
    git
    gnugrep
    gnused
  ];
  files = [
    ../scripts/lib/rules.sh
    ../scripts/lib/sgconfig.sh
  ];
}
