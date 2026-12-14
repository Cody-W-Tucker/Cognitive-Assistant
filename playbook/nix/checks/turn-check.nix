{
  pkgs,
  playbook-turn-check,
  playbook-roots,
  ...
}:
let
  plain = playbook-turn-check.override { iets = null; };
  withIets = playbook-turn-check.override {
    iets = pkgs.writeShellScriptBin "iets" ''
      exec "$TURN_TEST_IETS" "$@"
    '';
  };
  withSteps = import ../turn-check.nix {
    packages.${pkgs.stdenv.hostPlatform.system}.playbook-turn-check = plain;
  };
  note = pkgs.writeShellApplication {
    name = "note-step";
    text = ''echo "routing changed"'';
  };
  failing = pkgs.writeShellApplication {
    name = "failing-step";
    text = ''
      echo "step found a problem"
      exit 1
    '';
  };
  combined =
    steps:
    pkgs.lib.getExe (withSteps {
      inherit pkgs steps;
    });
in
pkgs.runCommandLocal "playbook-turn-check"
  {
    nativeBuildInputs = [
      pkgs.coreutils
      pkgs.git
      pkgs.gnugrep
    ];
  }
  ''
    bash ${./turn-check.sh} ${pkgs.lib.getExe plain} \
      ${combined [ note ]} \
      ${
        combined [
          note
          failing
        ]
      } \
      ${pkgs.lib.getExe withIets} \
      ${pkgs.lib.getExe playbook-roots}
    touch "$out"
  ''
