{
  pkgs,
  script,
  ...
}:
script {
  name = "playbook-roots";
  runtimeInputs = with pkgs; [
    coreutils
    findutils
    gawk
    git
    gnugrep
    gnused
    jq
  ];
  env = {
    PLAYBOOK_ROOTS_NIX = "${../roots.nix}";
    PLAYBOOK_NEEDS_TREE = "${../needs-tree.jq}";
  };
  files = [
    ../../scripts/lib/roots.sh
    ../../scripts/roots.sh
  ];
}
