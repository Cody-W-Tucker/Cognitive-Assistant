{
  pkgs,
  playbook,
  ...
}:
let
  nixFiles = pkgs.lib.fileset.fileFilter (file: file.hasExt "nix");
in
pkgs.runCommandLocal "playbook-formatting"
  {
    nativeBuildInputs = [
      pkgs.findutils
      pkgs.nixfmt
    ];
  }
  ''
    cd ${playbook.source [ (nixFiles playbook.root) ]}
    find . -type f -name '*.nix' -print0 | xargs -0r nixfmt --check --
    touch $out
  ''
