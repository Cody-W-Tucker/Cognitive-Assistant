{
  pkgs,
  script,
  ...
}:
script {
  name = "playbook-agents";
  runtimeInputs = [
    pkgs.coreutils
    pkgs.gawk
    pkgs.gnugrep
    pkgs.git
  ];
  env.PLAYBOOK_AGENTS = "${../../starter/agents/AGENTS.md}";
  files = [ ../../scripts/agents.sh ];
}
