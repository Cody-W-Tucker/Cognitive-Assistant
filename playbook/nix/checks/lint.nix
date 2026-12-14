{
  pkgs,
  playbook-lint,
  playbook,
  ...
}:
let
  linted = [
    "flake.nix"
    "nix"
    "checks"
    "scripts"
    "skills"
    "src/astro"
    "src/bun"
    "src/elixir"
    "src/empty"
    "src/go"
    "src/nextjs"
    "src/nix"
    "src/node"
    "src/python"
    "src/shell"
    "src/nixos-vps"
  ];
in
pkgs.runCommandLocal "playbook-lint" { } ''
  cd ${
    playbook.source [
      (pkgs.lib.fileset.difference (pkgs.lib.fileset.unions (
        map (path: playbook.root + "/${path}") linted
      )) playbook.prose)
      (pkgs.lib.fileset.fileFilter (file: file.name == "SKILL.md") playbook.root)
    ]
  }
  ${pkgs.lib.getExe playbook-lint} ${toString linted}
  touch $out
''
