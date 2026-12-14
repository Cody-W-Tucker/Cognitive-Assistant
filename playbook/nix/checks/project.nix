{
  pkgs,
  project,
  ...
}:
pkgs.runCommandLocal "project-workflow"
  {
    nativeBuildInputs = [
      pkgs.git
      pkgs.jq
    ];
  }
  ''
    bash ${./project.sh} ${pkgs.lib.getExe project}
    touch "$out"
  ''
