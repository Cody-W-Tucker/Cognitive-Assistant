{
  pkgs,
  iets,
  script,
  ...
}:
script {
  name = "playbook-turn-check";
  runtimeInputs = with pkgs; [
    coreutils
    gawk
    git
    gnugrep
    gnused
    jq
  ];
  env = {
    PLAYBOOK_IETS = pkgs.lib.optionalString (iets != null) (pkgs.lib.getExe' iets "iets");
  };
  files = [ ../../scripts/turn-check.sh ];
}
