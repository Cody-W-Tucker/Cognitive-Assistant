{
  pkgs,
  templates,
  script,
  ...
}:
script {
  name = "project";
  runtimeInputs = [
    pkgs.coreutils
    pkgs.gh
    pkgs.git
    pkgs.gnugrep
    pkgs.jq
    pkgs.nix
  ];
  env.PROJECT_TEMPLATES = pkgs.lib.concatStringsSep ", " (
    builtins.attrNames (builtins.removeAttrs templates [ "default" ])
  );
  files = [
    ./project-pr.sh
    ./project.sh
  ];
}
