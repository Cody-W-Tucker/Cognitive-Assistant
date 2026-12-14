{
  findutils,
  git,
  gnugrep,
  langfuse,
  mkShellNoCC,
  nix,
  nixfmt,
  project,
  script,
  stdenv,
  tear,
}:
let
  command =
    name:
    script {
      inherit name;
      runtimeInputs = [
        findutils
        git
        gnugrep
        nix
        nixfmt
      ];
      env.TEMPLATE_SYSTEM = stdenv.hostPlatform.system;
      files = [ ./dev-shell.sh ];
    };
in
mkShellNoCC {
  packages = [
    langfuse
    nixfmt
    project
    tear
  ]
  ++ map command [
    "build"
    "check"
    "format"
    "check-formatting"
  ];
}
