{
  pkgs,
  playbook,
  playbook-docs,
  ...
}:
pkgs.runCommandLocal "playbook-docs-workflow"
  {
    nativeBuildInputs = [
      pkgs.git
      pkgs.jq
      pkgs.mdbook
    ];
  }
  ''
    bash ${./docs.sh} ${pkgs.lib.getExe playbook-docs}
    cd ${playbook.root}
    ${pkgs.lib.getExe playbook-docs} check
    touch "$out"
  ''
