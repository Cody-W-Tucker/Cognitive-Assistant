{ pkgs, ... }:
let
  inherit (pkgs) lib;
  inherit (import ../workarounds.nix)
    module
    workaround
    workaroundChecks
    workaroundProbes
    ;
  entry = {
    reason = "r";
    upstream = "u";
    breaks = "it breaks";
    undo = "delete the pin in demo.nix";
  };
  reproduce = exit: pkgs.writeShellScript "reproduce-${toString exit}" "exit ${toString exit}";
  evaluated = lib.evalModules {
    modules = [
      module
      { options.warnings = lib.mkOption { type = lib.types.listOf lib.types.str; }; }
      { _module.args = { inherit pkgs; }; }
      {
        _file = "/nix/store/00000000000000000000000000000000-source/modules/demo.nix";
        playbook = {
          today = "20261205093000";
          needs.photos.experience = "Photos taken on a phone appear in the library";
          workarounds = {
            due = entry // {
              reviewBy = "2026-12-05";
              files = [ "scripts/demo.py" ];
            };
            pending = entry // {
              reviewBy = "2026-12-06";
              probe = reproduce 0;
              keeps = "nobody-declared-this";
            };
            gone = entry // {
              reviewBy = "2027-01-01";
              obsolete = true;
              keeps = "photos";
            };
          };
        };
      }
    ];
  };
  inherit (evaluated.config) warnings;
  says = needle: lib.any (lib.hasInfix needle) warnings;
  value = workaround (
    entry
    // {
      name = "pin";
      reviewBy = "2027-01-01";
      today = "2026-12-05";
    }
  ) 42;
  flakeChecks = workaroundChecks {
    inherit pkgs;
    today = "2026-12-05";
    workarounds = {
      still = entry // {
        reviewBy = "2027-01-01";
        files = [ "src/app.py" ];
        probe = reproduce 0;
      };
      fixed = entry // {
        reviewBy = "2027-01-01";
        probe = reproduce 1;
      };
    };
  };
  probes = workaroundProbes {
    host = evaluated;
  };
in
assert lib.assertMsg (
  builtins.length warnings == 3
) "playbook.workarounds warned ${builtins.toJSON warnings}";
assert lib.assertMsg (
  says "Workaround `due` (modules/demo.nix, scripts/demo.py) passed its review date 2026-12-05"
  && says "is no longer needed"
  && says "Remove it: delete the pin in demo.nix."
  && says "Without it: it breaks."
  && says "drive the need `photos` (Photos taken on a phone appear in the library.) to record that its user still has it"
  && says "keeps the need `nobody-declared-this`, which no `playbook.needs` entry declares"
  && says "drive the scenario that broke"
) "playbook.workarounds warned ${builtins.toJSON warnings}";
assert value == 42;
assert lib.assertMsg (
  builtins.attrNames flakeChecks == [
    "workaround-fixed"
    "workaround-still"
    "workarounds"
  ]
) "workaroundChecks gave ${builtins.toJSON (builtins.attrNames flakeChecks)}";
assert lib.assertMsg (
  builtins.attrNames probes == [ "workaround-pending" ]
) "workaroundProbes collected ${builtins.toJSON (builtins.attrNames probes)}";
pkgs.runCommandLocal "playbook-workarounds" { } ''
  test -e ${flakeChecks.workaround-still}
  test -e ${probes.workaround-pending}
  if bash ${../workaround-probe.sh} fixed "remove it" ${reproduce 1} 2>err; then
    echo "a probe whose breakage no longer reproduces must fail" >&2
    exit 1
  fi
  grep -q "remove it" err
  if bash ${../workaround-probe.sh} broken "remove it" ${reproduce 127} 2>err; then
    echo "a probe that crashes must fail" >&2
    exit 1
  fi
  grep -q "before it could tell" err
  touch $out
''
